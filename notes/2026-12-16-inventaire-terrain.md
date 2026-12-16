# Inventaire terrain (agent 05) — caméra, affichage, banc réel

Lecture et PC seulement : la carte n'a pas été touchée (`carte.py statut` : verrou libre, firmware flashé inconnu).
Chemins du SDK abrégés : `SDK` = `external/organisateur/alif_aidge_sdk`, `CAM` = `SDK/third_party/mlek/camera/source/alif/source`,
`CMSIS` = `SDK/third_party/cmsis-alif`. Le dossier `external/alif_ml-embedded-evaluation-kit` **n'existe pas sur ce poste**
(installation macOS) : le code caméra du kit n'a pas été relu à part ; le SDK en embarque une copie (`SDK/third_party/mlek/camera`),
c'est elle qui est citée. Les chiffres de temps viennent d'AGENTS.md (MESURÉ, mesures du 2026-12-08/09) ; rien n'est remesuré ici.

## 1. Mode du MT9M114

**Ce que le firmware utilise aujourd'hui.** Le capteur sort du **1280×720 en RGB565, MIPI CSI-2 une voie** :
`CMSIS/Device/soc/AE722F80F55D5/rte/RTE_Device.h:709` (MIPI activé), `:727` (`IMAGE_CONFIG 2`). Cadence capteur du mode 720p :
`cam_aet_max/min_frame_rate = 0x1E00` = 30 img/s (`CMSIS/components/Source/MT9M114_Camera_Sensor.c:354-355`). Le HAL fait de la
capture **image par image** (`CAM/hal_camera_alif.c:117-130` : « Only single shot mode »). Pas d'ISP matériel (`RTE_ISP` absent) :
`camera_configure()` ne programme rien (`CAM/camera.c:173-185`), donc **la taille demandée par `board::camera_init(w,h)`
(`SDK/runtime/board.cpp:43-48`) ne change que le traitement logiciel, jamais le capteur**.

**Ce que le pilote permet** (`MT9M114_Camera_Sensor.c`) :
- six modes MIPI choisis à la compilation par `RTE_MT9M114_CAMERA_SENSOR_MIPI_IMAGE_CONFIG` (`:166-194`) : 0 = 1288×728 RAW10,
  1 = 1280×720 RAW8, **2 = 1280×720 RGB565**, 3 = 640×480, 4 = 320×240, 5 = 320×320 (tous RGB565 ; type de données CSI en `:1410-1419`) ;
- tables de registres par hauteur de sortie (`:322-485` : 720 en `:324`, 480 en `:366`, 240 en `:406`, 320 en `:446`) qui montrent
  **les leviers réels du capteur** : fenêtre du réseau de pixels (`0xC800-0xC806`, ex. `:332-335`), fenêtre de recadrage de la chaîne
  de traitement (`0xC854-0xC85C`, ex. `:346-350`), taille de sortie après mise à l'échelle (`0xC868/0xC86A`, ex. `:351-352`),
  cadence (`0xC88C/0xC88E`), PLL (`0xC97E-0xC984`). Exemple : le mode 640×480 recadre 1280×960 et réduit **dans le capteur**
  (`:389-393`). Donc une sortie « fenêtre carrée 720×720 réduite à 416×416 » ou « 1280×720 réduit à 512×288 » se code en changeant
  cinq registres : **POSÉ** (aucune table n'existe pour ces tailles, et la qualité du réducteur du capteur n'est pas documentée
  dans le dépôt).
- miroir/retournement : `cam_sensor_control_read_mode` (`0xC834`, `:345`, valeur 0 en MIPI). Aujourd'hui le miroir est fait au
  dessin (`LCD_MIRROR`, `SDK/cmake/alif_runner.cmake:132-141`), le retournement vertical en logiciel.
- binning : seule la table parallèle (CPI) parle de « VGA Binning » (`:118`) ; les tables MIPI n'en utilisent pas. Non vérifié sur
  la fiche du capteur (absente du dépôt).

**Verrou à lever pour changer de mode** : le traitement logiciel ne connaît qu'un mode, il refuse les autres par `#error`
(`CAM/include/image_processing.h:38-44`, `CIMAGE_X/Y` figés à 1280×720). Changer de mode exige donc une copie locale de ces
fichiers (le SDK est un sous-module, à ne pas modifier) ou une option `--wrap` comme `cpp/classifier_runner/`.

**Chemin actuel image → entrée du détecteur 416** (`cpp/pipeline_runner/main.cpp:67,590-602`) :
1. capteur : 1280×720 RGB565 dans `raw_image`, 1 843 200 octets (`CAM/hal_camera_alif.c:57`) ;
2. dans `camera_wait` : recadrage **carré central 720×720** (280 colonnes perdues de chaque côté, soit 44 % des pixels),
   puis réduction bilinéaire vers 416×416 RGB888 (`CAM/image_processing.c:416-468`, appel `:698-706`) ;
3. tampon de sortie `rgb_image` : 416×416×3 = 519 168 octets (`CAM/hal_camera_alif.c:44`, taille fixée par
   `SDK/cmake/alif_runner.cmake:179-187`) ;
