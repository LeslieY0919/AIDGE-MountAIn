# Audit du chemin chaud du HP hors NPU (2026-12-19, agent 09, cycle 69)

Analyse en lecture seule : code de `cpp/`, SDK du porteur (`external/organisateur/alif_aidge_sdk/`, abrégé `SDK/`),
HAL caméra du kit (`SDK/third_party/mlek/camera/source/alif/source/`, abrégé `HAL/`), et image HP v2 archivée
(`artifacts/firmware/bicoeur-512-fond12-v2-2026-12-16/pipeline_dual_hp.axf`, lue par `nm`, `objdump`, `size`).
Rien n'a été compilé, modifié ni lancé sur la carte. **Tous les gains sont [POSÉ]** tant qu'ils ne sont pas mesurés.

## Point de départ (MESURÉ, images v2, scène vide)

Tour 183,05 ms = capture 49 + prétraitement 9 + détecteur 104 + affichage 17 + reste 4 (`g_stats`, cycle 63).
5 animaux : recadrage HP 23,9 ms, tour 216 ms, `e2e` 320 / 331 ms. Hors NPU : 79 ms, soit 43 % du tour.

## Ce que fait réellement le code (réponses aux questions de la tâche)

**Capture.** `board::camera_init` (`SDK/runtime/board.cpp:48`) configure la caméra en `HAL_CAMERA_MODE_SINGLE_FRAME`.
La boucle (`cpp/detector_runner/main.cpp:228-230`) attend la trame lancée au tour précédent puis relance aussitôt la
suivante : **l'exposition et le transfert CSI/CPI (DMA vers `raw_image`) sont déjà recouverts** avec le traitement.
Le capteur tourne à 30 img/s en 1280 × 720 (`cam_aet_*_frame_rate = 0x1E00`, `SDK/third_party/cmsis-alif/components/Source/MT9M114_Camera_Sensor.c:346-352`
et suivantes) : une trame instantanée arrive en ≤ 67 ms, alors que ~134 ms séparent `camera_start` du `camera_wait`
suivant. L'attente réelle est donc probablement ≈ 0 [POSÉ]. **Les 49 ms de « capture » sont du calcul CPU**, fait
dans `camera_wait` → `hal_camera_get_captured_frame` (`HAL/hal_camera_alif.c:214-229`) :

1. `SCB_CleanInvalidateDCache()` sur tout le cache (`HAL/hal_camera_alif.c:224`) — bon marché, le cache est en
   *write-through* ;
2. `frame_crop` en place (`HAL/image_processing.c:70`, appelé par `crop_and_interpolate`, `:435`) : recadrage
   central 1280 × 720 → 720 × 720 en RGB565 (`calculate_crop_dims`, `:416`), soit ~1 Mo déplacé ligne par ligne ;
3. `resize_image_RGB565` (`HAL/image_processing.c:243`) : bilinéaire 720 × 720 RGB565 → 512 × 512 RGB888. Le chemin
   Helium (`MVE_GOOD`, actif avec GCC 13.3 : 9 instructions vectorielles dans le désassemblage) ne traite qu'**un
   pixel par itération** (`:291`) : *gather* des 4 coins, passage par une pile de 64 octets (`vst4q_u8`, `:320`),
   4 relectures, puis écriture prédiquée de 3 octets.

Ajustement sur les trois résolutions mesurées (capture 24 ms en 320, 33 en 416, 49 en 512) :
capture ≈ 8,6 ms + 0,153 µs × pixels de sortie (≈ 61 cycles par pixel à 400 MHz). En 512 : **~40 ms de
redimensionnement, ~9 ms fixes** (recadrage, cache, attente résiduelle) [POSÉ ; la mesure en 320 vient d'un autre
firmware, `detector_runner` du 2026-12-08]. Le HAL chronomètre déjà ces étapes : `tprof2` (recadrage) et `tprof3`
(redimensionnement), en cycles, globales en DTCM (`0x20005828` et `0x20005824` dans l'image v2,
`SDK/third_party/mlek/platform/source/platform_drivers.c:83`). **Les relire par la J-Link tranche la répartition
sans toucher au firmware** (point P0).

