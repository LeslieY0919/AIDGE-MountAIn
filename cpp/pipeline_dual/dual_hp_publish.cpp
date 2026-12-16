// Côté HP de la chaîne bi-cœur (tâches T6, T8) : recadre les imagettes « animal », les publie dans l'un des deux
// emplacements de la boîte aux lettres et lit plus tard les espèces du HE. g_chain prend le format de ChainResult.
// Pendant que le HE classe l'image N, le HP détecte l'image N+1 : le HP ne bloque que si les deux emplacements sont
// pleins. Les résultats d'image sont rendus à g_chain dans l'ordre, y compris pour les images vides.
#include <cstring>

#include "board.hpp"
#include "dual_chain.hpp"
#include "dual_shared.hpp"

extern "C" {
DualChain g_chain;   // la dernière image terminée, comme dans pipeline_runner
volatile uint32_t g_dual_drain = 0;
}

namespace {
constexpr uint32_t kSpins = 400000000u;   // ~ 2 s au plus par attente à 400 MHz
constexpr int kQueue = 8;                 // images en attente de rendu : au plus 2 avec emplacement + des vides

struct Pending {
    DualChain chain;
    bool has_slot;
    uint32_t n_patches;
    uint32_t det_index[dual::kMaxBoxes];
    uint32_t frame;
    uint64_t t_start;     // cycles, fin de la capture
    uint64_t t_posted;
};
Pending g_queue[kQueue];
int g_head = 0, g_count = 0;

uint32_t us_since(uint64_t c0, uint64_t c1) { return static_cast<uint32_t>((c1 - c0) * 1000000u / board::core_clock_hz()); }

uint32_t fnv1a(const uint8_t* bytes, size_t count) {
    uint32_t hash = 2166136261u;
    for (size_t i = 0; i < count; ++i) hash = (hash ^ bytes[i]) * 16777619u;
    return hash;
}

void finish_front() {
    g_chain = g_queue[g_head].chain;
    g_head = (g_head + 1) % kQueue;
    --g_count;
}

// Rend les images terminées, dans l'ordre : vides d'abord, puis avec réponse si elle est prête
void pump(bool wait_for_one) {
    dual::DualMailbox box(&g_dual.box);
    while (g_count > 0) {
        Pending& p = g_queue[g_head];
        if (!p.has_slot) {
            finish_front();
            continue;
        }
        const dual::Slot* s = wait_for_one ? box.wait_response(kSpins) : box.poll_response();
        if (!s) return;
        wait_for_one = false;
        const dual::Response& r = s->response;
        DualChain& c = p.chain;
        if (r.frame == p.frame && r.status == 0) {
            for (uint32_t k = 0; k < r.n_boxes && k < p.n_patches; ++k) {
                const uint32_t i = p.det_index[k];
                c.species[i] = {r.class_id[k], r.score[k]};
                std::memcpy(c.logits[i], r.logits[k], dual::kLogits);
            }
            c.classified = static_cast<int32_t>(r.classified);
            c.classify_us = r.classify_us;
        }
        box.ack();
        const uint64_t now = board::cycles();
        g_dual.rtt_us = us_since(p.t_posted, now);
        g_dual.e2e_us = us_since(p.t_start, now);
        if (g_dual.e2e_us > g_dual.e2e_us_max) g_dual.e2e_us_max = g_dual.e2e_us;
        g_dual.hp_collected = g_dual.hp_collected + 1;
        finish_front();
    }
}
}  // namespace

void dual_poll() { pump(false); }

void dual_drain() {
    while (g_count > 0) pump(true);
}

bool dual_publish(const uint8_t* rgb, int side, const yolov10::Detection* dets, int count, int animal_class,
                  uint32_t frame, uint32_t preprocess_us, uint32_t detect_us, uint32_t decode_us) {
    pump(false);
    while (g_count >= kQueue) pump(true);   // retard du HE : retenir l'image, le tour suivant attendra
    Pending& p = g_queue[(g_head + g_count) % kQueue];
    std::memset(&p, 0, sizeof p);
    DualChain& c = p.chain;
    p.frame = frame;
    p.t_posted = p.t_start = board::cycles() - static_cast<uint64_t>(preprocess_us + detect_us + decode_us) *
                                                    board::core_clock_hz() / 1000000u;
    c.detections = count;
    c.preprocess_us = preprocess_us;
    c.detect_us = detect_us;
    c.decode_us = decode_us;
    for (int i = 0; i < DETECTION_MAX_DET; ++i) {
        c.species[i] = {-1, 0.0f};
        if (i < count) c.dets[i] = dets[i];
    }
    int animals = 0;
    for (int i = 0; i < count && i < DETECTION_MAX_DET; ++i) animals += dets[i].class_id == animal_class;
    ++g_count;
    if (animals == 0) return true;   // image vide : cas nominal fréquent, le HE n'est pas dérangé

    dual::port::invalidate(&g_dual, 64);   // he_ready et patch_side sont écrits par le HE : relire la SRAM, pas le cache
    const uint32_t patch = g_dual.patch_side;
    if (g_dual.he_ready == 0 || patch == 0 || patch > dual::kPatchSide) {
        g_dual.hp_dropped = g_dual.hp_dropped + 1;
        return false;
    }
    dual::DualMailbox box(&g_dual.box);
    dual::Slot* slot = box.try_acquire();
    if (!slot) {   // les deux emplacements sont pris : attendre la plus ancienne réponse
        const uint64_t w0 = board::cycles();
        g_dual.hp_stalls = g_dual.hp_stalls + 1;
        --g_count;   // `p` n'est pas encore comptée pour pump : la réponse attendue est celle d'une image plus ancienne
        while (!(slot = box.try_acquire())) pump(true);
        ++g_count;
        const uint32_t waited = us_since(w0, board::cycles());
        if (waited > g_dual.hp_stall_us_max) g_dual.hp_stall_us_max = waited;
    }
    const uint64_t c0 = board::cycles();
    dual::Request& req = slot->request;
    std::memset(&req, 0, sizeof req);
    req.frame = frame;
    req.patch_side = patch;
    for (int i = 0; i < count && i < DETECTION_MAX_DET; ++i) {
        if (dets[i].class_id != animal_class) continue;
        const uint32_t k = req.n_boxes;
        crop::Rect r{};
        if (!crop::crop_rgb888(rgb, side, side, dets[i].x1, dets[i].y1, dets[i].x2, dets[i].y2, g_dual.crop_margin,
                               slot->patches[k], static_cast<int>(patch), &r))
            continue;
        c.rects[i] = r;
        c.patch_hash[i] = fnv1a(slot->patches[k], patch * patch * 3u);
        req.patch_hash[k] = c.patch_hash[i];
        p.det_index[k] = static_cast<uint32_t>(i);
        ++req.n_boxes;
    }
    c.crop_us = us_since(c0, board::cycles());
    g_dual.hp_crop_us = c.crop_us;
    if (req.n_boxes == 0) return true;
    p.has_slot = true;
    p.n_patches = req.n_boxes;
    p.t_posted = board::cycles();
    box.publish(slot, req.n_boxes);
    g_dual.hp_posted = g_dual.hp_posted + 1;
    return true;
}

__attribute__((noinline)) void dual_run_chain(uint8_t* rgb, const void* reserved, DualChain* out) {
    asm volatile("" ::"r"(rgb), "r"(reserved), "r"(out) : "memory");
}
