// Côté HP : initialise la zone partagée avant main() (le magic en dernier), sans toucher au firmware du détecteur.
#include "dual_shared.hpp"

namespace {
__attribute__((constructor)) void dual_hp_boot() {
    g_dual.version = 1;
    g_dual.hp_boot = g_dual.hp_boot + 1;
    g_dual.he_ready = 0;
    g_dual.sync_mode = 0;
    g_dual.he_served = 0;
    dual::DualMailbox(&g_dual.box).reset();
    __asm volatile("dsb" ::: "memory");
    g_dual.magic = kDualMagic;
}
}  // namespace
