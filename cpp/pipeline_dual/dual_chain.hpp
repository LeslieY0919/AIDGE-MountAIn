// Résultat de la chaîne bi-cœur, compatible octet pour octet avec ChainResult de cpp/pipeline_runner/main.cpp
// (mêmes champs, même ordre) : scripts/board/selftest_chain.py et replay_chain.py peuvent le relire tel quel
// (symbole g_chain de l'image HP). Les temps de recadrage et de classification sont ceux du HE, mesurés par lui.
#pragma once

#include <cstdint>

#include "crop.hpp"
#include "dual_mailbox.hpp"
#include "yolov10_decode.hpp"

#ifndef DETECTION_MAX_DET
#define DETECTION_MAX_DET 5
#endif
static_assert(DETECTION_MAX_DET == static_cast<int>(dual::kMaxBoxes), "la boîte aux lettres porte kMaxBoxes boîtes");

struct Species {
    int32_t class_id;
    float score;
};

struct DualChain {
    int32_t detections;
    int32_t classified;
    uint32_t preprocess_us;
    uint32_t detect_us;
    uint32_t decode_us;
    uint32_t crop_us;
    uint32_t classify_us;
    yolov10::Detection dets[DETECTION_MAX_DET];
    Species species[DETECTION_MAX_DET];
    crop::Rect rects[DETECTION_MAX_DET];
    uint32_t patch_hash[DETECTION_MAX_DET];
    int8_t logits[DETECTION_MAX_DET][dual::kLogits];
};

// HP : envoie les animaux au HE, attend la réponse (mode séquentiel, sync_mode = 1) et remplit `out`.
// Renvoie false si le HE est absent ou muet : `out` garde alors les détections, sans espèce.
bool dual_publish(const uint8_t* rgb, int side, const yolov10::Detection* dets, int count, int animal_class,
                  uint32_t frame, uint32_t preprocess_us, uint32_t detect_us, uint32_t decode_us);

extern "C" DualChain g_chain;   // défini dans dual_hp_publish.cpp

// Point d'arrêt du rejeu par la J-Link (même contrat que run_chain de pipeline_runner : R0 = image RGB888, R2 =
// résultat). Ne fait rien ; appelé juste après la capture, avant le prétraitement du détecteur.
void dual_run_chain(uint8_t* rgb, const void* reserved, DualChain* out);
