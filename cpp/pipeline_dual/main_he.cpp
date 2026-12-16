// Firmware minimal du M55-HE : démarre la plateforme, charge le classifieur (U55-128) dans une arène de SRAM1, puis
// répond aux demandes de la boîte aux lettres (squelette de la tâche T1 ; le recadrage et la classification viennent
// avec la tâche T6). Ni caméra ni LCD : on n'appelle pas board.cpp du SDK, dont l'objet réserve le tampon LCD de
// 768 Kio en SRAM0, plus que les 512 Kio laissés au HE.
#include <cstdint>
#include <cstdio>

extern "C" {
#include "platform_drivers.h"
}
#include "dual_shared.hpp"
#include "model_io.hpp"
#include "tflm_model.hpp"

#ifndef ACTIVATION_BUF_SZ
#error "ACTIVATION_BUF_SZ doit être défini"
#endif

namespace {
__attribute__((aligned(16), section(".bss.NoInit.activation_buf_sram"))) uint8_t g_arena[ACTIVATION_BUF_SZ];
TflmModel g_classifier;
}  // namespace

int main() {
    if (platform_init() != 0) return 1;
    printf("HE : classifieur %u octets, arène %u octets\n", static_cast<unsigned>(g_model_data_len),
           static_cast<unsigned>(sizeof g_arena));
    // Attendre le HP (poignée de main, risque 1 de la note) : le magic arrive en dernier
    while (g_dual.magic != kDualMagic) {
    }
    const bool ok = g_classifier.init(g_model_data, g_arena, sizeof g_arena);
    g_dual.he_arena = static_cast<uint32_t>(g_classifier.arena_used_bytes());
    if (ok) g_dual.he_ready = g_dual.he_ready + 1;
    // Boîte aux lettres : en attendant le recadrage et la classification (tâche T6), répond sans espèce.
    dual::DualMailbox box(&g_dual.box);
    for (;;) {
        dual::Request req{};
        if (!box.take(req)) continue;
        dual::Response rsp{};
        rsp.frame = req.frame;
        rsp.n_boxes = req.n_boxes;
        rsp.status = ok ? 0u : 1u;
        if (box.complete(rsp)) g_dual.he_served = g_dual.he_served + 1;
    }
}
