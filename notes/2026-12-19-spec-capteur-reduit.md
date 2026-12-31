# Spécification : le MT9M114 livre directement l'image 512 × 512 (agent 09 → agent 02)

Date : 2026-12-19 (cycle 75). Auteur : agent 09 (audit, lecture seule). Mise en œuvre : agent 02, appui de l'agent 01
pour la mesure et de l'agent 03 pour la simulation sur PC.
Sources : `notes/2026-12-19-prospection-chaine.md` (passe 2, S1 à S3), `notes/2026-12-19-audit-chemin-hp.md`
(point 8). Abréviations : `SDK/` = `external/organisateur/alif_aidge_sdk/`, `DRV` =
`SDK/third_party/cmsis-alif/components/Source/MT9M114_Camera_Sensor.c`, `HAL/` =
`SDK/third_party/mlek/camera/source/alif/`.

**Référence** : images v3 (HP `5f19dba5…`), tour 169,6 ms, capture 34 ms, dont redimensionnement Helium
1280×720 → 512 en 32,85 ms (`tprof3`), MESURÉ cycle 71. **Gain visé : capture 34 → 5 à 7 ms, tour ≈ 142 ms
(−28 ms) [POSÉ]**. Le reste du redimensionnement devient une conversion RGB565 → RGB888 de 262 144 pixels
(≈ 3 à 5 ms en Helium [POSÉ], 786 Ko écrits en SRAM write-through).

## 1. Champ de vue : variante (a) recommandée

La v3 garde le carré central de la trame : `calculate_crop_dims` (`HAL/source/image_processing.c:416-427`) donne
720 × 720, décalé de (1280 − 720) / 2 = 280 colonnes, puis le réduit à 512 × 512 (échelle 1,406).

- **(a) recadrage 720 × 720 dans le capteur, puis scaler → 512 × 512. Retenue.** Même champ et même échelle que la
  v3 : les chiffres de précision (rappel 24–48 px, rejeu, pièges photographiques) restent valables, seul le filtre
  de réduction change. Le capteur sait le faire : sa fenêtre de recadrage (`cam_crop_window_*`) s'applique à la
  trame 1280 × 720 actuelle, et le scaler ne fait que réduire (720 → 512 : rapport 1,406, autorisé). La largeur de
  sortie doit être un multiple de 4 : 512 convient. Le pilote d'Alif applique déjà ce schéma dans ses
  configurations 3 à 5 (`DRV:389-393`, `429-433`, `469-473` : fenêtre 1280 × 960 → 640 × 480, 320 × 240 ou
  320 × 320). Les registres de lecture et de cadence (`DRV:332-335`, `354-355`) ne changent pas, donc la cadence
  reste à 30 img/s, avec une bande passante MIPI 3,5 fois plus faible. Alignement de la fenêtre : décalages et
  tailles pairs (280, 0, 720, 720) [POSÉ, d'après la règle du pilote Linux ; à confirmer par l'état `OK` du
  *change-config*].
- (b) sortie 512 × 288 sur toute la largeur, puis letterbox 512 × 512 : le champ est complet, mais l'échelle tombe
  à 2,5, soit des animaux 1,78 fois plus petits. La piste 28 a montré que la pleine largeur coûte en résolution, et
  il faudrait refaire toutes les mesures de précision. **Écartée pour cette option.** Elle reste possible plus tard
  avec les mêmes registres (fenêtre 1280 × 720, sortie `0x0200` / `0x0120`).

## 2. Ce qui dépend aujourd'hui de la trame pleine résolution

| Élément | Source actuelle | Effet de la variante (a) |
|---|---|---|
| Affichage LCD | `draw_frame` (`cpp/detector_runner/main.cpp:143-149`) affiche l'image **512 RGB888** (`rgb`) par `blit_rgb888_scaled(…, kImg, kImg, kScale, LCD_MIRROR)` | aucun : même tampon, même échelle |
| Imagettes du classifieur | `crop::crop_rgb888(rgb, side, side, …)` (`cpp/pipeline_dual/dual_hp_publish.cpp:135`) recadre dans l'image **512** | aucun : le classifieur ne voit jamais la trame 1280 × 720, donc il n'est pas dégradé |
| Détecteur | `rgb` 512 → prétraitement → codes int8 | seul consommateur dont l'entrée change (filtre du scaler) |
| `raw_image` | `static uint8_t raw_image[1280*720*2]` dans `.bss.camera_frame_buf` (`HAL/source/hal_camera_alif.c:57`), soit 1 843 200 o en SRAM0 | le DMA n'en écrit plus que les 524 288 premiers octets. **La mémoire n'est pas libérée** tant que le tableau reste `static` dans le HAL |
| Mesure | `tprof2` = 0, `tprof3` = redimensionnement (`cpp/pipeline_dual/camera_wrap.c:24-28`) | `tprof3` = conversion ; `lire_dual.py` inchangé |

