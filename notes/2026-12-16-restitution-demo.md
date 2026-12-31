# Restitution démo — état du firmware bi-cœur T8 (pipeline_dual)

Analyse en lecture seule du code (`cpp/pipeline_dual/`, `cpp/detector_runner/`, `cpp/pipeline_runner/`), sans carte ni compilation. L'affichage se fait sur le HP ; l'espèce du HE arrive avec **un tour de retard** (pipelining T8).

---

## Tableau : exigence → état → travail restant

| Exigence | État | Fichier:ligne | Travail restant (estimation) |
|---|---|---|---|
| **REQ-021** image annotée sur le LCD | ✅ `detector_runner/main.cpp:138-163`, `pipeline_runner/main.cpp:431-483` | Aucun sur le HP. Le HE n'a **pas de LCD** (il n'appelle pas `board.cpp`) — l'affichage complet reste sur le HP. |
| ✅ **Validé (humain, 2026-12-16)** (HP seul) | `detector_runner/main.cpp:138-163`, `pipeline_runner/main.cpp:431-483` | Aucun sur le HP. Le HE n'a **pas de LCD** (il n'appelle pas `board.cpp`) — l'affichage complet reste sur le HP. Image annotée vue à l'œil par l'humain sur le LCD, images HP `1c834a50` / HE `fab86c6b`. |
| **REQ-022** nom d'espèce au-dessus de chaque boîte | ✅ **Validé (humain, 2026-12-16)**, avec le **décalage d'un tour** | `pipeline_dual/dual_hp_publish.cpp:59-66` publie l'espèce dans `g_chain` ; `detector_runner/main.cpp:259` dessine **avant** `dual_poll()` | Aucun. L'humain confirme que le nom d'espèce s'affiche au-dessus de chaque animal, avec le décalage d'un tour prévu (espèce de l'image N-1 affichée avec les boîtes de l'image N) — comportement du pipelining T8, pas un défaut. |
| **REQ-023** temps d'inférence sur la console série | ✅ **Fait** (HP) | `detector_runner/main.cpp:277-288` (1 image / 16) ; `pipeline_dual/dual_shared.hpp:22-35` expose `rtt_us`, `e2e_us`, `hp_crop_us`, `hp_stalls` | Compléter la ligne console HP pour y ajouter : `HE classify`, `RTT`, `E2E`, `stalls`. ½ j. |

---

## Ce qui est déjà fait dans le firmware bi-cœur T8

### Affichage (REQ-021)
- **HP seul** : `detector_runner/main.cpp:138-163` (`draw_frame`) dessine l'image du détecteur (RGB888 → LCD via `display::blit_rgb888_scaled`), les rectangles (`display::draw_rect`) et les libellés (`display::draw_text`) — même code que `pipeline_runner/main.cpp:431-483`.
- Gestion du miroir (`LCD_MIRROR`) : `detector_runner/main.cpp:150-154`, `pipeline_runner/main.cpp:469-470`.
- Statistiques en incrustation (FPS, NPU, caméra, prétraitement, décodage) : `detector_runner/main.cpp:122-135`.
- **HE** : `main_he.cpp:4-5` — pas de caméra, pas de LCD, pour ne pas réserver le tampon LCD de 768 Kio en SRAM0.

