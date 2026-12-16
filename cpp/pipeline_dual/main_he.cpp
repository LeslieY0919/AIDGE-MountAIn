// Firmware du M55-HE (tâches T1 et T6) : démarre la plateforme, charge le classifieur (U55-128) dans une arène de
// SRAM1, puis sert la boîte aux lettres : pour chaque boîte reçue du HP, recadrage de l'imagette dans l'image du HP
// (lue en SRAM, cache invalidé), classifieur sur l'imagette et sur son miroir (codes moyennés, comme
// PIPELINE_FLIP de cpp/pipeline_runner), espèce la plus probable. Ni caméra ni LCD : on n'appelle pas board.cpp du
// SDK, dont l'objet réserve le tampon LCD de 768 Kio en SRAM0, plus que les 512 Kio laissés au HE.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

extern "C" {
#include "platform_drivers.h"
}
#include "RTE_Components.h"
#include CMSIS_device_header
#include "crop.hpp"
#include "dual_shared.hpp"
#include "image_convert.hpp"
#include "model_io.hpp"
#include "tflm_model.hpp"

#ifndef ACTIVATION_BUF_SZ
#error "ACTIVATION_BUF_SZ doit être défini"
#endif

namespace {
namespace C = model::params;
constexpr int kPatch = model::kInputWidth;
constexpr int kSpecies = C::kClassesCount;
static_assert(model::kInputHeight == kPatch && model::kInputChannels == 3, "le classifieur prend une imagette RGB carrée");
static_assert(model::kNumOutputs == 1 && model::kOutputs[0].c == kSpecies, "une sortie d'un logit par espèce");
static_assert(kSpecies <= static_cast<int>(dual::kLogits), "plus d'espèces que de codes gardés par boîte");

__attribute__((aligned(16), section(".bss.NoInit.activation_buf_sram"))) uint8_t g_arena[ACTIVATION_BUF_SZ];
TflmModel g_classifier;
image::QuantLut g_lut;
uint8_t g_patch[kPatch * kPatch * 3];

uint32_t to_us(uint32_t cycles) { return static_cast<uint32_t>(static_cast<uint64_t>(cycles) * 1000000u / SystemCoreClock); }

uint32_t fnv1a(const uint8_t* bytes, size_t count) {
    uint32_t hash = 2166136261u;
    for (size_t i = 0; i < count; ++i) hash = (hash ^ bytes[i]) * 16777619u;
    return hash;
}

// Espèce la plus probable et sa probabilité (softmax des logits déquantifiés), comme pipeline_runner
void best_species(const int8_t* codes, int32_t* id, float* score) {
    int best = 0;
    for (int i = 1; i < kSpecies; ++i) {
        if (codes[i] > codes[best]) best = i;
    }
    float sum = 0.0f;
    for (int i = 0; i < kSpecies; ++i) sum += expf(static_cast<float>(codes[i] - codes[best]) * model::kOutputs[0].scale);
    *id = best;
    *score = 1.0f / sum;
}

// Codes int8 de l'imagette retournée gauche-droite (même table, lue en sens inverse sur chaque ligne)
void mirrored_patch_codes(const uint8_t* rgb, int8_t* codes) {
    for (int y = 0; y < kPatch; ++y) {
        const uint8_t* row = rgb + y * kPatch * 3;
        int8_t* out = codes + y * kPatch * 3;
        for (int x = 0; x < kPatch; ++x) {
            const uint8_t* pixel = row + 3 * (kPatch - 1 - x);
            for (int c = 0; c < 3; ++c) out[3 * x + c] = g_lut.table[pixel[c]];
        }
    }
}

bool image_addr_ok(uint32_t a, uint32_t bytes) {   // SRAM0 ou SRAM1 du HP, hors des régions du HE
    return (a >= 0x02000000u && a + bytes <= 0x02340000u) || (a >= 0x08000000u && a + bytes <= 0x08200000u);
}

void serve(const dual::Request& req, dual::Response* rsp, bool classifier_ok) {
    rsp->frame = req.frame;
    rsp->n_boxes = req.n_boxes;
    const int side = static_cast<int>(req.image_side);
    if (!classifier_ok) {
        rsp->status = 1;
        return;
    }
    const uint32_t bytes = req.image_side * req.image_side * 3u;
    if (side <= 0 || !image_addr_ok(req.image_addr, bytes)) {
        rsp->status = 2;
        return;
    }
    const uint8_t* rgb = reinterpret_cast<const uint8_t*>(req.image_addr);
    dual::port::invalidate(rgb, bytes);   // les lignes de cache du HE peuvent garder une image périmée
    uint32_t crop_cycles = 0, classify_cycles = 0;
    TfLiteTensor* input = g_classifier.input();
    for (uint32_t k = 0; k < req.n_boxes && k < dual::kMaxBoxes; ++k) {
        rsp->class_id[k] = -1;
        const dual::Box& b = req.boxes[k];
        crop::Rect r{};
        const uint32_t c0 = DWT->CYCCNT;
        if (!crop::crop_rgb888(rgb, side, side, b.x1, b.y1, b.x2, b.y2, C::kCropMargin, g_patch, kPatch, &r)) continue;
        image::rgb888_to_codes(g_patch, kPatch * kPatch, g_lut, input->data.int8);
        const uint32_t c1 = DWT->CYCCNT;
        if (!g_classifier.invoke()) {
            rsp->status = 1;
            return;
        }
        int8_t first[kSpecies], averaged[kSpecies];
        std::memcpy(first, g_classifier.output(0)->data.int8, sizeof first);
        mirrored_patch_codes(g_patch, input->data.int8);
        if (!g_classifier.invoke()) {
            rsp->status = 1;
            return;
        }
        const int8_t* second = g_classifier.output(0)->data.int8;
        for (int i = 0; i < kSpecies; ++i) averaged[i] = static_cast<int8_t>((first[i] + second[i]) >> 1);
        best_species(averaged, &rsp->class_id[k], &rsp->score[k]);
        const uint32_t c2 = DWT->CYCCNT;
        crop_cycles += c1 - c0;
        classify_cycles += c2 - c1;
        rsp->rect[k][0] = r.left;
        rsp->rect[k][1] = r.top;
        rsp->rect[k][2] = r.right;
        rsp->rect[k][3] = r.bottom;
        rsp->patch_hash[k] = fnv1a(g_patch, sizeof g_patch);
        std::memcpy(rsp->logits[k], averaged, kSpecies);
        ++rsp->classified;
    }
    rsp->crop_us = to_us(crop_cycles);
    rsp->classify_us = to_us(classify_cycles);
}
}  // namespace

int main() {
    if (platform_init() != 0) return 1;
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    printf("HE : classifieur %u octets, arène %u octets\n", static_cast<unsigned>(g_model_data_len),
           static_cast<unsigned>(sizeof g_arena));
    // Attendre le HP (poignée de main, risque 1 de la note) : le magic arrive en dernier
    while (g_dual.magic != kDualMagic) {
    }
    g_lut.init(model::kInputPixelScale, model::kInputZeroPoint);
    const bool ok = g_classifier.init(g_model_data, g_arena, sizeof g_arena);
    g_dual.he_arena = static_cast<uint32_t>(g_classifier.arena_used_bytes());
    if (ok) g_dual.he_ready = g_dual.he_ready + 1;
    dual::DualMailbox box(&g_dual.box);
    for (;;) {
        dual::Request req{};
        if (!box.take(req)) continue;
        dual::Response rsp{};
        serve(req, &rsp, ok);
        if (box.complete(rsp)) g_dual.he_served = g_dual.he_served + 1;
    }
}
