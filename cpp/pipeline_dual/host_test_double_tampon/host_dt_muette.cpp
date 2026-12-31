// Test hôte de l'attente bornée de la caméra (DUAL_CAMERA_DELAI_MS, invariant I6 de double_tampon.cpp, REQ-035) : la
// caméra simulée cesse d'envoyer ses trames à un tour donné. Le même fichier est compilé deux fois (CMakeLists.txt) :
//   - sans l'option : le HP attend sans fin (le défaut trouvé le 2026-12-31) ; le test le constate et s'arrête
//     lui-même ;
//   - avec l'option : *fatal est rendu en deux délais au plus, et une trame seulement en retard ne déclenche rien.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "double_tampon.hpp"

namespace {
constexpr uint32_t kHz = 400000000u;
constexpr uint64_t kMs = kHz / 1000u;
constexpr uint64_t kReveil = kMs;           // le SysTick du SDK réveille le cœur toutes les 1 ms (timer_alif.c)
constexpr uint64_t kSansFin = 60000 * kMs;  // une minute simulée : le HP est considéré comme figé
constexpr uint64_t kTrame = 40 * kMs;

uint8_t g_hal[64];
uint8_t* g_set = g_hal;
uint64_t g_t = 0;             // horloge simulée
uint64_t g_prete = 0;         // date de fin de la capture en cours
uint64_t g_attente = 0;       // début de l'attente en cours (détection du blocage)
uint32_t g_numero = 0;
bool g_muette = false;
uint64_t g_retard = 0;        // retard de la prochaine trame

#define VERIF(c, ...)                                                      \
    do {                                                                   \
        if (!(c)) {                                                        \
            std::printf("ECHEC ligne %d : ", __LINE__);                    \
            std::printf(__VA_ARGS__);                                      \
            std::printf("\n");                                             \
            std::exit(1);                                                  \
        }                                                                  \
    } while (0)

[[noreturn]] void fige() {
#if DUAL_CAMERA_DELAI_MS > 0
    std::printf("ECHEC : le HP attend encore après une minute malgré DUAL_CAMERA_DELAI_MS = %d\n",
                DUAL_CAMERA_DELAI_MS);
    std::exit(1);
#else
    std::printf("OK (sans l'option) : caméra muette, le HP attend sans fin, aucun état Défaut (défaut constaté)\n");
    std::exit(0);
#endif
}
}  // namespace

extern "C" bool hal_camera_set_buffer(uint8_t* b, const uint32_t) { g_set = b; return true; }
extern "C" bool camera_image_ready(void) {
    if (!g_muette && g_t >= g_prete) { g_attente = 0; return true; }
    if (g_attente == 0) g_attente = g_t;
    if (g_t - g_attente > kSansFin) fige();
    // l'attente réelle est un WFE : réveil à la fin de la capture ou au prochain SysTick
    g_t = (!g_muette && g_prete - g_t < kReveil) ? g_prete : g_t + kReveil;
    return false;
}
namespace board {
bool camera_start() { g_prete = g_t + kTrame + g_retard; g_retard = 0; return true; }
uint8_t* camera_wait(uint32_t* n) {
    while (!camera_image_ready()) {}   // wait_for_capture() du HAL : pas de limite non plus
    *n = 64;
    ++g_numero;
    std::memcpy(g_set, &g_numero, 4);
    return g_set;
}
uint64_t cycles() { return g_t; }
uint32_t core_clock_hz() { return kHz; }
}  // namespace board

int main() {
    bool fatal = false;
    g_prete = kTrame;   // main() lance une capture avant la boucle
    uint32_t prec = 0;
    for (int tour = 0; tour < 200; ++tour) {
#if DUAL_CAMERA_DELAI_MS > 0
        if (tour == 100) g_retard = (DUAL_CAMERA_DELAI_MS / 2) * kMs;   // une seule trame en retard, sous le délai
#endif
        uint8_t* p = dt_image_courante(&fatal);
        VERIF(p && !fatal, "tour %d : image perdue ou faute sans raison", tour);
        uint32_t k;
        std::memcpy(&k, p, 4);
        VERIF(k == prec + 1, "tour %d : image %u après %u", tour, k, prec);
        prec = k;
        dt_capturer_suivante();
        g_t += 5 * kMs;
    }
    VERIF(g_dt_stats.echecs == 0 && g_dt_stats.sync == 1, "échecs %u, sync %u en régime normal",
          static_cast<unsigned>(g_dt_stats.echecs), static_cast<unsigned>(g_dt_stats.sync));

    // La caméra se tait. L'image déjà prête est encore rendue, puis plus rien n'arrive.
    g_muette = true;
    [[maybe_unused]] const uint64_t t0 = g_t;
    uint8_t* p = dt_image_courante(&fatal);
    VERIF(p && !fatal, "l'image déjà prête devait être rendue");
    dt_capturer_suivante();            // sans l'option : ne revient jamais (fige())
#if DUAL_CAMERA_DELAI_MS > 0
    p = dt_image_courante(&fatal);
    VERIF(!p && fatal, "caméra muette : *fatal attendu");
    const uint64_t ms = (g_t - t0) / kMs;
    VERIF(ms >= DUAL_CAMERA_DELAI_MS && ms <= 2u * DUAL_CAMERA_DELAI_MS + 10, "faute après %llu ms",
          static_cast<unsigned long long>(ms));
    std::printf("OK (DUAL_CAMERA_DELAI_MS = %d) : trame en retard tolérée, "
                "caméra muette -> état Défaut après %llu ms\n",
                DUAL_CAMERA_DELAI_MS, static_cast<unsigned long long>(ms));
    return 0;
#else
    VERIF(false, "sans l'option, l'attente devait être sans fin : dt_capturer_suivante() est revenue");
    return 1;
#endif
}