4. `image::rgb888_to_codes` → entrée int8 du détecteur (`main.cpp:295`) : c'est le **« prétraitement 3 ms »**.
**Correction de lecture d'AGENTS.md** : le « prétraitement 3 ms » est la conversion en codes int8, **pas** le redimensionnement.
Le recadrage + la réduction sont dans `capture_ms` (« attente de l'image et conversion du HAL », `main.cpp:135`), donc dans les
21–28 ms de « caméra ». Comme `camera_start()` relance la capture avant la chaîne (`main.cpp:596-602`), le capteur a fini bien avant
la fin du tour : ces 21–28 ms sont presque tous de la **conversion sur le M55**, en série avec le reste (tour de 79 ms à 320 ;
~120 ms à 416, 7,8–8,3 img/s). Non séparé par une mesure : **POSÉ** (à mesurer, cf. §3, avec un compteur de cycles autour de
`hal_camera_get_captured_frame` par `--wrap`).

**Ce que gagnerait la piste 15 (sortie capteur = entrée détecteur).** Plafond : supprimer la réduction logicielle, soit
~20 ms sur ~120 ms au mieux (≈ +16 % de cadence, **POSÉ**), le tampon `raw_image` (1,8 Mo de SRAM) devenant inutile
(416×416×2 = 346 Ko), et moins de trafic MIPI. Le cadre ne change pas (carré central) ; la qualité de réduction peut changer
(réducteur du capteur contre bilinéaire logiciel) : à comparer par le rappel du banc.
**Piste 12 (16:9, agent 03)** : sans recadrage, le champ complet 1280 px sert. Mais à entrée 512×288 la densité tombe de
416/720 = 0,58 à 512/1280 = 0,40 px d'entrée par pixel capteur : un animal vu sur 24 px d'entrée demande 60 px capteur au lieu de
42 (REQ-033). Pour garder 0,58 il faut ~740×416, soit 1,78× le calcul NPU du 416² (43→59 ms à 416²). La sortie capteur 16:9
évite alors la conversion carrée ; `main.cpp:77` (`static_assert` carré) et `crop_rgb888` (carré) sont à généraliser (agent 03).

## 2. Affichage

- LCD 480×800, un seul tampon RGB565 de 768 000 octets (`CMSIS/.../RTE_Device.h:1127,1147` ; `SDK/runtime/board.cpp:27-28`).
- **Coût mesuré** : `draw_ms` 6 ms (classifieur seul), 9 ms (chaîne), soit 8 à 11 % du tour (AGENTS.md). C'est de la copie
  pixel par pixel en C sur le M55 : conversion RGB888→RGB565 à chaque pixel de l'image 416² (`SDK/runtime/display_draw.cpp:73-89`),
  sans DMA.
- **Ce que montre le LCD** (`main.cpp:407-486`) : trois lignes de mesures en texte ×2 ; l'image vue par le détecteur à gauche-droite
  centrée (`:435`) ; par détection, un cadre de 3 px (`:472`) et au-dessus le nom d'espèce et le score en texte ×1, police 8×12
  (`:475-476`, `SDK/runtime/display_draw.hpp:51`) ; sous l'image, la liste des détections (texte ×2), l'espèce votée ou « animal ? »
  (`:451-460`), la dernière imagette. REQ-021 et REQ-022 sont donc couverts.
- **Manques pour une vidéo lisible** : (a) un seul tampon, dessiné pendant le balayage de l'écran : scintillement et déchirure
  assumés (`main.cpp:410-411`), mal rendus à la caméra de téléphone ; (b) libellé en 8×12 px sur fond coloré, trop fin pour une
  capture vidéo ; (c) l'image affichée est 416² : le champ réel (1280×720) est invisible, le spectateur ne voit pas ce que le
  capteur a perdu ; (d) aucun repère de temps ni de numéro d'image sur l'écran, impossible de relier une vidéo à une ligne de
  journal ; (e) les statistiques sont en haut, hors du cadre d'une prise de vue centrée. Piste 7 : double tampon, libellés ×2,
  numéro d'image ; mesurer le coût de chacun avant de l'adopter.

## 3. Protocole de banc caméra réel (piste 17)

**But** : mesurer, sur le firmware identifié par `carte.py statut`, ce que la chaîne rend quand les images passent par
l'optique, le capteur, l'exposition automatique et le recadrage réels, ce que le rejeu par J-Link (`scripts/board/replay_chain.py`,
qui écrit l'image dans `rgb_image`) ne voit pas. Limite assumée : un écran est un objet plat, rétroéclairé, avec un réseau de
pixels (moiré possible) ; le banc borne la chaîne caméra, il ne remplace pas la prise de vue en nature.

**Images** : test de `data/datasets/inat/faune` uniquement (jamais vues par le classifieur ; 10 espèces, 97 à 272 images chacune).
Toutes sont CC0, CC BY ou CC BY-SA (`sources.csv`, colonne `licence`, 13 715 lignes dont 872 CC BY-SA ; l'auteur est dans
`attribution`). Mentionner l'auteur si l'image figure dans la vidéo ou le rapport. Boîtes de référence : colonnes `x1..y2` de
`sources.csv`. Images vides : écran gris uni (fond) et 20 images sans animal des pièges photographiques (`data/datasets/camera_traps`,
licence **non vérifiée** : usage interne tant qu'elle ne l'est pas).

**Géométrie** : un animal est présenté avec le plus long côté de sa boîte à **24, 32, 48, 96, 192 px dans l'entrée 416×416**
(24 = REQ-033). Le facteur écran→entrée `k` se **calibre**, il ne se suppose pas (l'angle de champ du module « -105 » n'est pas
confirmé) : un damier de case connue est montré, la J-Link relit l'image que voit le modèle, `k` et le centre en sortent. Une
seule distance (celle qui donne 192 px sans sortir du cadre ; départ conseillé 0,5 m, **POSÉ**), seule la taille affichée varie.
Le cadre carré 416 est tracé en blanc sur l'écran pour cadrer la carte.

**Lecture par J-Link, sans toucher au firmware** : `connect`, puis `mem32`/`savebin` sur `g_stats` (7 mots, `main.cpp:133-141`),
`g_chain` (`:111-128`) et `g_vote` (`:157-165`), adresses prises dans l'`.axf` comme le fait `replay_chain.py` (`symboles`,
`disposition`). Lecture à cœur en marche, comme `docs/GUIDE_CARTE.md:429` ; **à vérifier au premier essai** pour `savebin` de
`g_chain`. Le cœur n'est arrêté qu'une fois, pour la calibration (`savebin` de `rgb_image`, `GUIDE_CARTE.md:478`). Chaque présentation :
1,5 s de stabilisation (exposition automatique, oubli du vote 192/256), puis une lecture toutes les 200 ms pendant 4 s, doublons
écartés par `g_stats.frame`. Verdict d'une présentation : détecté si une boîte a un IoU ≥ 0,3 avec la boîte attendue mappée par `k`,
espèce = vote majoritaire sur les images lues.

**Script : `scripts/board/banc_camera.py`** (écrit ; verrou de carte pris par `jouer` et `calibrer`, le rejeu J-Link de `replay_chain.py` est importé). Testé sans carte : `plan`, `rapport`, la page (`jouer --sans-carte`, capture `_captures/banc-camera-page.png`) et la calibration mathématique. **Non testé sur carte** : `calibrer`, `jouer` (lecture à cœur en marche, `savebin` de `g_chain`). Écarts avec le protocole : `--case-mm` et `--ecran` retirés ; l'orientation vient de la matrice de calibration (rotation, miroir, retournement déduits), avec un disque rouge sur la case (0, 0) du damier pour lever la symétrie du damier ; `rapport` ne lit que `resultats.jsonl`, sans comparaison à `replay_chain.py` (pas encore faite).
- `plan` : entrées `--dataset data/datasets/inat/faune --tailles 24 32 48 96 192 --par-espece 6 --vides 20 --ecran 1920x1080 --seed`;
  sorties `artifacts/banc_camera/<date>/plan.jsonl` (id, espèce, fichier, boîte attendue sur l'écran, taille cible, licence) et
  `images/NNN.png` (photo mise à l'échelle sur fond gris, cadre blanc). 10 espèces × 5 tailles × 6 = 300 présentations, ~30 min.
- `calibrer` : entrées `--build build/<dossier>` (pour l'`.axf`), `--case-mm` ; sortie `calibration.json` (`k`, centre, miroir
  oui/non, retournement oui/non) et `damier_vu.png`. Refuse si 192 px ne tient pas.
- `jouer` : démarre un petit serveur local (page plein écran qui suit `courant.txt`), pour chaque présentation change l'image,
  attend, lit la J-Link ; sortie `resultats.jsonl` (id, images lues, boîtes, espèces, marges de vote, `capture_ms`, `loop_ms`).
- `rapport` : `rapport.md` (rappel par taille et par espèce, espèce correcte parmi les détectés, fausses alarmes sur écran vide,
  écarts à la carte rejouée par `replay_chain.py` sur les mêmes images) et une ligne par résultat dans le journal :
  `scripts/bench/mesures.py ajouter --sujet banc-camera --etiquette MESURÉ …`.

**Gestes humains, en une seule demande** (je prépare tout avant : plan, images, firmware flashé via `carte.py flasher`, serveur) :
1. poser un écran d'au moins 24″ (veille désactivée, luminosité réglée à 50 % et notée, pièce tamisée, sans reflet) face à la
   carte, axe de la caméra perpendiculaire, à 0,5 m environ, la carte fixée (trépied ou serre-joint) ;
2. ouvrir l'adresse affichée par `banc_camera.py jouer` dans un navigateur sur cet écran, en plein écran (F11) ;
3. aligner à vue le cadre blanc avec le carré affiché par le LCD de la carte, puis dire « prêt » (les cavaliers J15 restent sur
   SEUART, le câble sur PRG USB : rien d'autre à toucher).
Distance et orientation définitives viennent de la calibration : au plus un second déplacement, demandé alors en une fois.
