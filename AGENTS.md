# AGENTS.md — carte Alif E7 et Ethos-U55 : outillage et faits vérifiés

Complément de [CLAUDE.md](CLAUDE.md), qui porte le contexte du défi, les exigences et les décisions
d'architecture. L'organisation du dépôt est décrite dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Ce fichier ne contient que ce qui a été **installé, mesuré ou lu dans le code** avec la carte du groupe. Il ne
prend aucune décision : en cas de divergence, CLAUDE.md fait foi, et les écarts se discutent dans
[notes/](notes/README.md).

## Langue

- Tout ce qui est écrit dans le dépôt est en **français** : documentation, commentaires de code, messages de commit,
  descriptions de PR, rapports, notes de conception et plans. Les membres du groupe sont francophones.
- Restent tels quels : identifiants de code, commandes, chemins, noms de fichiers, sorties de terminal et noms
  propres (J-Link, SETOOLS, Ethos-U55, etc.).
- Dans la conversation, répondre dans la langue de la personne qui écrit.

## Échéances du challenge

Sujet n° 3 du Challenge Aidge 2026. Livrables (rapport et vidéo de démonstration, publiés sous CC BY 4.0) à rendre
avant le **2026-12-31**, soutenance le **2027-01-14**
([plaquette](https://deepgreen.ai/storage/PDF/Plaquette_ChallengeAidge.pdf),
[règlement](https://deepgreen.ai/storage/PDF/Reglement-ChallengeAidge.pdf)).

## Matériel

| Élément | Valeur | Source |
|---|---|---|
| Carte | Alif Ensemble E7 AI/ML AppKit (AK-E7-AIML), HW rev D3 | étiquette de la carte |
| Puce | AE722F80F55D5LS, revision B4, 13.5 MB SRAM, 5.5 MB MRAM | SETOOLS (`utils/global-cfg.db`) |
| Cœurs | M55-HP + Ethos-U55 (256 MAC), M55-HE + Ethos-U55 (128 MAC), 2× Cortex-A32 | documentation Alif |
| Caméra | module MT9M114 (AP-Vision-MT9M114-105), MIPI CSI-2 ; 1280×720 RGB565 dans le kit d'Alif | code du kit |
| Écran | LCD 480×800, RGB565 | code du kit |
| Sonde | J-Link OB embarquée (SEGGER) | – |
| Port série | un seul port (VCOM de la J-Link), relié à SEUART ou à UART2 selon les cavaliers J15 | guide AUGD0020 |

- **La carte doit être reliée à l'ordinateur par le port J2 « PRG USB ».** J1 « SOC USB » ne fait qu'alimenter
  la carte : avec le firmware d'usine, l'ordinateur ne détecte aucun périphérique.
- Si la carte n'est pas détectée, vérifier trois points : câble branché sur PRG USB, câble de données (pas
  seulement de charge), interrupteur J-Link EN-DIS sur EN.
- Sous macOS, cette carte fait apparaître **un seul** port `/dev/cu.usbmodem*`. Avec les cavaliers J15 par défaut,
  c'est l'UART du Secure Enclave : SETOOLS y dialogue à 55 000 bauds pour la revision B4
  (`utils/featuresDB.db`), et `connect.py --scan` y mesure une fenêtre de 55 000 à 60 000 bauds. Pour
  lire la console de l'application (UART2, 115 200 bauds dans le kit d'Alif), déplacer les cavaliers J15 de SEUART
  à UART2, puis les remettre sur SEUART avant de flasher.
- Noms de cible J-Link : `AE722F80F55D5_HP`, `AE722F80F55D5_HE`, `AE722F80F55D5_A32_0`, `AE722F80F55D5_A32_1`.
- La J-Link ne voit les cœurs M55 que si le firmware garde le sous-système de débogage sous tension. Le profil
  d'exécution du SDK le coupe (`dbgtop` OFF dans `maintenance -opt getpower`) : ajouter `PD_DBSS_MASK` à
  `power_domains`, comme `cpp/sram_probe/`. Vérifié le 2026-11-20 sur le cœur HP : connexion et lecture mémoire.
- Guide de référence : Alif AUGD0020, *AI/ML AppKit w/J-Link On-Board User Guide*.
- Le SDK du porteur suppose par défaut une caméra ARX3A0 sur l'AppKit (« The AppKit E7 ships with the ARX3A0 ») :
  pour notre MT9M114, compiler avec `-DALIF_CAMERA_MODULE=MT9M114`, comme CLAUDE.md §3. Vérifié le 2026-11-18 :
  avec cette option, l'image de la caméra s'affiche sur l'écran.

Les 8 Mo de SRAM et 4,5 Mo de MRAM de CLAUDE.md correspondent à ce que voit **un** cœur avec les scripts d'édition
de liens du kit d'Alif, que le SDK reprend à l'identique (`RTSS-HP.ld` : ITCM 256 Kio, DTCM 1 Mio, SRAM0 4 Mio,
SRAM1 2,5 Mio, MRAM 4,46 Mio). Les scripts HP et HE partent de la même adresse MRAM et utilisent les mêmes SRAM0
et SRAM1, et le SDK flashe une seule image à la fois : faire tourner deux binaires en même temps demande de
découper la mémoire.

SRAM6 à SRAM9 (5,25 Mio de plus) sont hors tension et hors de la MPU avec le SDK. `cpp/extended_sram/` les rend
utilisables sans modifier le SDK. Vérifié le 2026-11-20 par `cpp/sram_probe/` : cinq blocs, motif relu sans erreur.
Ils sont cadencés à 160 MHz ; vus du CPU, 7 à 9 fois plus lents que SRAM1 en écriture. Mesures et mode d'emploi :
[cpp/sram_probe/README.md](cpp/sram_probe/README.md).

## Environnement de la carte

Avant d'utiliser les outils de la carte, charger les variables d'environnement :

```sh
source scripts/board/env.sh
```

`scripts/board/env.sh` suppose une installation sous macOS dans `~/opt` ; chaque machine peut redéfinir les
chemins dans `scripts/board/env.local.sh` (non versionné). Il définit aussi `SETOOLS`, attendu par
`scripts/board/connect.py --setools`.

| Outil | Version | Emplacement par défaut |
|---|---|---|
| SEGGER J-Link | V9.84 | `~/opt/SEGGER/JLink_V984` |
| Alif SETOOLS | 1.112.00 (macOS) | `~/opt/alif/app-release-exec-macos` |
| Arm GNU Toolchain | 13.3.rel1 | `~/opt/arm/arm-gnu-toolchain-13.3.rel1-darwin-arm64-arm-none-eabi` |
| Kit d'évaluation ML Alif | main @ `45192b3` | `external/alif_ml-embedded-evaluation-kit` |
| Python (venv du kit) | 3.10.11 | `external/alif_ml-embedded-evaluation-kit/resources_downloaded/env` |
| Vela / CMake (venv du kit) | 5.0.0 / 3.30.5 | idem |
| Profilage U55 (`tools/u55/`) | Python 3.10.11 : Ultralytics 8.4.175, PyTorch 2.14.1, TensorFlow 2.19.0, onnx2tf 1.28.8 | `.venv-yolo` |

- SETOOLS doit être lancé depuis son dossier racine, car les outils utilisent des chemins relatifs. Il doit être
  configuré pour E7 (AE722F80F55D5LS) rev B4, avec le port série dans `isp_config_data.cfg`.
- Lecture seule de l'état de la puce :
  `cd "$ALIF_SETOOLS_ROOT" && ./maintenance -c "$ALIF_SEUART_PORT" -opt getrevision getbanner gettoc getcpustatus`
- Le kit d'évaluation ML d'Alif n'a été testé qu'avec GCC 12.3 et 13.3.rel1 : ne pas passer à une version plus
  récente.
- CMake 4 ne prend plus en charge `cmake_minimum_required` inférieur à 3.5 ; `scripts/board/env.sh` définit
  `CMAKE_POLICY_VERSION_MINIMUM=3.5` pour les anciens sous-modules.
- Dans `.venv-yolo`, numpy est figé à 1.26.4 : TensorFlow 2.19 exige numpy < 2.2 et Ultralytics exclut numpy
  2.0–2.3.4 sous macOS. Désactiver l'envoi de statistiques d'Ultralytics (`yolo settings sync=False`). Y installer
  aussi le paquet du dépôt (`pip install -e .`), que les outils de `tools/u55/` importent.

## Kit d'évaluation ML d'Alif

Il s'agit du kit public d'Alif (`alif_ml-embedded-evaluation-kit`, TFLM + Ethos-U), utilisé ici pour vérifier la
carte et mesurer un modèle. **Ce n'est pas le SDK du porteur** (section suivante), qui en reprend les briques. Les
modèles du kit prennent `q = pixel − 128` en entrée, ceux du SDK non : ne pas mélanger les deux.

- Clone superficiel dans `external/` ; les sous-modules sont récupérés au minimum, **sans
  `dependencies/executorch`** (seul TFLM sert).
- Les ressources ne sont préparées que pour `img_class` et `object_detection` (détection de visages d'usine),
  avec la liste réduite `scripts/board/mlek_requirements_tflm.txt`, sans torch ni executorch :
  `cd "$MLEK_ROOT" && python3.10 set_up_default_resources.py --ml-frameworks tflm --use-case img_class --use-case object_detection --requirements-file ../../scripts/board/mlek_requirements_tflm.txt`
- Compiler et générer le paquet ATOC (sur l'ordinateur uniquement, rien n'est écrit sur la carte) :
  `scripts/board/build_img_class.sh` (ou `make board-firmware`).
  Pour un autre modèle, définir `MODEL_PATH` (modèle compilé par Vela pour ethos-u55-256), `LABELS_FILE` et
  `IMAGE_SIZE` ; `SHOW_INF_TIME=1` affiche le temps d'inférence sur l'écran.
- Résultats : `build/mlek_img_class_hp/bin/mlek_alif_img_class.axf`, dans SETOOLS
  `build/images/mlek_alif_img_class.bin` et `build/AppTocPackage.bin`.
- L'application tourne sur le M55-HP et écrit ses journaux sur UART2 (115 200 bauds).
- Limites de ses exemples pour notre chaîne : voir
  [notes/2026-11-17-contraintes-carte-et-kit.md](notes/2026-11-17-contraintes-carte-et-kit.md).

## SDK du porteur (`alif_aidge_sdk`)

Lu dans le code (`eb35a81`). Son exemple MobileNetV2 a été exporté, compilé sous macOS et flashé sur la carte le
2026-11-18 : marche à suivre dans [docs/GUIDE_CARTE.md](docs/GUIDE_CARTE.md). Détails du code dans
[notes/2026-11-17-contraintes-carte-et-kit.md](notes/2026-11-17-contraintes-carte-et-kit.md#ce-que-fait-le-sdk-du-porteur).

- **Installation** : celle de CLAUDE.md §3, à une différence près pour le détecteur.
  - Le SDK utilise l'option `ethos_be` d'`aidge_export_arm_ethos` quand elle existe : elle convertit les îlots
    flottants (Softmax, Sigmoid) en opérateurs entiers.
  - Cette option n'existe que sur la branche `feat/ethos-be-lowering` du fork du porteur
    (`https://gitlab.eclipse.org/olivierpds/aidge_export_ethos.git`). Le dépôt officiel ne l'a pas, et sans elle
    Vela refuse YOLOv10n.
- **Convention d'entrée** :
  - l'ONNX prend une image dans [0, 1], en NCHW ;
  - le graphe exporté prend des codes int8 en NHWC, `code = round(pixel / 255 × 127)`, zéro 0 ;
  - `model_io.json` donne une échelle par sortie.
- **Firmware** :
  - le modèle doit passer à 100 % sur le NPU : TFLM n'enregistre que l'opérateur Ethos-U ;
  - l'arène fait 2 Mio par défaut, dans SRAM1 (`ACTIVATION_BUF_SZ`) ;
  - la console est sur UART2 à 115 200 bauds, à lire en passant J15 sur UART2.
  - les temps mesurés par l'exemple (`g_stats`) se lisent aussi par la J-Link, si le firmware garde `PD_DBSS` :
    `cpp/classifier_runner/` le fait sans modifier le SDK (option `--wrap` de l'éditeur de liens).
- **Mesuré sur la carte** le 2026-12-08, cœur HP, MobileNetV2-0.5 à 5 espèces en 128 × 128 : 24,9 images par
  seconde (attente de la caméra 28 ms, affichage 6 ms), NPU 2 ms pour 1,99 ms estimé par Vela, arène occupée
  264 592 octets pour 258,0 Kio estimés. Procédure dans [docs/GUIDE_CARTE.md](docs/GUIDE_CARTE.md) §6.
- **Mesuré sur la carte** le 2026-12-08, cœur HP, MDv6-YOLOv10-c officiel en 320 × 320 (`cpp/detector_runner/`) :
  12,5 images par seconde (tour complet 80 ms : caméra 24, prétraitement 3, NPU 43, affichage 6), décodage sur le
  M55 en 0,22 ms sur une image sans détection, arène occupée 824 272 octets pour 804,2 Kio estimés. Aucune
  détection n'a encore été observée par la caméra : la scène était vide.
- **Mesuré sur la carte** le 2026-12-08, cœur HP, chaîne complète (`cpp/pipeline_runner/` : même détecteur,
  recadrage, classifieur à 5 espèces en 128 × 128) : 12,5 images par seconde sur une scène sans animal (tour
  complet 79 ms : caméra 21, détecteur 43,3, affichage 9). Sur une image d'essai embarquée, avec quatre animaux :
  décodage 0,41 ms, recadrage 4,5 ms et classifieur 2,9 ms par imagette. Arènes occupées : 824 272 et
  264 592 octets, dans la même arène de 2 Mio.
- **Carte contre hôte**, sur cette image d'essai (`scripts/board/selftest_chain.py`, lecture seule par la J-Link) :
  le décodeur et le recadrage compilés pour le M55 redonnent les résultats de leurs références Python ; le
  classifieur rend les codes du modèle de référence TOSA. Les sorties de boîtes du détecteur s'en écartaient de
  2 à 4 codes en moyenne : **Vela 5.1.0 n'exécute pas sur le NPU un `RESCALE` int8 → int8 placé derrière un
  max-pool sans autre consommateur** (SPPF du détecteur, localisé le 2026-12-09 par des sondes,
  `scripts/board/probe_npu.py`). Exporter le détecteur avec `sdk_eval_detector.py --rescale-maxpool`, qui
  déplace ce changement d'échelle avant les max-pools sans changer un code : les six sorties sont alors
  identiques à celles du modèle de référence. Avec `--silu-table` (chaque SiLU en une seule `TABLE`), le
  détecteur passe de 43,3 à 31,2 ms et son arène de 824 272 à 722 592 octets. Détails dans
  [notes/2026-12-09-ecart-npu-tosa-sppf.md](notes/2026-12-09-ecart-npu-tosa-sppf.md).
- **La chaîne notée sur le NPU** (`scripts/board/replay_chain.py`, 2026-12-08) : la J-Link arrête le cœur à
  l'entrée de `run_chain`, écrit une image de test à la place de celle de la caméra et relit `g_chain`. Sur 288
  images de test, le NPU retrouvait 82,6 % des animaux quand le modèle de référence TOSA du même export en
  retrouve 86,8 % (77,1 % et 82,3 % avant `--cls-range`). **Depuis `--rescale-maxpool` (2026-12-09), la carte
  rend exactement les résultats du modèle de référence** : 86,8 % d'animaux retrouvés, 73,6 % pour la chaîne,
  mêmes détections et mêmes espèces sur les 288 images. Les chiffres « carte » qui suivent datent d'avant cette
  correction. Sur 1 006 images de pièges photographiques annotées à la main (Missouri Camera Traps, `make
  dataset-camera-traps`, `scripts/detector/eval_camera_traps.py`), en 320 × 320 : 72,4 % des 685 animaux
  retrouvés sur la carte, 75,6 % par la référence TOSA, 76,5 % en flottant ; un animal de 24 à 48 px de côté
  n'est retrouvé qu'une fois sur deux. Sur 329 images notées vides, la carte signale un animal sur 10,9 %, la
  référence TOSA sur 19,1 % (majorants : l'annotation oublie des animaux). Détails dans
  [notes/2026-12-08-detecteur-int8-sur-le-npu.md](notes/2026-12-08-detecteur-int8-sur-le-npu.md). Refait sur la
  carte le 2026-12-09 en 384 × 384 : exactement les chiffres de la référence TOSA (510 animaux retrouvés, 59
  images vides signalées).
- **Configuration retenue le 2026-12-09** : détecteur en 416 × 416, classifieur à **10 espèces**
  (`alpes10_mobilenetv2_050_128_ema_mix_kd_g0`, exporté avec `--clipping KL` : 83,8 % en int8 sur le test),
  imagette classée aussi en miroir (`-DPIPELINE_FLIP=ON`), espèce votée sur plusieurs images
  (`-DPIPELINE_VOTE=ON -DVOTE_MIN_MARGIN=8`). Sur la carte : détecteur 59,0 ms, arène 1 217 184 octets, 7,8 à 8,3
  images par seconde ; par animal, recadrage 4,7 ms et classifieur 7,1 ms (deux inférences). Sur 586 images de
  test rejouées, mêmes résultats que la référence, image par image ; chaîne complète 79,9 % (79,2 % en 320 × 320).
  Sur les pièges photographiques, en int8 : 79,6 % des animaux retrouvés en 416 contre 75,6 % en 320. Détails dans
  [notes/2026-12-09-resolution-dix-especes-miroir-vote.md](notes/2026-12-09-resolution-dix-especes-miroir-vote.md).
- **J-Link Commander** : `loadbin <fichier>, <adresse>` réinitialise le cœur avant d'écrire ; ajouter `noreset`
  pour écrire en SRAM sans redémarrer le firmware. Le code de la boucle est en ITCM (0x0100xxxx) : y poser un
  point d'arrêt matériel par `SetBP <adresse> H`.
- **Flash** : `tools/flash_mram.sh --cpu HP|HE` appelle `app-write-mram -p -b 55000` (opération à faire valider,
  voir la dernière section). L'image HP et l'image HE vont à la même adresse : la seconde remplace la première.
  Sous macOS, le script marche si l'on donne `SE_PORT` et que ce port figure déjà dans `isp_config_data.cfg` de
  SETOOLS (environ 75 s) ; détails dans le guide.

## Mesures Vela sur l'Ethos-U55

Estimations de Vela, pas des mesures sur carte ; les mesures publiées par Alif sur carte valent environ 2 fois ces
estimations. Nos deux mesures sur carte (cœur HP, 2026-12-08) ne montrent pas cet écart : 2 ms mesurés pour
1,99 ms estimés sur un MobileNetV2-0.5 en 128 × 128, et 43 ms pour 52,2 ms estimés sur le MDv6-YOLOv10-c officiel
en 320 × 320. Le tableau ci-dessous passe par la
conversion TFLite (onnx2tf) ; les chiffres par Aidge sont dans la section suivante. Les mesures portent sur
**YOLOv10n**, de la même famille que `MDV6-yolov10-c` ; le modèle officiel est mesuré par Aidge dans la section
suivante, pas encore couche par couche. Poids en MRAM. HP = M55-HP + U55-256 à 400 MHz, HE = M55-HE + U55-128 à 160 MHz. Les
variantes modifiées ne sont pas réentraînées : seules la vitesse et la mémoire comptent.

| Modèle | Entrée | HP | HE | Pic SRAM | MRAM |
|---|---|---|---|---|---|
| YOLOv10n d'origine | 256 / 320 | 30.3 / 48.2 ms | – | 1.48 / 5.26 MiB | 2.03 MiB |
| YOLOv10n ReLU sans PSA | 256 / 320 / 416 | 10.8 / 16.1 / 27.5 ms | 41.1 / 63.6 / – ms | 0.44 / 0.69 / 1.16 MiB | 1.78 MiB |
| YOLOv10n ReLU sans PSA | 480 / 512 / 640 | 36.4 / 40.6 / 63.3 ms | – | 1.54 / 1.76 / 2.54 MiB | 1.78 MiB |
| MobileNetV2-0.35 | 128 | 1.6 ms | 4.8 ms | 0.25 MiB | 0.50 MiB |
| MobileNetV2-0.5 | 128 | 2.1 ms | – | 0.25 MiB | 0.77 MiB |
| MobileNetV2-0.5 | 160 | 2.8 ms | 9.2 ms | 0.39 MiB | 0.77 MiB |

Ce que montrent les rapports par couche :

- Le graphe mesuré s'arrête aux 6 sorties int8 brutes de la branche one-to-one ; seuillage, DFL et décodage des
  boîtes se font sur le M55 (ni l'U55 ni TFLM n'ont TOPK_V2). Référence Python de ce décodage sur les sorties
  TFLite : `tools/u55/yolov10_decode.py`. Le décodeur C++ est `cpp/yolov10_decode/`, comparé à
  `mountain.yolov10_decode` par `make check-decoder`.
- SiLU (table + multiplication) prend environ 45 % du temps NPU, alors que ReLU se fusionne dans la convolution.
- Le PSA : l'U55 émule MatMul par des multiplications élément par élément ; à 320 il prend environ 30 % du temps,
  à 416 le pic SRAM atteint 9,5 Mio.
- Sans SiLU ni PSA, Concat prend environ 25 % du temps NPU (38 MemoryCopy dans les C2f).
- Le même modèle est environ 3 à 4 fois plus lent sur le HE que sur le HP.
- L'image caméra est en 16:9 : une entrée non carrée (par exemple 512×288) éviterait de calculer sur les bandes
  de remplissage (pas encore mesuré).

Remplacer SiLU ou retirer le PSA demande un réentraînement, alors que CLAUDE.md demande de ne pas réentraîner
MegaDetector : ces chiffres sont des données pour la discussion, pas une décision.

Pour régénérer (résultats et CSV par couche dans `artifacts/u55_profile/`) :

```sh
.venv-yolo/bin/python tools/u55/profile_yolov10_u55.py --imgsz 256 320   # résultats fusionnés par nom de modèle
.venv-yolo/bin/python tools/u55/profile_classifier_u55.py
.venv-yolo/bin/python tools/u55/compare_hp_he.py <*.tflite>...           # comparaison HP–HE
```

## Aidge → Ethos-U55

Estimations de Vela, cœur HP, chaîne du SDK avec le fork `aidge-tosa-fork` et la branche `feat/ethos-be-lowering`
d'`aidge_export_ethos`. Résultats, contrôles et pièges dans
[notes/2026-11-17-aidge-vers-npu.md](notes/2026-11-17-aidge-vers-npu.md).

| Modèle | Entrée | NPU / CPU | Temps | Pic SRAM | MRAM | Par TFLite |
|---|---|---|---|---|---|---|
| MobileNetV2-1.0 | 224 | 68 / 0 | 13.1 ms | 1.44 MiB | 2.98 MiB | 10.7 ms, 1.44 MiB |
| YOLOv10n d'origine (SiLU + PSA) | 320 | 344 / 0 | 54.3 ms | 0.79 MiB | 1.62 MiB | 48.2 ms, 5.26 MiB |
| MobileNetV2-1.0, 398 classes animales (sur la carte jusqu'au 2026-12-08) | 224 | 66 / 0 | 12.1 ms | 1.44 MiB | 2.39 MiB | – |
| **MDv6-YOLOv10-c officiel** (SiLU + PSA), sorties brutes | 320 | tout / 0 | 52.2 ms | 0.79 MiB | 1.61 MiB | – |
| MobileNetV2-0.5 en ReLU, 5 espèces (sur la carte) | 128 | tout / 0 | 2.0 ms ; HE : 6.1 ms | 0.25 MiB | 0.64 MiB | – |
| MobileNetV2-0.5 en ReLU, 5 espèces | 96 | tout / 0 | HE : 3.8 ms | 0.14 MiB | 0.65 MiB | – |

« tout / 0 » : le `.tflite` compilé ne contient que l'opérateur Ethos-U ; le nombre d'opérateurs n'a pas été relevé.
Précisions et rappels, mesurés sur PC le 2026-12-08
([notes/2026-12-08-classifieur-mobilenetv2-npu.md](notes/2026-12-08-classifieur-mobilenetv2-npu.md)) :

- **Classifieur à 5 espèces**, 1 054 imagettes de test d'iNaturalist : top-1 de 86,9 % en flottant et 85,6 % en
  int8 en 96 × 96 ; 89,1 % et 86,6 % en 128 × 128. Avec 10 espèces de montagne, en 128 : 84,7 % et 79,7 %.
- **Détecteur officiel en 320**, 296 images, référence = le même modèle en flottant à 640 : rappel de 93,2 % en
  flottant, 82,8 % en int8, 86,5 % avec un plancher de 8 sur les logits de classe
  (`export_onnx_npu.py --cls-floor 8`), **91,6 %** avec en plus `sdk_eval_detector.py --cls-range 16`. C'est
  l'export à flasher : la perte due à l'int8 passe sous les 5 points visés (REQ-018), sur cette mesure qui n'est
  pas un mAP.
- La quantification d'Aidge règle la plage int8 d'une sortie sur la convolution, avant le ReLU : les logits de
  classe des ancres de fond (jusqu'à −312) l'étirent, et le pas atteint 1,5 à 2,6 logits. `--cls-range` multiplie
  le facteur d'échelle du Quantizer de sortie après la quantification (`sdk_commun.resserrer_sorties`) : le pas
  tombe à 0,13 logit, sans toucher aux poids.
- La quantification d'Aidge **refuse `Clip`** (ReLU6) : entraîner le MobileNetV2 avec des ReLU.
- Le SDK ajuste l'échelle de chaque sortie sur **une seule image** : une sortie vide sur cette image reçoit
  l'échelle 0. `sdk_eval_detector.py` refait l'ajustement sur plusieurs images.
- Limiter les exports à `OMP_NUM_THREADS=4` : deux exports lancés ensemble sans cette limite se bloquent pendant
  la quantification. La PTQ s'arrête parfois sur une erreur de segmentation : relancer.

- `scripts/npu/sdk_export_report.py` : export par `alif_aidge_sdk.export.export_model`, puis résumé
  (`result.json` : estimation de Vela, corrélation flottant / int8 par sortie, contrôle TOSA).
- `scripts/npu/onnx_slices_to_split.py` : à passer sur le détecteur avant l'export. Dans notre ONNX de YOLOv10n,
  les C2f séparent leurs canaux par des Slice, que le fork convertit mal en NHWC ; le Split équivalent passe.
- `scripts/npu/sdk_mobilenetv2_animaux.py` : le MobileNetV2 de l'exemple du SDK réduit aux 398 classes animales
  d'ImageNet, sans réentraînement. C'est la première démonstration qui a tourné sur la carte
  ([docs/GUIDE_CARTE.md](docs/GUIDE_CARTE.md)).
- `scripts/npu/sdk_export_classifier.py` et `scripts/npu/sdk_eval_detector.py` : export de nos modèles, avec le
  top-1 int8 du classifieur sur le jeu de test et le rappel int8 du détecteur.
- Sur YOLOv10n, la quantification abîme surtout les sorties de classes (corrélation 0,56 à 0,86 avec le
  flottant, contre 0,99 pour les boîtes), sur 10 images de calibration seulement.
- Le fork gère, en plus de l'`aidge_tosa` officiel, Concat, Slice, Split, Resize, MaxPool avec padding, Sigmoid,
  Softmax et MatMul. Il retire aussi les Transpose que l'officiel place autour de chaque convolution.
- L'`aidge_tosa` **officiel** (celui de l'image `docker/aidge/`) ne convient pas à la carte. MobileNetV2 y donne
  77 ms et 9,2 Mio de SRAM en NCHW, et Vela le refuse en NHWC ; le détecteur ne passe pas.
- `scripts/npu/export_classifier.py` est notre premier script d'export. Il suit la convention du kit d'Alif
  (`q = pixel − 128`) et ne sert qu'avec `scripts/board/build_img_class.sh`. Avec le fork, il donne en NCHW le
  même résultat que le SDK (71 opérateurs, 13,2 ms) ; en NHWC, il plante.
- Autre chemin d'Aidge, non essayé : l'export hybride Cortex-M avec `--npu` (cible `ake7`), où les sous-graphes
  que Vela sait compiler vont sur le NPU et le reste sur le CPU (CMSIS-NN), sans TFLM.

### Aidge sous macOS

Aidge ne publie des wheels que pour Linux x86_64 et Windows. Sous macOS, l'export Aidge → TOSA → Vela tourne dans
l'image Docker `wildlife-aidge:0.10.1` (`docker/aidge/Dockerfile` : Aidge 0.10.1, tosa-tools 2026.8.0 précompilé,
`aidge_tosa` et `aidge_export_arm_ethos` à des commits figés, Vela 5.1.0) sur une machine Linux x86_64 jointe en
SSH. Tout passe par `scripts/npu/aidge_docker.sh` (build / status / push / run / fetch) ; l'hôte se choisit avec
`DEV2_HOST`. Le firmware reste compilé et flashé sur la machine à laquelle la carte est branchée.

L'image n'a ni les outils du porteur ni onnxruntime. Pour la chaîne du SDK, sans reconstruire l'image :

- cloner les dépôts du porteur dans `external/organisateur/` (non versionné) ;
- les envoyer avec `push` ;
- les placer en tête du `PYTHONPATH` dans `run`.

Les commandes sont dans [notes/2026-11-17-aidge-vers-npu.md](notes/2026-11-17-aidge-vers-npu.md#reproduire).
Faute d'onnxruntime, `sdk_export_report.py` et `sdk_mobilenetv2_animaux.py` calculent les sorties flottantes de
référence avec Aidge. Le fork fixe `tosa-tools==2026.5.0` ; l'image a la 2026.8.0, sans problème constaté. Une fois
sur quatre exports identiques (2026-11-19), Python s'est arrêté sur `Segmentation fault` pendant la quantification ;
la même commande, relancée, a abouti.

## Bi-cœur : détecteur sur HP, classifieur sur HE

Mesures et faits du 2026-12-16 (`cpp/pipeline_dual/`, `cpp/dual_mailbox/`). Marche à suivre et commandes :
[docs/GUIDE_CARTE.md](docs/GUIDE_CARTE.md#bi-cœur--détecteur-sur-hp-classifieur-sur-he) (§5). Images de référence
archivées : `artifacts/firmware/` (un dossier par image, avec `LISEZMOI.md`).

- **Carte mémoire** (adresses vues par le SDK, deux images flashées par `carte.py flasher`) :
  - HP : MRAM `0x80008000`, 1 982 608 o (`pipeline_dual_hp.mram.bin`, détecteur 416).
  - HE : MRAM `0x80300000`, 836 368 o (`pipeline_dual_he.mram.bin`, classifieur).
  - Zone partagée HP/HE : SRAM0 de `0x02340000` à `0x023B8280`, soit 492 160 o (`.bss.dual_shared`, section NOLOAD,
    même adresse dans les deux images). La région du lien `dual_shared.ld` va jusqu'à 768 Kio. L'écriture du HP
    jusqu'à `0x023B8280` est observée sans erreur, mais sans test dédié (à confirmer si la zone doit grossir).
  - Arène du HE (v6.7, `-DDUAL_HE_ARENA_SRAM0`, ON par défaut) : SRAM0 de `0x023B8400` à `0x02400000`, 293 888 o réservés
    (`he_arena_sram0.ld`, `ACTIVATION_BUF_SZ=0x47C00`). L'arène du HE n'est plus dans la SRAM1, partagée avec celle du détecteur du HP.
- **Piège** : la zone partagée est NOLOAD, donc ni copiée ni mise à zéro au démarrage. Toute valeur qui n'est pas
  initialisée au boot par `cpp/pipeline_dual/dual_hp_boot.cpp` (constructeur, avant `main()`) est aléatoire
  (premier relevé T8 incohérent, corrigé le 2026-12-16). Initialiser chaque compteur explicitement.
- **Latence d'un aller-retour HP ↔ HE** (T4, firmware d'essai `DUAL_TRIAL=ON`, commit `0e1abae`,
  `artifacts/mesures/20261216-042648-bi-coeur.json`, MESURÉ) : 1 000 allers-retours, 0 erreur, 0 délai ; latence
  moyenne 3,7 µs (min 3,5, max 4,0 µs), scrutation de la boîte aux lettres.
- **Pipelining (T8, double tampon, MESURÉ, `artifacts/mesures/20261216-055818-bi-coeur.json`)** :
  - scène vide : tour de 112 ms (capture 33 ms, détecteur 59 ms), soit 8,8 img/s, contre 7,8 à 8,3 img/s pour le HP
    seul ; `hp_stalls` = 0, `hp_stall_us_max` = 0, `hp_dropped` = 0. Le HE ne bloque plus le HP.
  - latence de bout en bout `e2e_us` : 117 ms en moyenne, 131 ms au plus, sur 3 images avec animaux vues en direct
    (REQ-003 : ≤ 1 000 ms). Non mesurée sur les cas 0 et 5 animaux.
  - classification HE : 46,5 ms (`rtt_us`) ; recadrage HP : 4,7 ms (`hp_crop_us`).
  - rejeu des 48 images (`replay_chain.py --axf`, HP arrêté par la J-Link) : 58 détections, aucune boîte ni espèce
    différente de la référence `exports/npu/ref-win-2026-12-16-replay50.json` ; rappel 0,8958, chaîne 0,8125. Les temps
    du rejeu ne valent rien (le HP est arrêté).
  - Le pipelining ajoute un tour de latence à l'affichage de l'espèce (réponse du HE lue à l'image suivante).
- **Configuration par défaut depuis le 2026-12-16 (cycle 53) : détecteur 512 × 512 (HP) + classifieur `fond12` (HE, 10 espèces + « fond », export MAX), rejet du fond à marge −8** (sur PC, fond11 à −16 perdait 19 % des animaux sur les fonds forestiers WSU), affichage des espèces N-1. Le build sans option la produit ; `-DDUAL_CLASSIFIER=fond11` (marge −16, `artifacts/firmware/bicoeur-512-fond11-2026-12-16/`), `terrain03` (`bicoeur-final-512-terrain03-2026-12-16/`) et `-DDUAL_DETECTOR=416 -DDUAL_CLASSIFIER=ancien` (T8) restent sélectionnables (`docs/GUIDE_CARTE.md` §5). Images : `artifacts/firmware/bicoeur-512-fond12-2026-12-16/`.
  - **fond12 (MESURÉ, cycle 53, carte laissée dessus)** : HP `eaddcff74a6f2d5d…` 2 028 800 o (identique à fond11), HE `56b6a7ef68823b17…` 837 776 o ; `dual_mem_check.py` OK. Scène vide : tour 182,7 ms, 5,4 img/s, détecteur 104 ms (= fond11) ; 5 animaux (selftest) : tour 215,6 ms, `e2e_us` 320 / 331 ms, HE 88,05 ms (fond11 : 325 / 333 ms) ; `hp_stalls` et `hp_dropped` à 0. Rejeu 48 images (58 boîtes) : décisions de rejet et espèces identiques à la référence TOSA fond12 m = −8 sur 58/58 (2 rejetées des deux côtés), codes identiques 54/58 (mêmes 4 écarts de recadrage qu'avant). Sur le selftest, les 5 espèces lues sont toutes en classe 1 (non comparées à la référence TOSA).
  - **Rejet du fond observé sur la carte (MESURÉ, cycle 59)** : selftest avec l'image sanglier `107034413_179938545` (vue 512, `exports/npu/c59-rejet-selftest/`), HP `build/pipeline_dual_hp_st_f12` : 2 boîtes, les 2 rejetées (classe fond, boîtes identiques au rejeu fond12 et à la référence TOSA m = −8) ; `he_rejected` = `he_classified` = 2 × `hp_posted` (222 pour 111), stalls et drops 0, tour 198 ms. Carte remise sur les images par défaut.
  - **Correctif du magic périmé, v2 (MESURÉ, cycle 61, carte laissée dessus)** : HP `a03cf446bff6cd78…` 2 028 880 o, HE `fd378a5796f99470…` 838 064 o (`artifacts/firmware/bicoeur-512-fond12-v2-2026-12-16/`). **Piège** : la zone partagée est NOLOAD, donc un reset du HE seul le laissait repartir sur l'ancien `magic`, et `take()` lisait `done_seq` dans son cache (demandes fantômes : 2 695 « classifiées » pour 0 demande). Le HE écrit en write-back : une invalidation de la ligne 0 de `g_dual` jetait `he_ready`. Correctif : `boot_id` sur sa propre ligne de cache (fin de `g_dual`), mis à 0 par le HP puis renouvelé en dernier ; le HE le surveille (`take(20000)`), refait sa poignée de main et nettoie `he_ready` vers la SRAM. Compteurs à 0 après les deux séquences (HE puis HP ; HE seul puis HP, `scripts/board/reset_dual.py [--mode he-seul]`), `hp_dropped` 0 ; tour 182,7 ms inchangé, rejeu 48 images 58/58 décisions et espèces. `hp_dropped` = 2 observé avant : le HE n'était pas prêt quand une détection est arrivée (voulu). Après un reset J-Link du HP, `replay_chain.py` échoue (HP en faute) : reflasher avant un rejeu.
  - **Arène du classifieur HE `fond12` (MESURÉ, cycle 62, HE `fd378a57…`)** : occupée 264 592 o (`he_arena` de `g_dual`, relu par J-Link) ; réservée `ACTIVATION_BUF_SZ` 0x80000 = 524 288 o (512 Kio) ; estimation de Vela (export `fond12-2026-12-16-he`) 258,0 Kio (264 192 o), 6,11 ms. Écart mesure/Vela : +400 o.
  - **Décomposition du tour 512, scène vide (MESURÉ, cycle 63, HP `a03cf446…`)** : 40 lectures J-Link de `g_stats` : capture caméra 49 ms, prétraitement 9 ms, détecteur 104 ms, affichage 17 ms, soit 179 ms ; tour 183,05 ms, reste 4 ms (valeurs constantes sur les 40 lectures). `lire_dual.py` expose désormais `capture_ms`, `preprocess_ms`, `draw_ms`.
  - **Redimensionnement caméra séparable Helium (MESURÉ, cycle 71, branche `exp/redim-camera`, carte laissée dessus)** : `get_image_data` du SDK remplacée par `--wrap` (`cpp/pipeline_dual/camera_wrap.c` + `camera_resize.cpp`, SDK intact, option `-DDUAL_FAST_RESIZE=OFF` pour l'ancien). HP `5f19dba5dec48782…` 2 028 640 o, HE v2 inchangé. Redimensionnement 45,5 → 32,85 ms, recadrage 2,2 → 0 ms, capture 49 → 34 ms, tour 183 → 169,6 ms (5,82 img/s), `hp_stalls`/`hp_dropped` 0. **Identique à l'octet** à l'ancien code (défauts des bords du SDK reproduits) : test hôte (5 trames × 512/416/320), puis sur la carte 0 octet différent sur 3 trames réelles et 2 injectées (`scripts/board/verif_redim.py`). Rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé). Le HAL laisse la caméra ré-écrire `raw_image` dès le retour de `get_image_data` : lire une trame brute par la J-Link après coup ne vaut rien. **Nouvelle référence de la carte** : ces images v3 (`artifacts/firmware/bicoeur-512-fond12-v3-redim-2026-12-19/`) remplacent la v2 comme configuration par défaut ; la v2 reste archivée pour comparaison.
  - **Prétraitement Helium v4 (MESURÉ, cycle 77–80, branche `exp/helium-pretraitement`, carte laissée dessus)** : conversion RGB888 → codes int8 par *gather* d'octets dans la table (`cpp/pipeline_dual/preprocess_helium.cpp`, `-DDUAL_FAST_PREPROCESS=OFF` pour l'ancien). `DUAL_RGB_DTCM` OFF par défaut (placement du RGB en DTCM : aucun gain mesurable, affichage 17 → 18,25 ms). HP `137a31c8bbcbcaf5…` 2 028 720 o, HE v2 `fd378a57…` inchangé. Prétraitement 9 → 3 ms, tour 169,6 → 164,1 ms (6,05 img/s), détecteur 104 ms, `hp_stalls`/`hp_dropped` 0 (`artifacts/mesures/20261219-050708-bi-coeur.json`). **Identique à l'octet** à la voie C sur la carte : 0 octet différent sur 786 432 o pour 5 trames, 3 réelles et 2 injectées couvrant les 256 valeurs (`scripts/board/verif_preprocess.py`, `artifacts/res/verif_preprocess_c80_v4.log`). Rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé). **Nouvelle référence de la carte** : ces images v4 (`artifacts/firmware/bicoeur-512-fond12-v4-helium-2026-12-19/`) remplacent la v3 ; la v3 reste archivée. Le dossier `…-v4-helium-2026-12-19-essai` est l'ancienne image d'essai (avec DTCM, HP `5af775ef…`), à ne pas confondre.
  - **Affichage sous le NPU v5 (MESURÉ, cycle 84, branche `exp/affichage-sous-npu`, carte laissée dessus)** : l'affichage N-1 est dessiné pendant l'attente du NPU (`cpp/pipeline_dual/npu_hook.c`, `-DDUAL_DRAW_UNDER_NPU=ON` par défaut, `=OFF` redonne la v4 ; note `notes/2026-12-19-affichage-sous-npu.md`). HP `1bf2f0af9493a16f…` 2 028 928 o, HE v2 `fd378a57…` inchangé ; `dual_mem_check.py` OK. Tour 164,1 → 145,5 ms (6,78 img/s), détecteur 104 ms, `hp_stalls`/`hp_dropped` 0 (`artifacts/mesures/20261219-075632-bi-coeur.json`). Rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé, `artifacts/res/rejeu_fond12_c84_v5.json`). **Nouvelle référence de la carte** : ces images v5 (`artifacts/firmware/bicoeur-512-fond12-v5-affichage-npu-2026-12-19/`) remplacent la v4 ; la v4 reste archivée.
  - **Double tampon RGB v6 (MESURÉ, cycles 85–92, branche `exp/double-tampon`, carte laissée dessus)** : second tampon RGB `g_dual_rgb_b` en DTCM (0x20002160), image N+1 capturée et redimensionnée pendant le NPU de N (`cpp/pipeline_dual/double_tampon.cpp`, `-DDUAL_DOUBLE_TAMPON=ON` par défaut, `=OFF` redonne la v5 ; note `notes/2026-12-19-double-tampon-implementation.md`). HP `b5795aae368d8274…` 2 029 632 o, HE v2 `fd378a57…` inchangé. Tour 145,5 → 109,9 ms, `npu_ms` 105, `hp_stalls`/`hp_dropped` 0 (`artifacts/mesures/20261219-100855-bi-coeur.json`, `…-105911-bi-coeur.json`). **Identique à l'octet** : `verif_redim.py` et `verif_preprocess.py` à 0 octet d'écart dans les deux tampons ; rejeu 48 : 58/58 décisions et espèces, codes 54/58. **Nouvelle référence de la carte** : images `artifacts/firmware/bicoeur-512-fond12-v6-double-tampon-2026-12-19/` ; la v5 reste archivée. Trois pièges :
    - `get_image_data` s'exécute sous le NPU, entre deux `dual_run_chain` : selon l'endroit où `h` arrête le cœur, le premier arrêt tombe sur l'un ou l'autre point. Les scripts J-Link (`verif_redim.py`, `verif_preprocess.py`) calent donc la phase (un seul point d'arrêt d'abord, le second ensuite) et lisent `R0` dans l'un ou l'autre tampon.
    - ~~`reset_dual.py` laisse le HP en faute sur la v6~~ : **résolu sur la v6.1** (R6, `__wrap_arm_ethosu_npu_init`, 10/10 resets du HP seul sans faute). Sur une image v6 sans correctif, reflasher par `carte.py flasher` (70 s) avant de reprendre.
    - `verif_redim.py --hote` demande un chemin absolu sous Windows (`$(pwd -W)/build/host_resize/host_resize.exe`).
  - **v6.1 robustesse (MESURÉ, cycle 93, branche `exp/robustesse-he` c8748904, adoptée au cycle 95)** : v6 plus les correctifs R6 et R2 (`dual_hp_boot.cpp`, `cpp/dual_mailbox/he_watch.hpp`, `dual_hp_publish.cpp`). HP `8b5d0e8e78e55a8b…` 2 030 528 o, HE `a30ece3101bd0664…` 837 920 o (`artifacts/firmware/bicoeur-512-fond12-v6.1-robustesse-2026-12-19/`), `dual_mem_check.py` OK. Tour 109,6 ms. **Rejeu 48 : le « 58/58 » annoncé était faux** : le HE `a30ece31…` classait autrement que la v6 (7 espèces sur 58 et les 58 logits écartés de `rejeu_fond12_c61.json`, `rejeu_c99_v61_controle.json`) ; le HE construit depuis l'intégration sans option redonne `fd378a57…` (v6), et HP v6.1 + HE v6 rejoue identique à c61 (`rejeu_c102_a_hp61_he6.json`). **Référence juste : v6.1b** = HP `8b5d0e8e…` + HE `fd378a57…` (`artifacts/firmware/bicoeur-512-fond12-v6.1b-2026-12-19/`) ; ne plus utiliser le HE `a30ece31…`. **R6 corrigé** : 10/10 reprises du HP après reset seul, aucune faute. **R2 : REQ-035 non tenue sur la v6.1b (cycle 102 : reprise en 3,14 s au 1er reset, aucune au 2e en 15 s) ; corrigée par la v6.3 (voir plus bas)** : première classification 1,23 à 4,31 s après le reset du HE (5 cas sur 6 au-delà de 2 s) ; `he_ready` reste à 1, démarrage du HE et republication du HP non séparés (note `notes/2026-12-19-audit-he-mailbox.md`).
  - **v6.2 HE Helium (MESURÉ, cycle 106, intégration `422866d5`, carte laissée dessus)** : v6.1b plus la conversion Helium de l'imagette droite côté HE, miroir en C (`-DDUAL_HE_MIRROR_MVE=OFF` par défaut ; le miroir MVE fige le HE dans `ethosu_wait`, ne pas l'activer). HP `0183bb0d0516b562…` 2 030 800 o (code du HP inchangé, sha décalé par `preprocess_helium.cpp`), HE `8d29792725894c6a…` 838 400 o (`artifacts/firmware/bicoeur-512-fond12-v6.2-he-helium-2026-12-19/`). Rejeu 48 : 58 boîtes, espèces et logits identiques à `rejeu_fond12_c61.json` (`artifacts/res/rejeu_v62.json`). Scène vide : tour 109,0 ms, détecteur 105 ms, `hp_stalls`/`hp_dropped` 0. Selftest 5 animaux : classification HE 86,65 → 82,70 ms, `e2e_us` 273,7 ms (302 au plus). **Nouvelle référence de la carte** ; la v6.1b reste archivée. R2 (REQ-035) non corrigée sur la v6.2 ; corrigée par la v6.3.
  - **v6.3 reprise HE (MESURÉ, cycle 111, branche `exp/reprise-he`, carte laissée dessus)** : v6.2 plus le correctif R2 côté HE (`cpp/dual_mailbox/he_resume.hpp`, `npu_calm.hpp`, `-DDUAL_HE_NPU_CALM=ON` par défaut ; repères de démarrage `he_boot`, `he_boot_ms`, `he_ready_boot`, `he_stale` ; `he_ready = 0` dès `main()`, demandes périmées refermées, NPU calmé avant l'IRQ). HP `0183bb0d0516b562…` 2 030 800 o (identique à la v6.2), HE `4c812b8d704823a3…` 839 040 o (`artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/`). **10/10 resets du HE seul repris en 0,43 / 0,485 / 0,64 s (min / moy / max)**, `hp_boot` constant, `he_boot` +1 à chaque reset (`scripts/board/r2_reset_he.py`, `artifacts/res/r2_reset_he_c108.json`) ; démarrage interne du HE : plateforme 7 ms, modèle 4 ms (`he_boot_ms`). Rejeu 48 : 58 boîtes, espèces et logits identiques à `rejeu_fond12_c61.json` (`artifacts/res/rejeu_v63.json`). Scène vide : tour 109,65 ms (9,06 img/s), détecteur 105 ms, `hp_stalls`/`hp_dropped` 0. **REQ-035 tenue.** **Nouvelle référence de la carte** ; la v6.2 reste archivée. Piège : `carte.py executer` lance un Python sans numpy ; passer le chemin absolu du Python du venv (`"$(pwd -W)/.venv/Scripts/python.exe" scripts/board/…`). Les valeurs absolues de `he_boot` et `he_stale` sont aléatoires (zone NOLOAD) : seuls les écarts comptent.
  - **Rapide 416 sur v6.3 (MESURÉ, cycle 115, annexe « Rapide »)** : HP `ba832e4f135ca6cf…` (variante selftest `b444f07a5331ebb1…`), HE `4c812b8d704823a3…` identique à la v6.3 ; images dans `artifacts/firmware/rapide-416-v6.3-2026-12-19/`, `dual_mem_check.py` OK. Scène vide : tour 79,75 ms, 12,45 img/s, `hp_stalls`/`hp_dropped` 0. Selftest 4 animaux : tour 94,8 ms, 10,5 img/s, `e2e_us` 187,7 ms (216 au plus), HE 66,6 ms. Rejeu 48 : 58 boîtes, rappel 0,8958, chaîne 0,7917, identique à l'octet au rejeu v6.1b ; contre la référence reclassée par `comparer_rejet_tosa.py` **avec miroir** (`scripts/board/comparer_rejet_tosa.py --classifier exports/npu/fond12-2026-12-16-he --marge -8`, `artifacts/res/comparer_rapide416_v63.json`) : décisions et espèces 58/58, codes 52/58 (écarts de recadrage de 4 à 12 codes, comme les 54/58 du 512). Pièges : la référence à comparer au rejeu est `ref_tosa_fond12_m8_416_miroir_c126.json` (avec miroir : 58/58 décisions, espèces et codes) ; l'ancienne `_c104` est sans miroir ; `comparer_rejet_tosa.py` prend `fond11` par défaut, passer `--classifier` pour fond12. Plafond d'environ 79,5 ms en 416 comme en 320 : il vient de l'enchaînement capture/redimensionnement, pas du capteur (`notes/2026-12-19-annexe-rapide.md`). Option A (capteur VGA, branche `exp/camera-vga`) suspendue : 79,2 ms, scène noire même en 720p (problème d'éclairage), option non jugée.
  - **Rapide 416 sur v6.7 (MESURÉ, cycle 138)** : HP `0ddf5bbf4ca49eda…` 1 985 936 o (selftest `7972a7c39f9bc1dd…`), HE `316a2b34…` ; images dans `artifacts/firmware/rapide-416-v6.7-2026-12-20/`, `dual_mem_check.py` OK. Scène vide : tour 78,65 ms, 12,53 img/s (v6.3 : 79,75), `hp_stalls`/`hp_dropped` 0. Selftest 4 animaux : tour 77,7 ms, 12,66 img/s (v6.3 : 94,8), `e2e_us` 184,4 ms (240,5 au plus ; v6.3 : 187,7 / 216), HE 67,7 ms, recadrage HP 11,7 ms. Travail sous le NPU : `hook_us` ≈ détecteur (69,9 contre 70,2 ms), `cam_us` 45,6 ms : pas de débordement en moyenne (proportion de tours en débordement non relevée). Rejeu 48 identique à `rejeu_rapide416_v63.json` hors temps (58 boîtes, rappel 0,8958, chaîne 0,7917). Carte remise sur la 512 v6.7.
  - **Piège** : le verrou `carte.py` se relâche entre deux commandes : une série de mesures doit tenir dans **une seule** commande
    `carte.py executer`. Au cycle 123, un agent a reflashé la carte au milieu de la série d'un autre, qui a invalidé ses mesures.
  - **v6.4 défaut HP (MESURÉ, cycle 124, branche `exp/defaut-hp`, carte laissée dessus)** : une erreur caméra ou d'inférence du HP
    passe par la macro `HP_FAIL(code)` : incrément de `hp_faults` et note de `hp_fault_code`, attente de 2 s, puis SYSRESETREQ du cœur
    HP ; `hp_faults` survit au reset (champs dans `boot_id_pad`, disposition de `g_dual` inchangée). `-DDUAL_HP_DEFAUT=ON` par défaut,
    `=OFF` redonne la v6.3. HP `44321f62b7c8213c…` 2 031 024 o, HE `4c812b8d…` inchangé à la v6.3. 5/5 fautes injectées (code 9, erreur
    d'inférence, par `scripts/board/defaut_hp.py`) : HP repris en 2,24 à 2,28 s (mesuré au constructeur de boot), première classification
    du HE relue 5,35 à 5,42 s après l'injection ; `hp_stalls` / `hp_dropped` à 0. Scène vide : tour 109,65 ms, détecteur 105 ms. Rejeu 48
    identique à `rejeu_v63.json` (`artifacts/res/rejeu_v64.json`). Réserve : seule la faute d'inférence (code 9) a été injectée sur la
    carte ; les chemins d'erreur caméra, `get_image_data` et init NPU ne sont pas testés matériellement. La v6.3 reste archivée.
  - **v6.5 recadrage rapide (MESURÉ, cycle 130, branche `exp/recadrage-helium`, carte laissée dessus)** : recadrage des imagettes
    précalculé (`cpp/pipeline_dual/crop_fast.cpp`, scalaire, sans Helium) et hachage FNV-1a hors du chemin nominal. Selftest 5 animaux
    v6.4 → v6.5 : tour 150,6 → 141,7 ms, `hp_crop_us` 23,8 → 14,4 ms, HE 82,8 → 84,8 ms, `e2e_us` 272,9 → 264,3 ms. Scène vide : tour
    109,97 ms. 0 octet d'écart : test hôte sur 5 805 recadrages (`cpp/pipeline_dual/host_test_crop/`), et 10 imagettes sur la carte
    (`scripts/board/verif_recadrage.py`) ; rejeu 48 identique à `rejeu_v64.json` (`artifacts/res/rejeu_v65.json`). HP `4ab43309…`
    2 031 584 o (`-DDUAL_FAST_CROP=ON`, `-DDUAL_PATCH_HASH=OFF`), HE `acbbe6ab…` 838 992 o. `-DDUAL_FAST_CROP=OFF -DDUAL_PATCH_HASH=ON`
    (HP et HE) redonne la v6.4. Réserve : sans `DUAL_PATCH_HASH`, le HE ne contrôle plus l'intégrité des imagettes. Nouvelle référence
    de la carte ; la v6.4 reste archivée.
  - **v6.6 recadrage sous le NPU (MESURÉ, cycle 133, branche `exp/recadrage-sous-npu`, carte laissée dessus)** : le recadrage et la
    publication de l'image N-1 sont différés en tête du crochet NPU de l'image N, avant la capture qui réécrit son tampon RGB
    (`cpp/pipeline_dual/dual_hp_publish.cpp`, `-DDUAL_CROP_SOUS_NPU=ON` par défaut, `=OFF` redonne la v6.5). Selftest 5 animaux, v6.5 → v6.6 :
    tour 142,5 → 131,8 ms, `hp_crop_us` 14,4 → 14,5 ms (désormais sous le NPU), HE 84,8 → 84,2 ms, `e2e_us` 264,5 → 258,1 ms ; scène
    vide tour 109,65 ms ; stalls/drops 0. 0 octet d'écart sur 10 imagettes (`scripts/board/verif_recadrage.py`), rejeu 48 identique à
    `rejeu_v65.json` (`artifacts/res/rejeu_v66.json`). HP `750109f7…` 2 031 744 o, HE `acbbe6ab…` inchangé ; `=OFF` redonne HP `4ab43309…`
    (v6.5). Réserves : le gain de 10,7 ms est inférieur aux 14,4 ms de recadrage, car le HE démarre plus tard ; le repli (publier l'image
    précédente si le crochet NPU n'a pas tourné) n'a pas été testé par injection. Nouvelle référence de la carte ; la v6.5 reste archivée.
  - **v6.7 arène du HE en SRAM0 (MESURÉ, cycle 136, branche `exp/arene-he-sram0`, intégrée au cycle 137, carte laissée dessus)** :
    cause : l'arène TFLM du HE et celle du détecteur du HP partagent la SRAM1, et le NPU du HP ralentit pendant la classification du
    HE (porte : détecteur 121,5 ms HE en marche, 105 ms HE arrêté). Option `-DDUAL_HE_ARENA_SRAM0` (ON par défaut depuis le cycle 137,
    `cpp/pipeline_dual/he_arena_sram0.ld`) : `g_arena` du HE à `0x023B8400`, 293 888 o réservés pour 264 592 o occupés. `=OFF` redonne
    la v6.6 à l'octet. HP `750109f7…` 2 031 744 o inchangé ; HE `316a2b34…` 838 992 o (`=OFF` : `acbbe6ab…`). `dual_mem_check.py`
    OK. Selftest 5 animaux, v6.6 → v6.7 : tour 131,03 → 118,05 ms, détecteur 121,47 → 108,5 ms, HE 84,17 → 84,26 ms, `e2e_us`
    257,3 → 230,7 ms (max 262,3) ; scène vide tour 109,65 ms inchangé ; `hp_stalls`/`hp_dropped` 0. Rejeu 48 identique à
    `rejeu_v66.json` hors temps (`artifacts/res/rejeu_v67.json`). Réserves : seulement 29 Kio de marge d'arène (264 592 o occupés
    contre 293 888 o réservés), à revoir pour tout nouveau classifieur ; un `h` + `exit` dans le J-Link Commander ne tient pas le
    HE arrêté (il relance le cœur) : utiliser `scripts/board/jlink/he_halt_tient.jlink`. Nouvelle référence de la carte ; la v6.6 reste archivée.
  - **Les deux images sans carte (SIMULÉ, 2026-12-31)** : `scripts/dev/simuler_bicoeur.py` compile les vraies sources des deux cœurs avec un SDK
    simulé (`cpp/pipeline_dual/sdk_simule/LISEZMOI.md`) et les fait tourner ensemble dans Renode, avec resets et pannes (80 s, `--long` 5 min).
    Il juge la logique ; il ne voit ni les caches, ni les temps de la carte. Résultat sur la v6.7 : aucune espèce rendue à la mauvaise image,
    mais deux défauts, corrigés par deux options **OFF par défaut, jamais essayées sur la carte** : `-DDUAL_HE_RESYNC=ON` (HP redémarré seul
    pendant que le HE classe, R1) et `-DDUAL_CAMERA_DELAI_MS=500` (caméra muette : sans elle le HP attend sans limite). Sans ces options, les
    images sont inchangées à l'octet. Protocole pour la carte : `notes/2026-12-31-cloture-pistes.md` §5.
  - **Détecteur 640 sur v6.7 (MESURÉ, cycle 148, branche `exp/640-v67`)** : images (HP 640 `c16e9c93d60fee9e`, HE 640 `5fce89333df6bc07`, selftest HP `579b88a341a7548d` + HE `65a16dc84dffb962` à `0x80370000`) dans `artifacts/firmware/qualite-640-v6.7-2026-12-20/LISEZMOI.md` ; commandes `scripts/board/e3_640.sh`, `scripts/board/e3_640_rejeu.sh`. 512 v6.7 → 640 : scène vide tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms ; selftest 5 animaux tour 118,05 → 286,6 ms, `e2e_us` 230,7/262,3 → 481,3/500,2 ms ; rejeu 48 rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292 (la carte égale la référence TOSA 640 : la perte vient de l'int8, pas du firmware) ; pas de trame noire, `hp_stalls`/`hp_dropped` 0. Gain seulement sur les petits animaux, sur PC (E1). **Verdict : faisable, mesuré, non adopté ; le 512 reste le défaut.** Journaux : `artifacts/res/e3_v67_vide.json`, `e3_v67_selftest.json`, `rejeu_640_v67.json`.

  **Historique (configurations antérieures)**

  - Ancienne configuration par défaut du cycle 47 :
  - **fond11 (MESURÉ, cycle 46)** : HP `eaddcff74a6f2d5d…` 2 028 800 o, HE `52c0d8e19a08d120…` 837 632 o. Scène vide : tour 182,7 ms, 5,4 img/s ; 5 animaux : tour 216,3 ms, `e2e_us` 325 / 333 ms, HE 88,1 ms ; `hp_stalls` et `hp_dropped` à 0. Surcoût du rejet nul face à terrain03. Rejeu 48 images : 58/58 décisions et espèces identiques à la référence TOSA. Compteurs lus sur scène vide (cycle 47) : `he_rejected` 1, `he_classified` 1.
  - Les chiffres terrain03 ci-dessous (183 ms, 216 ms…) restent l'ancienne référence.
  - HP `0x80008000`, 2 028 752 o ; HE `0x80300000`, 834 352 o ; `dual_mem_check.py` OK.
  - Chiffres carte du 512 (MESURÉ, scène vide, `bicoeur-512-terrain03-2026-12-16`) : tour 182 ms (détecteur 104 ms), **5,4 img/s**
    contre 8,8 en 416 (−39 %) ; arène occupée 1 840 800 o ; `hp_stalls` et `hp_dropped` à 0. Rejeu de 48 images : 0 octet de
    différence avec la référence TOSA 512 + terrain03. REQ-003 et REQ-006 tenues. Gain 24–48 px (+12,4 points) attesté sur PC
    seulement.
  - **Latence 0 / 5 animaux (MESURÉ le 2026-12-16, `scripts/board/lire_dual.py`, 40 lectures J-Link à chaud chacune,
    `artifacts/mesures/20261216-1115*-bi-coeur.json`)** :

    | | 0 animal (images par défaut, scène vide) | 5 animaux (variante `selftest/`, HP `82fda458…`) |
    |---|---|---|
    | tour / cadence | 183 ms / 5,39 img/s | 216 ms / 4,58 img/s |
    | détecteur | 104 ms | 104,9 ms |
    | `e2e_us` moyenne / max | non défini (le HE n'est pas sollicité) | **320 ms / 331 ms** |
    | `rtt_us` moyen | – | 180 ms (106 à 190) |
    | classification HE (5 imagettes, miroir) | – | 87,9 ms |
    | recadrage HP | – | 23,9 ms |
    | `hp_stalls` / `hp_dropped` | 0 / 0 | 0 / 0 (146 demandes, 146 réponses) |

    REQ-003 (≤ 1 000 ms) tenue avec 5 animaux (331 ms au plus). Espèces lues dans `g_chain` : bouquetin 0,896, chamois
    0,585, bouquetin 0,764, 0,785, 0,569 — boîtes, espèces et scores identiques à la référence TOSA 512 + terrain03
    (`exports/npu/exp-resolution-2026-12-16-selftest512/selftest.json`). Sans animal, `e2e_us` garde la dernière valeur
    écrite (ici 187,6 ms, d'une image au démarrage) : ne pas la lire comme une mesure de scène vide.
    Carte laissée sur les images par défaut (HP `1c834a50…`, HE `fab86c6b…`) : nouvelle référence.

## Opérations à faire valider

Les opérations suivantes modifient la carte et doivent être validées par l'utilisateur avant exécution :

- `updateSystemPackage` : met à jour le firmware de sécurité (SE) de la puce ; impossible de revenir à une version
  antérieure. **Décision actuelle : pas de mise à jour**, on reste en SES v1.100.0. AUGD0005 v1.112 présente cette
  étape comme optionnelle et les changements de 1.112 ne concernent pas le développement ML sur E7 ; à reconsidérer
  seulement si un outil ou une fonction exige explicitement un firmware plus récent.
- `app-write-mram` (et tout script qui l'appelle, comme `flash_mram.sh` du SDK) : écrit une application dans la
  MRAM et remplace la démo d'usine. L'image n'est pas alignée sur 16 octets, il faut ajouter `-p` :
  `cd "$ALIF_SETOOLS_ROOT" && ./app-write-mram -p`
- Tout effacement de la MRAM, toute écriture OTP, et toute opération touchant aux clés ou à l'état de cycle de vie
  (LCS).
