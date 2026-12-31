// SDK simulé, cœur HP : board:: (runtime/board.hpp du SDK), la caméra en flux libre, et le contrôle de chaque résultat.
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <cstring>

#include "board.hpp"
#include "controle.h"
#include "dual_chain.hpp"
#include "dual_shared.hpp"
#include "plateforme.h"
#include "scene.hpp"
extern "C" {
#include "image_processing.h"
#include "platform_drivers.h"
#include "timer_alif.h"
uint32_t tprof2, tprof3;
}

// Décalages lus par le banc (DUAL dans scripts/dev/simuler_bicoeur.py)
static_assert(offsetof(DualShared, he_ready) == 12 && offsetof(DualShared, hp_posted) == 64 &&
              offsetof(DualShared, hp_stalls) == 72 && offsetof(DualShared, hp_dropped) == 92 &&
              offsetof(DualShared, box) == 96 && offsetof(DualShared, hp_faults) == 0x78284 &&
              offsetof(DualShared, hp_fault_code) == 0x78288, "décalages de DUAL à revoir dans simuler_bicoeur.py");

namespace {
using namespace scene;
constexpr int kLignes = CIMAGE_Y, kColonnes = CIMAGE_X;
constexpr int kLignesTrame = 1000;   // 720 lignes utiles sur 1000, comme le MT9M114
constexpr uint32_t kOctets = kCote * kCote * 3;

__attribute__((aligned(32), section(".bss.camera_frame_buf"))) uint16_t raw_image[kLignes * kColonnes];
__attribute__((aligned(32), section(".bss.camera_frame_buf"))) uint8_t rgb_image[kOctets];
__attribute__((aligned(32), section(".bss.lcd_image_buf"))) display::Pixel g_ecran[480 * 800];
__attribute__((aligned(16), section(".bss.NoInit.activation_buf_sram"))) uint8_t g_arene[ACTIVATION_BUF_SZ];

// --- Caméra : une trame toutes les trame_ms, qu'on la demande ou non. Une capture lancée attend le début de la trame
// suivante, puis le « CPI » écrit ses lignes dans raw_image au rythme de la lecture, par paquets d'une milliseconde.
volatile bool s_demandee, s_lecture, s_recue;
volatile bool s_en_cours;   // état du HAL : HAL_CAMERA_STATUS_RUNNING
volatile uint32_t s_k;      // numéro de la trame du capteur
uint8_t s_animaux[32];      // nombre d'animaux de chaque trame : le banc peut changer le réglage en cours d'essai
uint8_t* s_tampon = rgb_image;

int source(int pixel_modele) { return pixel_modele * kLignes / kCote; }   // carré central de 720 lignes réduit à 320

void ecrire_rect(int x1, int x2, int y1, int y2, int l1, int l2, uint16_t couleur) {
    const int gauche = (kColonnes - kLignes) / 2;
    for (int y = l1 > source(y1) ? l1 : source(y1); y < l2 && y < source(y2); ++y) {
        uint16_t* ligne = raw_image + static_cast<long>(y) * kColonnes + gauche;
        for (int x = source(x1); x < source(x2); ++x) ligne[x] = couleur;
    }
}

void ecrire_lignes(int l1, int l2) {
    const int k = static_cast<int>(s_k % 32), n = s_animaux[k];
    for (int y : kRepereY) {
        ecrire_rect(kRepereX - kRepereDemi, kRepereX + kRepereDemi, y - kRepereDemi, y + kRepereDemi, l1, l2,
                    rgb565(k, 8 * n + 4, 0));
    }
    for (int t = 0; t < kTuiles; ++t) {
        const int g = t < n ? 8 * (t + 1) : 0;
        ecrire_rect(kX[t] - kDemi, kX[t], kY[t] - kDemi, kY[t] + kDemi, l1, l2, rgb565(k, g, t < n ? kBleuGauche : 0));
        ecrire_rect(kX[t], kX[t] + kDemi, kY[t] - kDemi, kY[t] + kDemi, l1, l2, rgb565(k, g, t < n ? kBleuDroite : 0));
    }
}
}  // namespace

extern "C" void simu_camera_tic(uint32_t ms) {
    const uint32_t periode = CONTROLE->trame_ms;
    if (periode == 0) return;
    const uint32_t phase = ms % periode;
    if (phase == 0) {
        s_k = s_k + 1;
        RELEVE->trames++;
        if (s_demandee && !CONTROLE->camera_muette) {
            s_demandee = false;
            s_lecture = true;
            s_animaux[s_k % 32] = static_cast<uint8_t>(animaux(static_cast<int>(s_k % 32), CONTROLE->animaux));
        }
    }
    if (!s_lecture) return;
    const int l1 = static_cast<int>(phase * kLignesTrame / periode);
    const int l2 = static_cast<int>((phase + 1) * kLignesTrame / periode);
    ecrire_lignes(l1, l2);
    if (l2 >= kLignes) {
        s_lecture = false;
        s_recue = true;
    }
}

// Mêmes contrats que hal_camera_alif.c et camera.c du SDK, y compris l'attente sans limite
extern "C" bool camera_image_ready(void) { return s_recue; }
extern "C" bool hal_camera_set_buffer(uint8_t* buffer, const uint32_t size) {
    if (size < kOctets) return false;
    s_tampon = buffer;
    return true;
}