### Espèce au-dessus de la boîte (REQ-022)
- **Côté HE** : `main_he.cpp:72-116` (`serve`) classifie chaque imagette (et son miroir si `PIPELINE_FLIP` implicite), écrit `class_id`, `score`, `logits` dans la réponse.
- **Côté HP** : `dual_hp_publish.cpp:59-66` (`pump`) recopie la réponse du HE dans `g_chain.species[i]` et `g_chain.logits[i]`.
- **Problème** : dans `detector_runner/main.cpp:259`, `draw_frame` est appelé **avant** `dual_poll()` (l. 227) → l'image affichée à l'écran n'a **pas encore** les espèces de l'image courante ; elle a celles de l'image précédente (ou aucune pour la 1ʳᵉ).
- **Vote** : absent du bi-cœur (le `PIPELINE_VOTE` de `pipeline_runner` n'est pas activé côté HP).

### Temps sur la console (REQ-023)
- `detector_runner/main.cpp:277-288` : une ligne tous les 16 tours (≈ 12 caractères @ 115 200 bauds ≈ 1 ms) : FPS, caméra, prétraitement, NPU, décodage, affichage, détections + détail par détection (classe, score, boîte).
- Côté bi-cœur : `dual_shared.hpp:22-35` expose `rtt_us` (publication → réponse), `e2e_us` (capture → réponse), `hp_crop_us`, `hp_stalls`, `hp_stall_us_max`, `hp_dropped` — lisibles par J-Link (`mem32 &g_dual`), **pas encore sur la console**.

---

## Comportement en direct avec la caméra (démo)

| Paramètre | Réglage actuel (CMake) | Effet sur la démo |
|---|---|---|
| **Résolution détecteur** | 416 × 416 (`MODEL_DIR` → export 416) | 7,8–8,3 img/s sur HP seul ; 8,8 img/s en bi-cœur pipeliné (scène vide) |
| **Imagette classifieur** | 128 × 128 (`patch_side` écrit par HE, l. 131 `main_he.cpp`) | Classifieur HE : ~46,5 ms par réponse (2 inférences miroir) |
| **Miroir (PIPELINE_FLIP)** | Implicite côté HE : `main_he.cpp:103-109` moyenne les codes (même code que `pipeline_runner:276-290`) | Gain de précision, ×2 inférences par animal |
| **Vote (PIPELINE_VOTE)** | **Non activé** sur le bi-cœur | L'espèce affichée = celle de l'image seule (ou image N-1 si affichage différé ajouté) |
| **Seuil confiance** | `model::params::kConfThreshold` = 0.25 (export) | REQ-010 |
| **Seuil IoU NMS** | `model::params::kNmsIou` = 0.45 (export) | REQ-011 |
| **Max détections** | `DETECTION_MAX_DET = 5` (CMake, défaut) | REQ-012 |
| **Classe « animal »** | Cherchée par nom dans `model::params::kClasses` (`detector_runner/main.cpp:249-251`) | Seules ces boîtes partent au HE |

**Latences mesurées** (carte, 2026-12-16, `artifacts/mesures/20261216-055818-bi-coeur.json`) :
- Scène vide : tour 112 ms (capture 33 ms, détecteur 59 ms) → 8,8 img/s
- `e2e_us` (bout en bout) : 117 ms moy., 131 ms max (3 images avec animaux)
- HE `classify_us` (RTT) : 46,5 ms ; HP `crop_us` : 4,7 ms
- `hp_stalls = 0` (le HE ne bloque plus le HP)

---

## Réglages CMake applicables au bi-cœur (`cpp/pipeline_dual/CMakeLists.txt`)

| Option | Défaut | Rôle |
|---|---|---|
| `ALIF_SUBSYSTEM` | **HP** ou **HE** | Cible de compilation (deux builds séparés) |
| `MODEL_DIR` | (obligatoire) | Export AIDGE généré (`generated/`) pour le détecteur (HP) ou classifieur (HE) |
| `DETECTION_MAX_DET` | 5 | REQ-012, passé aux deux cœurs |
| `LCD_IMAGE_SCALE` | 1 | Zoom entier sur le LCD (HP seulement) |
| `DUAL_TRIAL` | OFF | Firmware d'essai aller-retour (T4) au lieu du détecteur |
| `DUAL_SELFTEST_FEED` | OFF | Remplace chaque capture par une image embarquée (mesure sans geste) |
| `DUAL_SELFTEST_IMAGE` | (fichier .rgb) | Image RGB888 brute 416×416 pour `DUAL_SELFTEST_FEED` |
| `ACTIVATION_BUF_SZ` | HP: 0x200000 (2 Mio), HE: 0x80000 (512 Kio) | Arène TFLM par cœur |
| `TARGET_BOARD` | AppKit-e7 | Carte cible |
| `ALIF_CAMERA_MODULE` | MT9M114 | Module caméra (MT9M114 pour notre kit) |

---

## Travail restant pour une démo complète (J4)

1. ✅ Fait — **Affichage différé d'une image** (REQ-022) : dans `detector_runner/main.cpp`, stocker `g_chain` de l'image N-1 et l'afficher à l'image N, après `dual_poll()`. ~½–1 jour.
2. **Console enrichie** (REQ-023) : ajouter `HE classify`, `RTT`, `E2E`, `stalls` dans la ligne `printf` (l. 279-282). ~½ jour.
3. **Vote inter-images** (optionnel, gain robustesse) : porter `PIPELINE_VOTE` de `pipeline_runner` vers le bi-cœur (nécessite `g_vote` côté HP, lecture par J-Link). ~1 jour.
4. **Vérifier `LCD_MIRROR` cohérent** : le HP fait `display::blit_rgb888_scaled(..., LCD_MIRROR)` (l. 144), mais le HE recadre dans l'image **non miroirée** (l. 135 `dual_hp_publish.cpp`) — correct car les boîtes sont en coordonnées image capteur. À confirmer en démo.
5. ✅ Fait — **Test réel sur carte** : flasher les deux images (HP @ 0x80008000, HE @ 0x80300000), vérifier l'affichage, la console, et `g_dual` par J-Link.