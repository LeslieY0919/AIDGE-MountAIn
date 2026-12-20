// Mode démo du HP (-DDUAL_DEMO=ON) : la trame de la caméra est remplacée par une image écrite par le PC dans la
// SRAM8 par la J-Link, pendant que le cœur tourne. Protocole et pièges : notes/2026-12-20-mode-demo.md.
//
// Le PC n'écrit jamais dans l'emplacement `courant` ni dans un emplacement publié mais pas encore pris : il attend
// `seq_lu` = dernier `seq` publié, écrit l'image dans l'autre emplacement, puis son format, puis `seq` en dernier. Le HP
// prend l'emplacement de `seq` le plus grand ; sans image nouvelle, il retraite le dernier (l'écran reste vivant) ; sans
// aucune image, ou avec `force_camera` = 1, la caméra sert comme d'habitude. g_demo est en DTCM, hors des caches.
#pragma once
#include <stdint.h>

#define DEMO_MAGIC 0x44454D4Fu   // "DEMO"
#define DEMO_VERSION 1u
#define DEMO_AUCUN 0xFFFFFFFFu
#define DEMO_RGB888 0u           // largeur × hauteur × 3 octets, R V B
#define DEMO_RGB565 1u           // largeur × hauteur × 2 octets, mots de 16 bits petit-boutiste (comme la caméra)

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t magic;          // 0 jusqu'à la fin de l'initialisation par le HP (écrit en dernier)
    uint32_t version;
    uint32_t largeur;        // entrée du détecteur : les images injectées doivent avoir cette taille
    uint32_t hauteur;
    uint32_t slot_octets;    // taille d'un emplacement
    uint32_t slot_adr[2];    // adresses des deux emplacements (SRAM8)
    uint32_t seq[2];         // PC : numéro de l'image de chaque emplacement, écrit APRÈS l'image ; 0 = vide
    uint32_t format[2];      // PC : DEMO_RGB888 ou DEMO_RGB565, écrit avant `seq`
    uint32_t force_camera;   // PC : 1 = ignorer les images injectées (retour à la caméra)
    uint32_t seq_lu;         // HP : dernier `seq` pris (écrit avant la copie : l'autre emplacement est alors libre)
    uint32_t courant;        // HP : emplacement en cours de lecture (0 ou 1), DEMO_AUCUN avant la première image
    uint32_t traitees;       // HP : images injectées fournies à la chaîne (nouvelles + relues)
    uint32_t nouvelles;      // HP : dont images nouvelles
    uint32_t camera;         // HP : appels servis par la caméra (aucune image injectée, ou force_camera)
    uint32_t erreurs;        // HP : image refusée (format ou taille), caméra utilisée à la place
} DemoCtl;

extern volatile DemoCtl g_demo;

// Remplit image_data (largeur × hauteur × 3, RGB888) avec l'image injectée. Rend 1 si c'est fait, 0 si la caméra doit
// servir.
int demo_feed_get(uint8_t* image_data, int largeur, int hauteur);

#ifdef __cplusplus
}
#endif