**Résolution.** Le capteur envoie 1280 × 720 RGB565 (seule configuration acceptée par le HAL,
`HAL/../include/image_processing.h:39-44`). Le pilote du capteur écrit lui-même ses registres de fenêtre et de
sortie (`cam_crop_window_*`, `cam_output_width/height`, `MT9M114_Camera_Sensor.c:346-352`) : le MT9M114 a un
recadreur et un réducteur internes, il pourrait donc livrer directement 720 × 720 → 512 × 512 (point 8).
Au passage : le recadrage central jette **44 % du champ horizontal** du capteur (voir « en passant »).

**Prétraitement.** `image::rgb888_to_codes` (`SDK/runtime/image_convert.cpp:14-17`) : table de 256 octets, une
lecture, une indirection et une écriture d'octet par composante (boucle de 4 instructions scalaires à
`0x01002894`). 9 ms pour 786 432 octets = 4,6 cycles par octet. La table `g_lut` est déjà en DTCM. Vectorisable sans
difficulté (point 1). Fusion avec la capture possible mais elle casse le rejeu (voir point 5, risques).

**Affichage.** `display::blit_rgb888_scaled` (`SDK/runtime/display_draw.cpp:73-91`) : scalaire, une conversion
RGB565, deux tests de bornes et une écriture de 16 bits par pixel ; 512 colonnes calculées pour 480 affichées.
17 ms / 262 144 pixels ≈ 26 cycles par pixel. Le dessin écrit directement dans le tampon que balaie le CDC200
(tampon unique : déchirement possible).

**Copies et placement.**
- MPU du kit (`SDK/third_party/mlek/platform/source/platform_drivers.c:712-714`) : toute la plage
  `0x01000000-0x0FFFFFFF` (SRAM0 et SRAM1) est en `NORMAL_WT_RA_TRANSIENT` — **cache en écriture immédiate, sans
  allocation à l'écriture**. Chaque `strb`/`strh` scalaire part sur le bus : c'est la cause commune de la lenteur
  du prétraitement, du redimensionnement, du blit et du recadrage des imagettes.
- Placement relevé dans l'image v2 : `raw_image` 1 843 200 o en SRAM0 `0x02000000` (cible DMA du CPI, doit y
  rester) ; `rgb_image` 786 608 o en SRAM0 `0x021C2000` ; `g_framebuffer` 768 000 o en SRAM0 `0x022820C0` ;
  arène 2 Mio en SRAM1 `0x08000000` ; `g_dual` en SRAM0 `0x02340000` (`SDK/linker/AE722F80F55D5-RTSS-HP.ld:165-175`).
- DTCM (1 Mio, zéro attente) : occupée jusqu'à `0x2001D160` (données, `.bss`, tas de 94 208 o), pile en haut
  (`0x200F8000`) : **896 672 o libres**. `rgb_image` (786 608 o) y tient, il resterait 110 064 o (point 2).
- Copie évitable : le `frame_crop` en place (~1 Mo lu et écrit) ne sert qu'à décaler l'origine ; un
  redimensionnement qui prend un pas de ligne lirait directement dans la trame 1280 × 720 (dans le point 5).
- Le CPU du HP attend sans rien faire pendant les 104 ms du NPU (`g_runner.invoke()`, `main.cpp:254`) ;
  `ethosu_semaphore_take` est faible dans le pilote (`SDK/third_party/ethos-u-core-driver/src/ethosu_driver.c`,
  bloc `weak` vers la ligne 218 et suivantes) et peut être remplacé sans modifier le SDK (point 7).

## Points classés par gain rapporté au coût

Coût : F = faible (≤ 1 jour, une fonction), M = moyen (2-3 jours), É = élevé. Agent : 01 socle, 02 bi-cœur,
03 détecteur/export, 05 terrain. « Rejeu 48 » = `replay_chain.py --axf` sur les 48 images, comparé à la référence
TOSA fond12 (58/58 boîtes et espèces). Toute modification se termine par `python scripts/dev/verifier.py`.

