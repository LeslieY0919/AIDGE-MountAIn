// Côté HP : initialise la zone partagée avant main() (le magic en dernier), sans toucher au firmware du détecteur.
#include "dual_shared.hpp"

namespace {
__attribute__((constructor)) void dual_hp_boot() {
    // Magic à 0 en premier : un HE resté sur l'ancien démarrage (zone NOLOAD) doit s'arrêter avant la remise à zéro.
    g_dual.magic = 0;
    g_dual.boot_id = 0;
    dual::port::clean(&g_dual.boot_id, sizeof g_dual.boot_id);   // le HE voit tout de suite que le HP redémarre
    __asm volatile("dsb" ::: "memory");
    g_dual.version = 1;
    g_dual.hp_boot = g_dual.hp_boot + 1;
    g_dual.he_ready = 0;
    g_dual.sync_mode = 0;
    g_dual.he_served = 0;
    g_dual.he_rejected = 0;     // compteurs du HE, remis à zéro ici (zone NOLOAD) avant que le HE ne lise le magic
    g_dual.he_classified = 0;
    // Zone NOLOAD : aucun compteur n'est nul au démarrage à froid, il faut tous les remettre à zéro.
    g_dual.rtt_us = 0;
    g_dual.hp_posted = 0;
    g_dual.hp_collected = 0;
    g_dual.hp_stalls = 0;
    g_dual.hp_stall_us_max = 0;
    g_dual.e2e_us = 0;
    g_dual.e2e_us_max = 0;
    g_dual.hp_crop_us = 0;
    g_dual.hp_dropped = 0;
    dual::DualMailbox(&g_dual.box).reset();
    __asm volatile("dsb" ::: "memory");
    g_dual.magic = kDualMagic;
    // Identifiant de ce démarrage (hp_boot a changé, donc l'identifiant aussi) : le HE le mémorise et s'arrête s'il change.
    g_dual.boot_id = g_dual.hp_boot != 0 ? g_dual.hp_boot : 1u;
    dual::port::clean(&g_dual.boot_id, sizeof g_dual.boot_id);
    __asm volatile("dsb" ::: "memory");
}
}  // namespace
