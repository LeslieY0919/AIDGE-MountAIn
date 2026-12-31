// Scène synthétique partagée par la caméra, les deux « NPU » et le contrôle. Chaque trame porte son numéro dans ses
// couleurs : si un recadrage prend la mauvaise image, si une trame est réécrite pendant sa lecture, ou si une réponse
// du HE est rendue à une autre image, l'espèce obtenue n'est plus celle qu'on attend.
//   rouge (5 bits) : numéro de la trame modulo 32, sur toute la scène
//   vert (6 bits)  : (tuile + 1) × 8 sur une tuile, nombre d'animaux × 8 + 4 sur les deux repères
//   bleu (5 bits)  : 8 sur la moitié gauche d'une tuile, 24 sur la droite (vérifie l'imagette en miroir)
#pragma once
#include <cstdint>

namespace scene {
constexpr int kCote = 320, kTuiles = 5, kDemi = 44, kBoite = 32, kPas = 16;
// Centres des tuiles, en pixels de l'entrée du détecteur : ce sont aussi des centres de cellules de 16
constexpr int kX[kTuiles] = {56, 168, 264, 88, 232};
constexpr int kY[kTuiles] = {88, 88, 88, 232, 232};
constexpr int kRepereX = 12, kRepereY[2] = {12, 308}, kRepereDemi = 7;
constexpr int kBleuGauche = 8, kBleuDroite = 24;
constexpr int kFond = 10;             // dernière classe du classifieur
constexpr float kPasScore = 0.125f;   // échelle des sorties de classe du détecteur
constexpr int kScoreBase = 64;        // code du score de la trame 0 : logit nul une fois le plancher ôté

inline int animaux(int k, uint32_t impose) { return impose <= 5 ? static_cast<int>(impose) : k % 6; }
inline int espece(int k, int tuile) { return (k + tuile) % 11; }   // 10 = « fond » : imagette rejetée par le HE
inline uint16_t rgb565(int r, int g, int b) { return static_cast<uint16_t>(r << 11 | g << 5 | b); }

// Niveau d'origine depuis un octet RGB888 (0-255) ou un code int8 du réseau (0-127)
inline int niveau(int v, int plein, int max) { return (v * plein + max / 2) / max; }
struct Couleur { int r, g, b; };
inline Couleur lire_octets(const uint8_t* p) {
    return {niveau(p[0], 31, 255), niveau(p[1], 63, 255), niveau(p[2], 31, 255)};
}
inline Couleur lire_codes(const int8_t* p) {
    return {niveau(p[0], 31, 127), niveau(p[1], 63, 127), niveau(p[2], 31, 127)};
}
inline bool proche(int a, int b) { return a - b <= 1 && b - a <= 1; }
}  // namespace scene