Libérer 1,3 Mo de SRAM0 demande une copie locale de `hal_camera_alif.c` dans `cpp/pipeline_dual/`. C'est une
**phase 2 séparée**, à ne lancer que si un autre agent a besoin de cette place. `CIMAGE_X_ORIG` (`:52`) n'est pas
une issue : ce chemin vise le Bayer de l'OV5675.

## 3. Modifications, sans toucher au SDK

Option CMake `DUAL_CAPTEUR_REDUIT` (OFF par défaut ; ON exige `DUAL_FAST_RESIZE=ON`), dans
`cpp/pipeline_dual/CMakeLists.txt`, à côté de `DUAL_FAST_RESIZE` (`:157-174`). Avec OFF, le build est identique à la
v3, à l'octet près. Un nouveau fichier `cpp/pipeline_dual/camera_capteur.c`, compilé seulement avec ON, et
`LINKER:--wrap=Get_Camera_Sensor` en plus de `--wrap=get_image_data`.

**Pourquoi `Get_Camera_Sensor`** : les fonctions du pilote sont `static` et ne peuvent pas être enveloppées. Le
pilote CPI (`Driver_CPI.c:961`) et le pilote CSI-2 (`Driver_MIPI_CSI2.c:173`, `:378`) obtiennent le capteur par
`Get_Camera_Sensor()`, défini dans `DRV` par la macro `CAMERA_SENSOR` (`Camera_Sensor.h:39-43`). Ils lisent
`width` et `height` pour la trame CPI (`Driver_CPI.c:705-706`, `CPI_CONFIGURE`) et pour la temporisation IPI
(`Driver_MIPI_CSI2.c:216`, `257`, `287`). Ils appellent `ops->Init` (`Driver_CPI.c:272`), qui lance
`mt9m114_Init` → `mt9m114_mipi_camera_init` : la séquence 720p, puis `change_config` (`DRV:1403`). Comme les appels
viennent d'autres fichiers objets, `--wrap` les intercepte.

1. `__wrap_Get_Camera_Sensor()` : au premier appel, copier `*__real_Get_Camera_Sensor()` dans une structure
   statique. Dans la copie, mettre `width = 512`, `height = 512` et remplacer `ops` par une copie de
   `CAMERA_SENSOR_OPERATIONS` dont seul `Init` change. Renvoyer toujours la copie.
2. `Init` enveloppé : appeler l'`Init` d'origine (séquence 720p complète du pilote, rien de dupliqué). Ensuite, sur
   `&cpi_mt9m114_camera_sensor_i2c_cnfg` (global non `static`, `DRV:1756`), écrire avec
   `camera_sensor_i2c_write(…, reg, val, 2)` (public, `Camera_Sensor_i2c.h:69`) :

   | Registre | Nom | v3 (`DRV:346-352`) | Nouvelle valeur |
   |---|---|---|---|
   | `0xC854` | `cam_crop_window_xoffset` | 0 | **280** (`0x0118`) |
   | `0xC856` | `cam_crop_window_yoffset` | 0 | 0 |
   | `0xC858` | `cam_crop_window_width` | 1280 | **720** (`0x02D0`) |
   | `0xC85A` | `cam_crop_window_height` | 720 | 720 |
   | `0xC868` | `cam_output_width` | `0x0500` | **`0x0200`** |
   | `0xC86A` | `cam_output_height` | `0x02D0` | **`0x0200`** |

   `cam_crop_cropmode` `0xC85C` reste à 3 : l'AE et l'AWB suivent la fenêtre et mesurent donc le champ vu, ce qui
   est voulu. Puis le *change-config*, recopié de `DRV:887-983` : écrire `0xDC00` ← `0x28` (1 octet), puis `0x0080`
   ← `0x8002` (`OK | SET_STATE`), puis lire `0x0080` toutes les 1 ms, 2 000 fois au plus, jusqu'à ce que le bit 1
   retombe ; exiger alors le bit 15 (`OK`). En cas d'échec, `printf` du registre lu et renvoi de
   `ARM_DRIVER_ERROR` : la caméra échoue franchement, sans repli silencieux.
3. `camera_wrap.c` : sous `#if DUAL_CAPTEUR_REDUIT`, ne plus appeler `camres_resize_rgb565`. À la place, convertir
   `raw_image` (512 × 512 RGB565 tassé, pas 512) en RGB888 vers `image_data`, avec **la même expansion de bits**
   que `unpack` (`cpp/pipeline_dual/camera_resize.cpp:58-62` : `(v<<3)|(v>>2)` sur 5 bits, `(v<<2)|(v>>4)` sur
   6 bits), en Helium, 8 pixels par itération. Exiger `ml_width == ml_height == 512`, sinon `NULL`. Mettre la
   fonction dans `camera_resize.cpp` (`camres_rgb565_to_rgb888`) et la tester dans `host_test_resize` (identité
   contre la version C, sur trame aléatoire).
