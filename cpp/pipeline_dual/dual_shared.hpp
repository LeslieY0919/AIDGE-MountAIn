// Zone mémoire partagée entre le M55-HP et le M55-HE (REQ-026), version « squelette » de la tâche T1.
// La boîte aux lettres (créneaux, compteurs à écrivain unique, invalidations) est cpp/dual_mailbox/ (tâche T3).
//
// La zone est une section NOLOAD à adresse fixe (dual_shared.ld) : aucune des deux images ne la met à zéro
// au démarrage ; le HP l'initialise (magic en dernier), le HE attend le magic.
#pragma once

#include <cstdint>

#include "dual_mailbox.hpp"

constexpr uint32_t kDualMagic = 0x44554C31;   // « DUL1 »

struct alignas(32) DualShared {
    uint32_t magic;       // écrit en dernier par le HP
    uint32_t version;
    uint32_t hp_boot;     // incrémenté par le HP à chaque démarrage
    uint32_t he_ready;    // incrémenté par le HE quand son modèle est prêt
    uint32_t sync_mode;   // 0 pipeline, 1 séquentiel
    uint32_t he_arena;    // octets d'arène utilisés par le classifieur sur le HE
    uint32_t he_served;   // réponses publiées par le HE (écrit par le HE seul)
    uint32_t rtt_us;      // dernier aller-retour HP -> HE -> HP, en µs (écrit par le HP)
    dual::DualMailboxMem box;   // boîte aux lettres HP -> HE -> HP (alignée sur 32 octets)
};

// Même symbole, même adresse dans les deux images (section .bss.dual_shared, 0x02340000).
extern "C" DualShared g_dual;