namespace board {
bool init() {
    s_k = RELEVE->demarrages * 7u;   // après un reset, la numérotation ne reprend pas au même endroit
    return platform_init() == 0;
}
const char* name() { return platform_name(); }
uint8_t* arena() { return g_arene; }
size_t arena_size() { return sizeof g_arene; }
int lcd_width() { return 480; }
int lcd_height() { return 800; }
display::Framebuffer framebuffer() { return {g_ecran, 480, 800}; }
bool lcd_init() { return true; }
bool camera_init(int width, int height) { return width == kCote && height == kCote; }
bool camera_start() {
    if (s_en_cours) return false;
    s_recue = false;
    s_demandee = true;
    s_en_cours = true;
    return true;
}
uint8_t* camera_wait(uint32_t* bytes) {
    static uint32_t numero = 0;
    *bytes = 0;
    if (!s_en_cours) return nullptr;
    while (!s_recue) __WFE();
    s_en_cours = false;
    if (CONTROLE->camera_echec && ++numero % CONTROLE->camera_echec == 0) return nullptr;
    const uint8_t* p = get_image_data(kCote, kCote, tiff_header_t{}, s_tampon, kOctets,
                                      reinterpret_cast<uint8_t*>(raw_image));
    *bytes = kOctets;
    return const_cast<uint8_t*>(p);
}
uint8_t* camera_capture(uint32_t* bytes) { *bytes = 0; return camera_start() ? camera_wait(bytes) : nullptr; }
uint64_t cycles() { return Get_SysTick_Cycle_Count(); }
uint32_t cycles_to_ms(uint64_t c) { return static_cast<uint32_t>(c * 1000u / SystemCoreClock); }
uint32_t core_clock_hz() { return SystemCoreClock; }
}  // namespace board

// --- Contrôle : appelé à chaque tour par le vrai firmware, là où la J-Link pose son point d'arrêt en rejeu. `rgb` est
// l'image N, `c` (g_chain) la dernière image terminée par le HE.
namespace {
// Les numéros de trame avancent-ils ? Ils comptent modulo 32 : au-delà de 24 trames d'écart, on ne peut plus le dire.
struct Suite {
    bool vu;
    int k;
    uint32_t ms;
    bool recule(int k_nouveau, uint32_t ms_nouveau) {
        const int d = (k_nouveau - k + 32) % 32;
        const bool oui = vu && ms_nouveau - ms < 24 * CONTROLE->trame_ms && (d < 1 || d > 24);
        *this = {true, k_nouveau, ms_nouveau};
        return oui;
    }
};

void controler(const uint8_t* rgb, const DualChain& c) {
    static Suite images, resultats;
    const uint32_t ms = simu_ms();
    if (images.vu && ms - images.ms > RELEVE->tour_max_ms) RELEVE->tour_max_ms = ms - images.ms;
    RELEVE->tours++;
    if (images.recule(lire_octets(rgb + 3 * (kRepereY[0] * kCote + kRepereX)).r, ms)) RELEVE->images_hors_ordre++;

    if (c.detections <= 0) return;
    const auto numero = [](float p) { return static_cast<int>(lroundf(logf(p / (1.0f - p)) / kPasScore)); };
    const int kr = numero(c.dets[0].score);
    if (resultats.vu && kr == resultats.k) return;   // toujours le même résultat : déjà contrôlé
    if (resultats.recule(kr, ms)) RELEVE->resultats_hors_ordre++;
    RELEVE->resultats++;
    if (kr < 0 || kr > 31 || c.detections != s_animaux[kr]) RELEVE->boites_fausses++;
    for (int i = 0; i < c.detections; ++i) {
        const yolov10::Detection& d = c.dets[i];
        const bool juste = numero(d.score) == kr &&
                           fabsf(d.x1 - (kX[i] - kBoite)) < 0.01f && fabsf(d.y1 - (kY[i] - kBoite)) < 0.01f &&
                           fabsf(d.x2 - (kX[i] + kBoite)) < 0.01f && fabsf(d.y2 - (kY[i] + kBoite)) < 0.01f;
        if (!juste) RELEVE->boites_fausses++;
        if (c.species[i].class_id < 0) {
            RELEVE->sans_espece++;
            continue;
        }
        const crop::Rect& r = c.rects[i];
        if (abs((r.left + r.right) / 2 - kX[i]) > 1 || abs((r.top + r.bottom) / 2 - kY[i]) > 1 ||
            abs(r.right - r.left - 77) > 1) {
            RELEVE->recadrages_faux++;
        }
        (c.species[i].class_id == espece(kr, i) ? RELEVE->especes_justes : RELEVE->especes_fausses)++;
    }
}
}  // namespace

extern "C" {
void __real__Z14dual_run_chainPhPKvP9DualChain(uint8_t* rgb, const void* reserved, DualChain* out);
void __wrap__Z14dual_run_chainPhPKvP9DualChain(uint8_t* rgb, const void* reserved, DualChain* out) {
    controler(rgb, *out);
    __real__Z14dual_run_chainPhPKvP9DualChain(rgb, reserved, out);
}
// Sur la carte, SYSRESETREQ ne réinitialise que le HP ; dans Renode il réinitialiserait toute la machine : c'est le
// banc qui le fait.
[[noreturn]] void __wrap_dual_hp_defaut_reset(void) {
    RELEVE->reset_demande++;
    for (;;) __WFE();
}
}
