// Zone d'échange avec le banc (scripts/dev/simuler_bicoeur.py), en SRAM8, une par cœur. Le banc lit l'ordre des champs
// dans ce fichier : un champ uint32_t par ligne. Rien ici n'existe dans le vrai firmware.
#pragma once
#include <stdint.h>

struct Controle {   // écrit par le banc, lu par le firmware simulé
    volatile uint32_t graine;          // tirages au hasard (0 : valeur fixe)
    volatile uint32_t npu_ms_min;      // durée d'une inférence, tirée dans l'intervalle
    volatile uint32_t npu_ms_max;
    volatile uint32_t npu_echec;       // une inférence sur N échoue (0 : jamais)
    volatile uint32_t trame_ms;        // période du capteur, en flux libre
    volatile uint32_t camera_muette;   // 1 : le capteur n'envoie plus rien
    volatile uint32_t camera_echec;    // une capture sur N ne rend pas d'image (0 : jamais)
    volatile uint32_t sans_crochet;    // une inférence sur N se passe sans le crochet du NPU (0 : jamais)
    volatile uint32_t animaux;         // 0 à 5 : nombre imposé ; au-delà : varie d'une image à l'autre
};

struct Releve {   // écrit par le firmware simulé, lu par le banc ; survit aux resets
    volatile uint32_t demarrages;
    volatile uint32_t sorties_de_main;
    volatile uint32_t faute_cpu;
    volatile uint32_t profil_sans_debug;     // demandes de profil où keep_debug n'a pas ajouté PD_DBSS
    volatile uint32_t inferences;
    volatile uint32_t inferences_en_echec;
    volatile uint32_t entrees_modifiees;     // l'entrée du NPU a changé pendant l'inférence
    volatile uint32_t incoherences;          // image ou imagette faite de deux trames
    // HP
    volatile uint32_t trames;
    volatile uint32_t tours;
    volatile uint32_t tour_max_ms;
    volatile uint32_t sans_crochet_faits;
    volatile uint32_t images_hors_ordre;
    volatile uint32_t resultats;             // images rendues à g_chain avec au moins un animal
    volatile uint32_t resultats_hors_ordre;
    volatile uint32_t boites_fausses;
    volatile uint32_t recadrages_faux;
    volatile uint32_t especes_justes;
    volatile uint32_t especes_fausses;
    volatile uint32_t sans_espece;
    volatile uint32_t reset_demande;         // dual_hp_defaut_reset() : le banc réinitialise le seul HP
    // HE
    volatile uint32_t directes;
    volatile uint32_t miroirs;
};

#ifdef RTSS_HP
#define CONTROLE ((struct Controle*)0x63200000u)
#define RELEVE ((struct Releve*)0x63200100u)
#else
#define CONTROLE ((struct Controle*)0x63210000u)
#define RELEVE ((struct Releve*)0x63210100u)
#endif
