// SDK simulé : TFLM et l'Ethos-U. Allouer les tenseurs dans l'arène, attendre la durée demandée par le banc, écrire des
// sorties calculées depuis les couleurs de l'entrée (scene.hpp). L'entrée est lue au début ET à la fin de l'inférence :
// le vrai NPU la lit pendant son calcul, elle ne doit donc pas bouger entre les deux.
#include <cmath>
#include <cstring>

#include "controle.h"
#include "model_io.hpp"
#include "plateforme.h"
#include "scene.hpp"
#include "tensorflow/lite/micro/micro_interpreter.h"

#ifdef RTSS_HP
extern "C" __attribute__((weak)) void (*volatile g_dual_npu_work)(void);   // cpp/pipeline_dual/npu_hook.c
#endif
extern "C" void RegisterDebugLogCallback(void (*)(const char*)) {}

namespace tflite {
namespace {
using scene::kTuiles;

#ifdef RTSS_HP
struct Vu { int k, n; bool coherent; };
const int8_t* pixel(const int8_t* e, int x, int y) { return e + 3 * (y * scene::kCote + x); }
Vu lire(const int8_t* e) {
    const scene::Couleur haut = scene::lire_codes(pixel(e, scene::kRepereX, scene::kRepereY[0]));
    const scene::Couleur bas = scene::lire_codes(pixel(e, scene::kRepereX, scene::kRepereY[1]));
    Vu v{haut.r, haut.g / 8, haut.r == bas.r && haut.g / 8 == bas.g / 8};
    for (int t = 0; t < v.n && t < kTuiles; ++t) {
        for (int cote = -1; cote <= 1; cote += 2) {
            const scene::Couleur c = scene::lire_codes(pixel(e, scene::kX[t] + cote * 30, scene::kY[t] + cote * 30));
            v.coherent &= c.r == v.k && scene::proche(c.g, 8 * (t + 1)) &&
                          scene::proche(c.b, cote < 0 ? scene::kBleuGauche : scene::kBleuDroite);
        }
    }
    return v;
}
bool pareil(const Vu& a, const Vu& b) { return a.k == b.k && a.n == b.n && a.coherent == b.coherent; }
#else
struct Vu { int k, tuile; bool coherent, miroir; };
Vu lire(const int8_t* e) {
    static const int kPoints[4] = {8, 40, 88, 120};
    const scene::Couleur a = scene::lire_codes(e + 3 * (8 * 128 + 8));
    Vu v{a.r, (a.g + 1) / 8 - 1, true, a.b > (scene::kBleuGauche + scene::kBleuDroite) / 2};
    for (int y : kPoints) {
        for (int x : kPoints) {
            const scene::Couleur c = scene::lire_codes(e + 3 * (y * 128 + x));
            v.coherent &= c.r == v.k && scene::proche(c.g, 8 * (v.tuile + 1)) &&
                          scene::proche(c.b, ((x < 64) != v.miroir) ? scene::kBleuGauche : scene::kBleuDroite);
        }
    }
    v.coherent &= v.tuile >= 0 && v.tuile < kTuiles;
    return v;
}
bool pareil(const Vu& a, const Vu& b) {
    return a.k == b.k && a.tuile == b.tuile && a.coherent == b.coherent && a.miroir == b.miroir;
}
#endif
}  // namespace

void MicroInterpreter::placer(TfLiteTensor& t, TfLiteIntArray& forme, int h, int l, int c) {
    forme.size = 4;
    forme.data[0] = 1, forme.data[1] = h, forme.data[2] = l, forme.data[3] = c;
    t.type = kTfLiteInt8;
    t.dims = &forme;
    t.bytes = static_cast<size_t>(h) * l * c;
    t.data.int8 = reinterpret_cast<int8_t*>(arene_ + occupes_);
    occupes_ += (t.bytes + 15u) & ~static_cast<size_t>(15);
}

TfLiteStatus MicroInterpreter::AllocateTensors() {
    placer(entree_, forme_entree_, model::kInputHeight, model::kInputWidth, model::kInputChannels);
    n_sorties_ = model::kNumOutputs;
    for (size_t i = 0; i < n_sorties_; ++i) {   // ordre inverse de l'export : Vela non plus ne le garde pas
        const model::TensorInfo& s = model::kOutputs[n_sorties_ - 1 - i];
        placer(sorties_[i], formes_[i], s.h, s.w, s.c);
    }
    if (occupes_ > octets_) return kTfLiteError;
    std::memset(arene_, 0, occupes_);
    return kTfLiteOk;
}

TfLiteStatus MicroInterpreter::Invoke() {
    static uint32_t numero = 0;
    ++numero;
    RELEVE->inferences++;
    const Vu avant = lire(entree_.data.int8);
#ifdef RTSS_HP
    if (CONTROLE->sans_crochet && numero % CONTROLE->sans_crochet == 0 && &g_dual_npu_work) {
        g_dual_npu_work = nullptr;   // injection : le crochet n'est pas appelé pendant cette inférence (piste 41)
        RELEVE->sans_crochet_faits++;
    }
#endif
    const uint32_t min = CONTROLE->npu_ms_min, max = CONTROLE->npu_ms_max;
    simu_npu(min + (max > min ? simu_hasard(max - min + 1) : 0));
    const Vu v = lire(entree_.data.int8);
    if (!pareil(avant, v)) RELEVE->entrees_modifiees++;
    if (!v.coherent) RELEVE->incoherences++;
    if (CONTROLE->npu_echec && numero % CONTROLE->npu_echec == 0) {
        RELEVE->inferences_en_echec++;
        return kTfLiteError;
    }
#ifdef RTSS_HP
    // Sorties du pas de 16 (20 × 20) : une cellule par tuile, distance de 2 cellules de chaque côté, score = numéro de
    // la trame
    int8_t *boites = nullptr, *classes = nullptr;
    for (size_t i = 0; i < n_sorties_; ++i) {
        if (sorties_[i].dims->data[1] != scene::kCote / scene::kPas) continue;
        (sorties_[i].dims->data[3] == 3 ? classes : boites) = sorties_[i].data.int8;
    }
    for (int t = 0; t < kTuiles; ++t) {
        const int cellule = scene::kY[t] / scene::kPas * (scene::kCote / scene::kPas) + scene::kX[t] / scene::kPas;
        classes[3 * cellule] = static_cast<int8_t>(t < v.n ? scene::kScoreBase + v.k : 0);
        std::memset(boites + 64 * cellule, -128, 64);
        for (int cote = 0; cote < 4; ++cote) boites[64 * cellule + 16 * cote + scene::kBoite / scene::kPas] = 127;
    }
#else
    (v.miroir ? RELEVE->miroirs : RELEVE->directes)++;
    int8_t* codes = sorties_[0].data.int8;
    const int espece = scene::espece(v.k, v.tuile);
    for (int i = 0; i < model::params::kClassesCount; ++i) {
        codes[i] = static_cast<int8_t>(i == espece ? 100 : (i == scene::kFond ? -100 : 0));
    }
#endif
    return kTfLiteOk;
}
}  // namespace tflite
