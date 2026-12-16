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
    uint32_t sync_mode;   // 0 pipeline (double tampon), 1 séquentiel
    uint32_t he_arena;    // octets d'arène utilisés par le classifieur sur le HE
    uint32_t he_served;   // réponses publiées par le HE (écrit par le HE seul)
    uint32_t rtt_us;      // dernier délai publication -> réponse lue, en µs (écrit par le HP)
    // Paramètres du classifieur, écrits par le HE avant he_ready : le HP recadre à leur mesure
    uint32_t patch_side;  // côté de l'imagette du classifieur
    float crop_margin;    // marge de recadrage relative (kCropMargin du classifieur)
    uint32_t he_rejected;   // imagettes rejetées comme « fond » (DUAL_REJET_MARGE ; écrit par le HE seul, remis à 0 par le HP au boot)
    uint32_t he_classified; // imagettes classées par le HE depuis le démarrage (écrit par le HE seul)
    uint32_t reserved0[4];
    // Statistiques du HP (écrites par lui seul)
    uint32_t hp_posted;       // demandes publiées
    uint32_t hp_collected;    // réponses lues
    uint32_t hp_stalls;       // fois où le HP a dû attendre un emplacement libre
    uint32_t hp_stall_us_max; // plus longue attente d'un emplacement
    uint32_t e2e_us;          // dernière image : de la fin de capture à la réponse lue
    uint32_t e2e_us_max;
    uint32_t hp_crop_us;      // dernier recadrage des imagettes par le HP
    uint32_t hp_dropped;      // demandes non envoyées (HE absent ou en retard)
    dual::DualMailboxMem box;   // boîte aux lettres HP -> HE -> HP (alignée sur 32 octets)
    // Poignée de main de démarrage (REQ-035), sur sa propre ligne de cache : écrite par le HP seul (puis nettoyée en
    // SRAM), lue par le HE seul (après invalidation). 0 = le HP démarre ; sinon identifiant du démarrage du HP.
    alignas(32) uint32_t boot_id;
    uint32_t boot_id_pad[7];
};

// Même symbole, même adresse dans les deux images (section .bss.dual_shared, 0x02340000).
extern "C" DualShared g_dual;