4. Le `#error` de `HAL/include/image_processing.h:39-44` ne gêne pas : `CIMAGE_X`/`Y` restent 1280 × 720, ce qui
   donne seulement la taille de `raw_image` (assez grand). Ne rien redéfinir.
5. Interdit : fusionner la conversion avec le prétraitement (le rejeu injecte l'image 512 RGB888 après la capture).
   Les détecteurs 416 et 320 sont hors périmètre : avec ON, `#error` si `DUAL_DETECTOR != 512`.

## 4. Vérification et critère d'adoption

Le scaler du capteur n'est pas notre bilinéaire : il n'y a pas d'identité à l'octet. Le rejeu 48 ne juge pas la
capture, mais il reste obligatoire pour vérifier que l'aval n'a pas bougé.

1. **PC, avant la carte (agent 03, 0,5 j)** : simuler le changement de filtre. Réduire les 1 006 images des pièges
   photographiques avec un filtre anti-repliement (PIL `BOX`, puis `LANCZOS`), au lieu du bilinéaire du SDK, en
   recadrage central, puis passer le détecteur 512 sur la référence TOSA (`scripts/detector/eval_camera_traps.py`).
   **Critère : rappel ≥ celui de la v3 − 1 point**, et faux positifs sur images vides au plus à +1 point. Si le
   filtre box gagne, c'est un bonus attendu (moins de repliement).
2. **Build** : `-DDUAL_CAPTEUR_REDUIT=ON`, plus `host_test_resize` (identité de la conversion) et
   `python scripts/dev/verifier.py --rapide`. Avec OFF, le `.mram.bin` doit avoir le même hash que la v3.
3. **Carte, fonction et temps** (`carte.py flasher --hp … --note "capteur réduit"`, HE v2 inchangé) :
   `scripts/board/lire_dual.py`, 40 lectures, scène vide. **Critères : `capture_ms` ≤ 8, tour ≤ 145 ms, soit un
   gain ≥ 24 ms, `hp_stalls` = `hp_dropped` = 0, image correcte à l'écran (photo).**
4. **Rejeu 48** (`replay_chain.py --axf`, arrêt à `run_chain`) : 58/58 décisions et espèces, codes 54/58, comme la
   v3. Cela prouve que l'aval n'a pas changé. Faire de même avec la variante `selftest/`.
5. **Trames réelles, capteur contre Helium (même scène)** : carte fixe, scène statique éclairée, sans bouger entre
   deux flashs. Pour la v3, puis pour ON, relire 5 fois `rgb_image` (512 × 512 × 3, adresse lue dans le `.map`) par
   J-Link à un point d'arrêt matériel sur `run_chain`. Sur PC :
   - (i) décalage géométrique par corrélation de phase ;
   - (ii) normaliser le gain par canal (l'AE mesure désormais la fenêtre), puis calculer l'écart absolu moyen par
     pixel, MAE(v3, ON), à comparer au bruit entre trames MAE(v3, v3′) ;
   - (iii) netteté, par la variance du laplacien.

   **Critères : décalage ≤ 1 px ; MAE(v3, ON) ≤ 6 niveaux sur 255 et ≤ 2 × MAE(v3, v3′) ; netteté entre 0,8 et 1,5
   fois celle de la v3** (en dessous, image trop molle pour les animaux de 24 px). Enregistrer le tout par
   `scripts/bench/mesures.py` (MESURÉ pour la carte, PC pour la simulation).
6. **Adoption** : les points 1, 3, 4 et 5 sont tenus. Les images deviennent alors la v4 dans `artifacts/firmware/`
   et l'option passe à ON par défaut. Une série terrain (agent 05) confirme ensuite, sans bloquer.

## 5. Options de nuit : séparées

- **Binning 2×2 (`0xC834` = `0x0330`)** : option séparée (`DUAL_CAPTEUR_BINNING`), après l'adoption de celle-ci.
  Le binning change la lecture du capteur (fenêtre `0xC800-0xC806`, temporisations, cadence), il demande le banc en
  faible lumière (piste 17) et il fausserait le critère 5.
- **Neutraliser le *Fade to Black* (`0xC94A`/`0xC94C`) et baisser `0xC88E`** : option séparée
  (`DUAL_CAPTEUR_NUIT`), mais dans le même `Init` enveloppé (deux écritures de plus avant le *change-config*). Elle
  ne joue que sous environ 1 lux, donc elle n'influe pas sur les mesures de jour. Elle se teste au banc de nuit.
