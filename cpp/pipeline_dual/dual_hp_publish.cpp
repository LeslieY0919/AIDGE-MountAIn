// Côté HP de la chaîne bi-cœur (tâche T6) : publie les boîtes « animal » dans la boîte aux lettres, attend les espèces
// du HE, et remplit g_chain au format de ChainResult. Séquentiel : le pipelining est la piste 19.
#include <cstring>

#include "board.hpp"
#include "dual_chain.hpp"
#include "dual_shared.hpp"

extern "C" {
DualChain g_chain;   // la dernière image, comme dans pipeline_runner
}

namespace {
constexpr uint32_t kSpins = 400000000u;   // ~ 2 s au plus par attente à 400 MHz
bool addr_ok(uint32_t a, uint32_t bytes) {   // SRAM0 du HP ou SRAM1 du HP : visibles du HE à la même adresse
    return (a >= 0x02000000u && a + bytes <= 0x02340000u) || (a >= 0x08000000u && a + bytes <= 0x08200000u);
}
}  // namespace

bool dual_publish(const uint8_t* rgb, int side, const yolov10::Detection* dets, int count, int animal_class,
                  uint32_t frame, uint32_t preprocess_us, uint32_t detect_us, uint32_t decode_us) {
    DualChain& c = g_chain;
    c.detections = count;
    c.classified = 0;
    c.preprocess_us = preprocess_us;
    c.detect_us = detect_us;
    c.decode_us = decode_us;
    c.crop_us = c.classify_us = 0;
    std::memset(c.dets, 0, sizeof c.dets);
    for (int i = 0; i < DETECTION_MAX_DET; ++i) {
        c.species[i] = {-1, 0.0f};
        c.rects[i] = {0, 0, 0, 0};
        c.patch_hash[i] = 0;
        std::memset(c.logits[i], 0, sizeof c.logits[i]);
        if (i < count) c.dets[i] = dets[i];
    }
    dual::Request req{};
    req.frame = frame;
    req.image_addr = reinterpret_cast<uint32_t>(rgb);
    req.image_side = static_cast<uint32_t>(side);
    for (int i = 0; i < count && i < DETECTION_MAX_DET; ++i) {
        if (dets[i].class_id != animal_class) continue;
        req.boxes[req.n_boxes++] = {dets[i].x1, dets[i].y1, dets[i].x2, dets[i].y2, dets[i].score,
                                    static_cast<uint32_t>(i)};
    }
    if (req.n_boxes == 0) return true;   // image vide : cas nominal fréquent, le HE n'est pas dérangé
    dual::port::invalidate(&g_dual, 32);   // he_ready est écrit par le HE : relire la SRAM, pas le cache
    if (g_dual.he_ready == 0 || !addr_ok(req.image_addr, req.image_side * req.image_side * 3u)) return false;

    const uint64_t t0 = board::cycles();
    dual::DualMailbox box(&g_dual.box);
    dual::Response rsp{};
    if (!box.post(req, kSpins) || !box.wait_response(rsp, kSpins)) return false;
    g_dual.rtt_us = static_cast<uint32_t>((board::cycles() - t0) * 1000000u / board::core_clock_hz());
    if (rsp.frame != frame || rsp.status != 0) return false;
    for (uint32_t k = 0; k < rsp.n_boxes && k < req.n_boxes; ++k) {
        const uint32_t i = req.boxes[k].det_index;
        c.species[i] = {rsp.class_id[k], rsp.score[k]};
        c.rects[i] = {rsp.rect[k][0], rsp.rect[k][1], rsp.rect[k][2], rsp.rect[k][3]};
        c.patch_hash[i] = rsp.patch_hash[k];
        std::memcpy(c.logits[i], rsp.logits[k], dual::kLogits);
    }
    c.classified = static_cast<int32_t>(rsp.classified);
    c.crop_us = rsp.crop_us;
    c.classify_us = rsp.classify_us;
    return true;
}

__attribute__((noinline)) void dual_run_chain(uint8_t* rgb, const void* reserved, DualChain* out) {
    asm volatile("" ::"r"(rgb), "r"(reserved), "r"(out) : "memory");
}