| # | Emplacement | Constat | Gain estimé [POSÉ] et justification | Coût | Risque | Vérification | Agent |
|---|---|---|---|---|---|---|---|
| P0 | `platform_drivers.c:83` (`tprof2`, `tprof3`) ; `scripts/board/lire_dual.py` | La capture de 49 ms n'est pas décomposée ; le HAL chronomètre déjà recadrage et redimensionnement | 0 ms, mais tranche la répartition attente / recadrage / redimensionnement avant tout travail | très F (lecture J-Link, aucun firmware) | nul | `lire_dual.py` étendu : `tprof2/400 000` et `tprof3/400 000` en ms sur 40 lectures ; attendu ≈ 3 et ≈ 40 ms | 01 |
| 1 | `SDK/runtime/image_convert.cpp:14` appelé par `cpp/detector_runner/main.cpp:252` | LUT scalaire octet par octet, 4,6 cycles/o, écritures d'octets en SRAM1 *write-through* | **−7 ms** (9 → ~2) : en Helium, 16 octets par instruction (`vmullb/vmullt.u8` + arrondi + `vqmovn`, ou *gather* d'octets dans `g_lut` en DTCM), écritures de 128 bits ; il reste la bande passante (786 Ko lus, 786 Ko écrits) | F (une fonction dans `cpp/`, appelée à la place de celle du SDK) | nul si l'égalité avec la table est vérifiée sur les 256 valeurs (test hôte exhaustif) | test hôte 256 valeurs ; rejeu 48 identique octet pour octet ; `preprocess_ms` par `lire_dual.py` | 02 |
| 2 | `SDK/linker/AE722F80F55D5-RTSS-HP.ld:168` ; nouveau fragment comme `cpp/pipeline_dual/dual_shared.ld` | `rgb_image` (lu par prétraitement, blit, recadrage des imagettes ; écrit par le redimensionnement) est en SRAM0 *write-through* alors que 896 Ko de DTCM sont libres | **−3 à −6 ms** seul (786 Ko d'écritures d'octets du redimensionnement et trois relectures passent en TCM) ; amplifie 1, 3, 5 et 6. Libère 786 Ko de SRAM0 (utile au point 7) | très F : second `-T` avec `INSERT BEFORE .bss.sram0` qui place `.bss.camera_frame_bayer_to_rgb_buf` en DTCM, sans toucher au SDK | marge DTCM réduite à 110 Ko (tas et pile inchangés) ; aucun DMA ne lit ce tampon (vérifié : CPI → `raw_image`, NPU → arène, HE → `g_dual`) ; la J-Link du rejeu écrit en DTCM sans difficulté | `arm-none-eabi-nm` (adresse en `0x2xxxxxxx`) ; `dual_mem_check.py` ; rejeu 48 ; `capture_ms`, `preprocess_ms`, `draw_ms` | 02 |
| 3 | `SDK/runtime/display_draw.cpp:73-91` appelé par `main.cpp:149` | Blit scalaire, 26 cycles/pixel, écritures de 16 bits en SRAM0 *write-through*, 32 colonnes calculées hors écran | **−13 à −14 ms** (17 → 3-4) : Helium à 8 pixels par itération (dé-entrelacement RGB888 par *gather*/`vldrb` à pas 3, empaquetage 565 par `vsli`/`vsri`, écriture de 128 bits), boucle bornée à l'avance sur 480 colonnes | F à M (fonction dans `cpp/`, garder `LCD_MIRROR`/`LCD_ROTATE_180`) | visuel seulement ; aucune incidence sur détection ni espèces | capture d'écran ou photo ; `draw_ms` | 02 |
| 4 | `cpp/crop/crop.cpp:14`, `:58` ; appelé par `cpp/pipeline_dual/dual_hp_publish.cpp:135` | Recadrage des imagettes : une division (`source_position`) par pixel et par ligne, 117 cycles/pixel (4,8 ms par imagette 128 × 128), lecture en SRAM0, écritures d'octets | **−3,5 ms par animal, −17 ms sur 5 animaux** (tour 216 → ~199, `e2e` 320 → ~303) : table des 128 positions x calculée une fois par imagette (gain ×2 attendu), puis Helium sur 4 pixels ; plus encore si point 2 | F | parité stricte avec la référence Python du recadrage si l'arithmétique entière reste identique | `make check-crop`/`verifier.py` (parité C++ ↔ Python) ; rejeu 48 : `patch_hash` identiques ; `hp_crop_us` sur le selftest 5 animaux | 02 |
| 5 | `HAL/image_processing.c:243` et `:435`, appelés par `HAL/image_processing.c:703` ; à remplacer par `--wrap=crop_and_interpolate` (même mécanisme que `cpp/classifier_runner/`) | Redimensionnement à 1 pixel par itération (~61 cycles/pixel, ~40 ms) précédé d'un `frame_crop` en place inutile (~1 Mo, ~3 ms) | **−30 à −35 ms** : redimensionnement séparable (pondération horizontale d'une ligne en vecteurs de 8 pixels, puis verticale), lecture directe dans la trame 1280 × 720 avec un pas de ligne (plus de `frame_crop`), sortie en DTCM | M | **la fusion avec le prétraitement (écrire les codes int8 dans le même passage) casse le rejeu** : `replay_chain.py` remplace `rgb` après `camera_wait` (`main.cpp:248`), les codes doivent rester calculés depuis `rgb` ; garder l'arithmétique entière du HAL (`FRAC_BITS`, demi-pixel) pour une image identique octet pour octet | test hôte : sortie identique à `resize_image_RGB565` du HAL sur trames aléatoires ; `tprof3`/`capture_ms` ; rejeu 48 (non affecté) | 02 |
| 6 | `cpp/detector_runner/main.cpp:282-284` | Affichage à chaque tour | **−8,5 ms en moyenne** si l'image n'est rafraîchie qu'un tour sur deux (−1,5 ms après le point 3) | très F (option CMake) | cadence irrégulière d'un tour à l'autre ; écran moins fluide ; REQ-021 tenue | `loop_ms` sur 40 lectures (alternance) | 02 |
| 7 | `main.cpp:254` ; `ethosu_semaphore_take` faible (`ethosu_driver.c`) | Le CPU HP est inactif pendant 104 ms de NPU, puis fait 75 ms de travail en série | **jusqu'à −70 ms** avant les points 1-5 (tour → ~110 ms : max(NPU + décodage + publication, travail CPU)) ; **−15 à −20 ms** après eux. Faire pendant l'attente du NPU le redimensionnement de l'image N+1 (trame déjà arrivée : ≤ 67 ms) et le blit de l'image N | É : deuxième tampon `rgb` (786 Ko, possible en SRAM0 après le point 2), découpe du travail en tranches dans `ethosu_semaphore_take` | contention SRAM entre CPU et NPU (le NPU lit l'arène en SRAM1, le CPU travaillerait en SRAM0/DTCM) ; un tour de latence d'affichage en plus ; rejeu à adapter | `npu_ms` inchangé (sinon contention) ; tour ; `e2e_us` ; rejeu 48 | 02 |
| 8 | `MT9M114_Camera_Sensor.c:346-352` (registres `cam_crop_window_*`, `cam_output_*`) ; `HAL/../include/image_processing.h:39` | Le capteur livre 1280 × 720 que le CPU recadre et réduit | **−45 ms** seul (il ne reste que RGB565 → RGB888, ~1-2 ms en Helium) ; −5 à −8 ms après le point 5 ; **−1,3 Mo de SRAM0** (`raw_image` 1,84 Mo → 512 Ko) | É : écritures I²C du capteur après `camera_init`, taille de trame du CPI fixée par le RTE du SDK | **change l'image vue en direct** (filtre du réducteur du capteur ≠ bilinéaire du HAL) : à valider sur le terrain ; le rejeu, lui, n'est pas affecté | photo de l'écran ; `capture_ms` ; série terrain (05) avant adoption | 02 + 05 |
| 9 | `cpp/pipeline_dual/dual_hp_publish.cpp:139` et `main_he.cpp:106` | FNV-1a octet par octet sur chaque imagette (49 152 o), multiplication en chaîne : ~0,5 ms par animal sur le HP, ~1,2 ms sur le HE à 160 MHz | −2,5 ms HP et −6 ms HE sur 5 animaux, si le contrôle d'intégrité passe sous option (gardé pour le rejeu) ou en CRC matériel | F | perte du contrôle d'intégrité HP → HE hors rejeu | rejeu 48 avec l'option active ; `hp_crop_us`, `classify_us` | 02 |
| 10 | `main.cpp:304` | `printf` d'environ 150 caractères à 115 200 bauds une image sur 16 (~13 ms ce tour-là si l'UART est bloquante) | −0,8 ms en moyenne (une image sur 64), surtout moins de gigue | très F | REQ-023 garde une trace console | `loop_ms` sur 64 tours | 02 |

**Cumul estimé** des points 1 à 5 [POSÉ] : hors NPU de 75 ms à ~20 ms, tour de 183 à ~128 ms (5,4 → ~7,8 img/s) en
scène vide, sans toucher au détecteur ni aux résultats. Le point 7 viserait ensuite ~110 ms. Ordre conseillé :
P0 (mesurer), 2 puis 1 (une demi-journée à eux deux), 3, 4, 5 ; 7 et 8 seulement si le besoin de cadence le justifie.

## Remarqués en passant (non creusés)

- **Robustesse, capture** : après une erreur du CPI, `hal_camera_get_captured_frame` laisse l'état à
  `HAL_CAMERA_STATUS_ERROR` (`HAL/hal_camera_alif.c:220`), `hal_camera_stop` ne le remet pas à `STOPPED`, et
  `hal_camera_start` refuse alors de repartir (`:180`) : `main.cpp:230` fait `return 1` et **le HP s'arrête
  définitivement sur une seule erreur de trame** (débordement de FIFO par exemple). De même, une inférence en échec
  (`main.cpp:256`) arrête le HP. La machine à états (CLAUDE.md §5 : Défaut → Démarrage après 2 s, REQ-035) n'est pas
  réalisée. Correctif probable : réinitialiser la caméra ou faire un reset logiciel après N échecs. Agent 02.
- **Champ de vision** : `calculate_crop_dims` (`HAL/image_processing.c:416`) garde le carré central 720 × 720 de la
  trame 16:9 et jette 44 % de sa largeur. Une entrée non carrée (déjà notée dans AGENTS.md) ou un recadrage moins
  serré élargirait la zone surveillée. Agents 03 et 05.
- **Convention d'entrée** : `code = round(pixel × 127 / 255)` ne garde que 7 bits par composante. Un export avec
  `code = pixel − 128` (échelle 1/255) rendrait le prétraitement trivial (`XOR 0x80`) et garderait le 8e bit ; à
  évaluer en précision par l'agent 03 (changement d'export, parité à refaire).
- **Affichage** : tampon d'écran unique, écrit pendant que le CDC200 le balaie (déchirement). Un double tampon coûte
  768 000 o de SRAM0. Le CDC200 sait aussi afficher une couche RGB888 directement depuis un tampon, ce qui
  supprimerait le blit ; à examiner seulement si le point 3 ne suffit pas.
- **Mémoire SRAM0** : après `g_dual` (fin `0x023B82A0`), il reste 294 Ko libres jusqu'à `0x02400000`. La région
  `DUAL_SHARED` réserve 768 Kio pour 492 Ko occupés.
- **Cache** : `SCB_CleanInvalidateDCache()` sur tout le cache à chaque trame (`HAL/hal_camera_alif.c:224`) ; avec
  le *write-through*, coût faible ; une invalidation de la seule plage `raw_image` suffirait.
- **Hors périmètre de cette note** : les poids du détecteur sont en MRAM (`g_model_data` à `0x80031ED0`,
  1,86 Mo) ; la configuration mémoire de Vela (`--memory-mode`, `--system-config`) et `--optimise` feront l'objet
  d'une note séparée sur l'export.

## Commandes utilisées (lecture seule)

```sh
source scripts/board/env.sh
A=artifacts/firmware/bicoeur-512-fond12-v2-2026-12-16/pipeline_dual_hp.axf
arm-none-eabi-size -A $A                        # sections, place DTCM
arm-none-eabi-nm -S $A | grep -E "raw_image|rgb_image|g_framebuffer|g_arena|tprof"
arm-none-eabi-objdump -d --no-show-raw-insn $A --start-address=0x01002894 --stop-address=0x010028b8   # LUT
```
