# Historique du projet AIDGE MountAIn

Du 2026-11-17 au 2026-12-21 : étapes, essais, résultats et verdicts de la chaîne détection → classification sur la
carte Alif Ensemble E7 AppKit. Ce document sert de matière première au rapport final (CC BY 4.0) ; il ne contient
aucune prose de présentation.

**Étiquettes des chiffres**
- **MESURÉ** : relevé sur la carte, firmware identifié (empreinte sha256 donnée quand elle est connue).
- **PC** : calculé sur le poste de développement (référence TOSA int8, flottant GPU, estimation Vela).
- **SIMULÉ** : simulateur, sans NPU.
- **POSÉ** : hypothèse de dimensionnement, jamais présentée comme un fait.

**Sources.** Les journaux de mesure sont dans `artifacts/mesures/` (tableau : `artifacts/mesures/TABLEAU.md`), les
sorties brutes dans `artifacts/res/`, les images de firmware dans `artifacts/firmware/` (un dossier par version, avec
un `LISEZMOI.md`), le raisonnement détaillé dans [notes/](../notes/README.md) (fichiers datés) et le dossier de faits du
rapport dans `docs/rapport/FAITS.md`. Les dates remplacent les numéros d'étape internes.

**Jeux d'évaluation** (deux lignes de jeux différents ne se comparent pas) :
- **banc 586** : 586 images iNaturalist de test, chaîne complète (14 images écartées hors champ sur 600) ;
- **Missouri 1006** : pièges photographiques annotés à la main, 1 006 images (685 boîtes d'animaux, 329 images vides) ;
- **sous-jeu 150** : 150 images de Missouri enrichies en petits animaux (97 boîtes de 24 à 48 px, 49 vides) ;
- **48 images** : jeu de rejeu sur la carte (58 boîtes).

---

## 1. Le défi en bref

### 1.1 Contexte

Challenge Aidge 2026, sujet n° 3 « MountAIn » (porteur : MountainEdge). Faire tourner, sur le kit Alif Ensemble E7
AppKit et avec la chaîne outil Eclipse AIDGE, une chaîne de détection puis d'identification d'animaux sauvages de
montagne. Livrables : l'application sur la carte, un rapport et une vidéo de démonstration (publiés sous CC BY 4.0).
Échéances : livrables avant le **2026-12-31**, soutenance le **2027-01-14**.

La chaîne imposée :

```
image caméra → redimensionner → détecter (MegaDetector) → découper → classifier (notre modèle) → « Chamois »
```

Difficulté centrale : pour détecter un animal il faut une grande image, alors que le microcontrôleur a peu de mémoire.
Un animal à 30 m ne fait que quelques dizaines de pixels : si l'on réduit trop l'image, le détecteur ne trouve plus
rien. Tout le travail consiste à garder le maximum de résolution dans le budget mémoire et de temps.

### 1.2 Matériel

| Élément | Valeur | Source |
|---|---|---|
| Carte | Alif Ensemble E7 AI/ML AppKit (AK-E7-AIML), HW rev D3 | étiquette de la carte |
| Puce | AE722F80F55D5LS, révision B4, 13,5 Mo de SRAM, 5,5 Mo de MRAM | base de configuration de SETOOLS |
| Domaine HP | Cortex-M55 à 400 MHz + Ethos-U55 de 256 MAC | documentation Alif |
| Domaine HE | Cortex-M55 à 160 MHz + Ethos-U55 de 128 MAC | documentation Alif |
| Caméra | MT9M114, MIPI CSI-2, 1280×720 RGB565 dans le kit | code du kit |
| Écran | LCD 480×800, RGB565 | code du kit |
| Sonde | J-Link embarquée, un seul port série (VCOM) | guide de la carte |

Les « 8 Mo de SRAM » et « 4,5 Mo de MRAM » de l'énoncé correspondent à ce que voit **un** cœur avec les scripts
d'édition de liens du kit : ITCM 0,25 + DTCM 1 + SRAM0 4 + SRAM1 2,5 = 7,75 Mio, et 4,46 Mio de MRAM visibles. La
puce en contient davantage (13,5 Mo, 5,5 Mo), mais faire tourner deux binaires en même temps oblige à découper cette
mémoire.

### 1.3 Modèles

| | Détecteur | Classifieur |
|---|---|---|
| Modèle | MDv6-YOLOv10-c (MegaDetector v6), officiel | MobileNetV2 (coefficient 0,5, entrée 128×128, ReLU) |
| Origine | pré-entraîné, non réentraîné (consigne) | entraîné par l'équipe sur 10 espèces des Alpes (+ classe « fond » à partir du 2026-12-16) |
| Domaine | HP (Ethos-U55-256) | HE (Ethos-U55-128) |
| Licence | AGPL v3 (Ultralytics), contaminante | selon les jeux de données : CC0, CC BY, CC BY-SA |

Le choix du classifieur a été arbitré sur six critères pondérés : MobileNetV2 (57 points) devant ResNet-18 (47 points,
écarté par ses ~11 Mo de poids, hors budget MRAM) et un réseau dédié (45 points, trop coûteux à entraîner dans le
temps imparti).

### 1.4 Exigences clés

51 exigences, identifiants stables. Les principales (cibles [POSÉ] sauf mention) :

| Exigence | Contenu |
|---|---|
| REQ-002 | entrée du détecteur ≥ 320 × 320 |
| REQ-003 / REQ-006 | latence ≤ 1 000 ms par image ; cadence ≥ 1 image/s |
| REQ-010 / 011 / 012 | seuil de confiance 0,25 ; fusion des boîtes à IoU 0,45 ; au plus 5 détections par image |
| REQ-016 / 017 / 018 | top-1 du classifieur ≥ 80 % ; rappel du détecteur ≥ 70 % ; perte due à l'int8 ≤ 5 points |
| REQ-019 / 020 | poids sur 8 bits entiers ; convolutions exécutées par l'Ethos-U55 |
| REQ-024 / 025 / 026 | détecteur sur HP ; classifieur sur HE ; boîtes échangées par mémoire partagée |
| REQ-004 / 005 | SRAM ≤ 8 Mo ; MRAM ≤ 4,5 Mo |
| REQ-021 / 022 / 023 | image annotée sur le LCD ; nom d'espèce au-dessus de chaque boîte ; temps sur la console série |
| REQ-028 / 029 / 030 | binaire régénérable par une commande ; programmation MRAM par SETOOLS ; diffusion sous AGPL v3 |
| REQ-033 | boîte détectable à partir de 24 × 24 px |
| REQ-034 | consommation moyenne ≤ 150 mW |
| REQ-031 / 032 / 035 / 036 | 50 à 100 000 lux ; −10 à +40 °C ; reprise du NPU < 2 s ; initialisation caméra < 3 s |

---

## 2. Chronologie par phases

Dates calées sur l'historique du dépôt : 26 modifications le 11-17, 27 le 12-08, 18 le 12-09, 53 le 12-16, 48 le 12-19,
40 le 12-20. Aucune activité entre le 11-20 et le 12-08, ni entre le 12-09 et le 12-15 (hors préparation du plan de
travail le 12-15).

### Phase 1 — Installation, premier exemple du SDK, premières estimations (2026-11-17 à 11-19)

**Objectif.** Faire tourner un premier modèle de bout en bout, sans optimiser, et savoir ce que la carte et la chaîne
outil permettent réellement.

**Ce qui a été fait / essayé.**
- Installation de l'outillage de la carte (J-Link, SETOOLS, toolchain Arm GCC 13.3, kit d'évaluation ML d'Alif) et
  vérification des valeurs [POSÉ] de l'énoncé : caméra 1280×720, LCD 480×800 et console à 115 200 bauds sur UART2 se
  retrouvent dans le code du kit et du SDK (`notes/2026-11-17-contraintes-carte-et-kit.md`).
- Constat sur le port série : la carte n'expose qu'**un** port, qui est celui du Secure Enclave (55 000 bauds) avec les
  cavaliers J15 par défaut ; la console applicative demande de déplacer les cavaliers.
- Constat sur la mémoire : les 8 Mo / 4,5 Mo sont ceux d'un cœur ; le SDK place les images HP et HE à la même adresse
  et ne flashe qu'une image à la fois.
- Compilation du SDK avec la caméra MT9M114 (le SDK suppose une ARX3A0 par défaut) : l'image de la caméra s'affiche
  sur l'écran (2026-11-18).
- Export Aidge → TOSA → Vela sous macOS dans une image Docker Linux (Aidge ne publie de roues que pour Linux et
  Windows).

**Résultats (estimations de Vela, cœur HP, [PC])** (`notes/2026-11-17-aidge-vers-npu.md`) :

| Modèle | Entrée | Temps | Pic SRAM | Remarque |
|---|---|---|---|---|
| MobileNetV2-1.0 | 224 | 13,1 ms | 1,44 Mio | 68 opérateurs, tout sur le NPU ; TFLite : 10,7 ms |
| YOLOv10n d'origine (SiLU + PSA) | 320 | 54,3 ms | 0,79 Mio | 344 opérateurs, tout sur le NPU ; TFLite : 48,2 ms, 5,26 Mio |
| MDv6-YOLOv10-c officiel, sorties brutes | 320 | 52,2 ms | 0,79 Mio | MRAM 1,61 Mio |
| `aidge_tosa` officiel, MobileNetV2 | 224 | 77 ms | 9,2 Mio | refusé par Vela en NHWC : à ne pas utiliser |

Profilage par couche de YOLOv10n sur TFLite (PC, estimation Vela) : SiLU prend environ 45 % du temps NPU, le PSA
(MatMul émulé) environ 30 % à 320 ; la variante ReLU sans PSA passe de 48,2 à 16,1 ms en 320 mais demanderait un
réentraînement, interdit par la consigne.

**Décisions et pourquoi.**
- Utiliser le fork d'`aidge_tosa` et la branche `feat/ethos-be-lowering` : sans eux, l'export échoue ou Vela refuse le
  détecteur (erreur « Output data type not supported » sur les îlots flottants).
- Remplacer les paires de `Slice` des blocs C2f par des `Split` équivalents (`scripts/npu/onnx_slices_to_split.py`) : le
  fork convertit mal l'axe des `Slice` en NHWC. Mêmes sorties flottantes avant et après.
- Adopter la convention d'entrée du SDK (`code = round(pixel / 255 × 127)`, zéro à 0, NHWC) et non celle du kit
  d'Alif (`pixel − 128`).

### Phase 2 — Mémoire étendue SRAM6 à SRAM9 (2026-11-20)

**Objectif.** Savoir si l'on peut disposer de plus que les 7,75 Mio vus par le cœur, pour monter en résolution
(`notes/2026-11-20-sram6-9-et-jlink.md`).

**Essais et résultats [MESURÉ].**
- SRAM6 à SRAM9 (5,25 Mio de plus) sont utilisables depuis le HP **sans modifier le SDK**, à trois conditions : les
  alimenter par le Secure Enclave (bits de blocs mémoire **et** domaines `PD_SRAM_CTRL_AON | PD_SRAMS`), leur ouvrir
  une région MPU, les déclarer à l'édition de liens. Motif écrit puis relu sans erreur dans les cinq blocs.
- Ils sont lents : cadencés à 160 MHz, ils écrivent à 153-204 Mo/s contre 1 421 pour SRAM1, et lisent à 73-188 Mo/s
  contre 687 (vus du CPU, 7 à 9 fois plus lents en écriture).
- La J-Link ne voit les cœurs M55 que si le firmware garde le sous-système de débogage (`PD_DBSS`) sous tension ; le
  profil d'exécution du SDK le coupe. Vérifié le 2026-11-20 : connexion et lecture mémoire sur le cœur HP.

**Décision.** Le module `cpp/extended_sram/` est conservé comme réserve de mémoire (plan A pour une arène de
détecteur 640) ; la J-Link devient l'outil de mesure principal, sans geste humain, parce qu'elle lit les compteurs
du firmware sans toucher aux cavaliers de la console.

### Phase 3 — Premier classifieur, premier détecteur, première chaîne sur la carte (2026-12-08)

**Objectif.** Passer de l'exemple du SDK à nos modèles sur la carte : un classifieur entraîné, le détecteur
officiel, puis les deux enchaînés.

**Ce qui a été fait.**
- Exemple MobileNetV2 du SDK exporté, compilé et flashé sur la carte (2026-11-18, démonstration avec 398 classes
  animales d'ImageNet). Le 2026-12-08, MobileNetV2-0,5 à 5 espèces en 128×128 : 24,9 images/s sur le HP, NPU 2 ms
  pour 1,99 ms estimé par Vela, arène occupée 264 592 o pour 258,0 Kio estimés [MESURÉ].
- Détecteur officiel MDv6-YOLOv10-c en 320×320 (`cpp/detector_runner/`) : 12,5 images/s, tour de 80 ms (caméra 24,
  prétraitement 3, NPU 43, affichage 6), arène 824 272 o pour 804,2 Kio estimés, décodage sur le M55 en 0,22 ms
  [MESURÉ]. Le NPU mesuré (43 ms) est inférieur à l'estimation de Vela (52,2 ms).
- Chaîne complète (`cpp/pipeline_runner/`) : 12,5 images/s sur une scène vide (tour 79 ms) ; sur une image d'essai à
  quatre animaux : décodage 0,41 ms, recadrage 4,5 ms et classifieur 2,9 ms par imagette [MESURÉ].
- Premier jeu de rejeu : la J-Link arrête le cœur à l'entrée de la chaîne, écrit une image de test à la place de celle
  de la caméra et relit les résultats.

**Résultats chiffrés** (`notes/2026-12-08-*.md`) :
- Classifieur à 5 espèces, 1 054 imagettes de test iNaturalist [PC] : top-1 86,9 % en flottant et 85,6 % en int8 en 96×96 ;
  89,1 % et 86,6 % en 128×128. Avec 10 espèces en 128 : 84,7 % et 79,7 %.
- Détecteur officiel en 320, 296 images, référence = le même modèle flottant en 640 [PC] : rappel 93,2 % en flottant,
  82,8 % en int8 brut, 86,5 % avec un plancher de 8 sur les logits de classe (`--cls-floor 8`), 91,6 % avec en plus
  `--cls-range 16`. La perte due à l'int8 passe sous les 5 points visés (REQ-018), sur cette mesure qui n'est pas un mAP.
- Chaîne rejouée sur 288 images de test [MESURÉ] : la carte retrouve 82,6 % des animaux quand la référence TOSA du même
  export en retrouve 86,8 % (avant `--cls-range` : 77,1 % et 82,3 %). Cet écart carte/référence sera expliqué le 12-09.
- Pièges photographiques Missouri (1 006 images, 685 animaux), 320×320 [MESURÉ sur la carte, hors correctif SPPF] :
  72,4 % des animaux retrouvés sur la carte, 75,6 % par la référence TOSA, 76,5 % en flottant ; un animal de 24 à 48 px
  de côté n'est retrouvé qu'une fois sur deux ; 10,9 % des 329 images vides signalées sur la carte (majorant : l'annotation
  oublie des animaux).
- Aucune détection n'avait encore été observée par la caméra elle-même (scène vide).

**Décision.** Le goulot de la chaîne n'est pas la vitesse (12,5 images/s en 320) mais la **précision de l'int8** et la
résolution. Les quantifications d'Aidge règlent l'échelle d'une sortie sur la convolution avant le ReLU : les logits de
classe des ancres de fond (jusqu'à −312) étirent l'échelle (pas de 1,5 à 2,6 logits). `--cls-range` resserre l'échelle
de sortie après quantification (pas ramené à 0,13 logit) sans toucher aux poids.

### Phase 4 — Écart NPU/référence, 416 px et 10 espèces (2026-12-09)

**Objectif.** Expliquer pourquoi la carte rend des résultats différents de la référence TOSA, puis monter en résolution
et en nombre d'espèces (`notes/2026-12-09-*.md`).

**Cause de l'écart (MESURÉ).** Vela 5.1.0 n'exécute pas sur le NPU un `RESCALE` int8 → int8 placé derrière un max-pool
sans autre consommateur (le SPPF du détecteur). Localisé par des sondes (`scripts/board/probe_npu.py`) : les sorties de
boîtes s'écartaient de 2 à 4 codes en moyenne. Correctif : exporter avec `--rescale-maxpool`, qui déplace ce changement
d'échelle avant les max-pools sans changer un code. **Depuis ce correctif, la carte rend exactement les résultats de la
référence TOSA** : 86,8 % d'animaux retrouvés, 73,6 % pour la chaîne, mêmes détections et mêmes espèces sur les 288
images.

**Autres gains mesurés sur la carte.**
- `--silu-table` (chaque SiLU en une seule `TABLE`) : détecteur 320 de 43,3 à 31,2 ms, arène de 824 272 à 722 592 o.
- Résolution du détecteur, mesures carte et pièges photo Missouri 1006 (int8 / flottant) :

| Entrée | Détecteur [MESURÉ] | Arène [MESURÉ] | Cadence boucle [MESURÉ] | Animaux retrouvés [PC] | Vides signalées [PC] |
|---|---|---|---|---|---|
| 320 | 31,2 ms | 722 592 o | 12,7 img/s | 75,6 / 76,5 % | 19,2 / 18,2 % |
| 384 | 47,9 ms | 1 037 984 o | 9,3 img/s | 74,5 / 79,4 % | 17,9 / 22,8 % |
| 416 | 59,0 ms | 1 217 184 o | 7,8 à 8,3 img/s | 79,6 / 80,3 % | 23,7 / 29,2 % |

- Le 384 « n'apporte rien » : la quantification y perd 5 points (79,4 → 74,5 %). Le 416 est retenu.
- Classifieur à **10 espèces**, distillé (élève MobileNetV2-0,5, professeur plus grand), exporté avec `--clipping KL` :
  top-1 int8 83,8 % sur 1 862 imagettes de test [PC] (flottant 84,7 %).
- Imagette classée aussi en miroir (`-DPIPELINE_FLIP=ON`) : espèce juste sur image seule 66,2 % → 72,2 % (151 animaux des
  pièges) [PC]. Vote de l'espèce sur plusieurs images (`-DPIPELINE_VOTE=ON -DVOTE_MIN_MARGIN=8`) : 75,5 % [PC].
- Rejeu de 586 images sur la carte : mêmes résultats que la référence, image par image ; chaîne complète 79,9 %
  (79,2 % en 320×320). Sur les pièges photo : 79,6 % des animaux retrouvés en 416 contre 75,6 % en 320 [PC].
- Chiffres de la carte à la fin de la phase : détecteur 59,0 ms, 7,8 à 8,3 images/s, par animal recadrage 4,7 ms et
  classifieur 7,1 ms (deux inférences) [MESURÉ].

**Décision.** Configuration de référence du 2026-12-09 : détecteur 416, classifieur 10 espèces, miroir et vote, sur le
HP seul.

### Phase 5 — Organisation du travail et banc de référence (2026-12-15 à 12-16, matin)

**Objectif.** Reproduire la chaîne sur un poste Windows, ouvrir un journal de mesures unique (`artifacts/mesures/`),
fixer les points faibles et les ordonner par valeur.

**Point de départ chiffré (2026-12-09, HP seul).** Détecteur 416 : 59,0 ms ; 7,8 à 8,3 img/s ; chaîne 79,9 % sur 586
images [MESURÉ] ; Missouri : animaux retrouvés 79,6 %, animaux de 24 à 48 px ≈ 50 %, vides signalées 23,7 % [PC].

**Points faibles retenus, par valeur :** petits animaux (24–48 px) ; un seul cœur utilisé ; aucune mesure de terrain
(vraie caméra, nuit, énergie) ; faux positifs sur images vides.

**Banc de 586 images rejouées sur la carte** (`artifacts/mesures/20261216-104042-banc-600-classifieur.json`) : la carte
égale la référence TOSA sur 586/586 images, avec deux classifieurs : (a) 10 espèces KL : chaîne 77,82 %, animal retrouvé
91,47 %, espèce juste si retrouvé 85,07 % ; (b) `terrain03` : chaîne 81,4 %, animal retrouvé 91,47 %, espèce juste 88,99 %.

**Classifieur régénéré** (PC, 1 862 imagettes de test) : l'élève régénéré le 12-16 donne 81,53 % (miroir 82,71 %) et non
les 83,8 % de l'export du 12-09 ; la comparaison honnête de `terrain03` (augmentation « piège photo », 84,59 %) se fait
à conditions égales : **+3,06 points**. Nuit / infrarouge (201 imagettes Missouri) : 54,23 % → 64,18 %.

### Phase 6 — Deux cœurs, 512 px et rejet du fond (2026-12-16)

**Objectif.** Répartir la chaîne sur HP et HE (REQ-024/025/026), monter la résolution à 512 et supprimer les fausses
alertes sur images vides.

**6a. Bi-cœur (plan : `notes/2026-12-16-plan-bi-coeur.md`).**
- Images HP et HE flashées en une commande : HP en MRAM `0x80008000`, HE en `0x80300000`, zone partagée en SRAM0
  (`0x02340000`, 492 160 o, section NOLOAD), vérification de recouvrement par `scripts/board/dual_mem_check.py`.
- Échange par drapeaux en mémoire partagée, scrutation de la boîte aux lettres : latence d'un aller-retour 3,7 µs en
  moyenne (min 3,5, max 4,0 µs), 1 000 échanges, 0 erreur, 0 délai [MESURÉ,
  `artifacts/mesures/20261216-042648-bi-coeur.json`].
- T6 séquentiel (416) : 48 images identiques au HP seul ; latence estimée 97 ms (somme de mesures, non latence de bout
  en bout).
- T8 pipeliné (double tampon : le HP détecte l'image N+1 pendant que le HE classe la N), 416 + ancien classifieur :
  tour 112 ms, 8,8 img/s (HP seul : 7,8 à 8,3), `hp_stalls` 0, `hp_dropped` 0, `e2e_us` 117 ms en moyenne, 131 ms au
  plus sur trois images vues en direct [MESURÉ, `artifacts/mesures/20261216-055818-bi-coeur.json`]. Rejeu de 586
  images sur la carte (T7) : animal retrouvé 91,47 %, chaîne 77,82 %, 0 écart.
- Conséquence d'architecture : l'espèce affichée est celle de l'image N−1.
- Piège rencontré : la zone partagée est NOLOAD et donc non initialisée au démarrage ; premier relevé incohérent, corrigé
  par une initialisation explicite dans un constructeur de démarrage (`dual_hp_boot.cpp`).

**6b. Résolution 512 (`notes/2026-12-16-resolution-416-512.md`).**
- 512 carré [MESURÉ] : détecteur 104 ms (estimation Vela 101,2 ms, écart +2,7 %), arène 1 840 800 o, tour 182 à 183 ms
  soit 5,4 img/s, contre 8,8 en 416 (−39 %).
- Petits animaux 24–48 px, sous-jeu 150 [PC] : 62,9 % (61/97) en 512 contre 50,5 % (49/97) en 416, soit **+12,4 points** ;
  les vides signalées restent à 10/49. Sur Missouri 1006, 512 int8 : 62,89 % ; flottant GPU : 64,95 %.
- Banc 586 : 512 + `terrain03` donne une chaîne de 80,38 % contre 81,40 % en 416 (−1,0 point) ; 46 images discordantes
  (20 gagnées, 26 perdues par le 512, p ≈ 0,4, non significatif) ; aucune boîte < 48 px dans le banc, qui ne mesure donc
  pas le gain visé.
- Rejeu de 48 images sur la carte en 512 + `terrain03` : 48/48 détections et 43/43 espèces identiques, 0 octet de
  différence avec la référence TOSA ; rappel 0,8958, chaîne 0,8333.
- Latence avec 5 animaux (image d'essai « selftest »), 512 + `terrain03` [MESURÉ] : tour 216 ms (4,58 img/s),
  `e2e_us` 320 ms en moyenne, 331 ms au plus ; classification HE 87,9 ms ; recadrage HP 23,9 ms ; 146 demandes,
  146 réponses. REQ-003 tenue (≤ 1 000 ms). Sans animal, `e2e_us` n'est pas défini.
- **Décision : 512 retenu par défaut** (gain sur les petits animaux, coût de cadence acceptable, REQ-006 largement
  tenue) ; le 416 reste sélectionnable.

**6c. Rejet du fond.**
- Principe : une classe « fond » est ajoutée au classifieur (10 espèces + fond) ; une boîte est rejetée quand
  `c[fond] − max(c[espèces]) ≥ marge`. Aucun surcoût côté HP.
- `fond11`, marge −16 : vides signalées sur Missouri 229 images 56 → 11 (−80 %), chaîne inchangée ; scène vide 182,7 ms
  contre 183 ms [MESURÉ] ; adopté sur la carte.
- Sur les fonds forestiers de WSU Lynx (faune américaine), `fond11` à −16 perd 41 animaux sur 215 (19 %, contre 2,2 % sur le
  banc alpin) : trop sévère hors domaine.
- `fond12` (négatifs forestiers WSU ajoutés, export MAX), **marge −8 retenue** [PC] : vides WSU 29 → 6 (−79 %), Missouri
  52 → 17, cervidés perdus 6/94, banc 7/528 ; chaîne 80,72 %, animal retrouvé 88,91 %, espèce juste 90,79 %. Top-1 83,73 %
  (85,02 % avec miroir).
- Sur la carte [MESURÉ] : scène vide tour 182,7 ms (5,4 img/s), 5 animaux tour 215,6 ms, `e2e_us` 320 / 331 ms, HE 88,05 ms ;
  rejeu 48 images (58 boîtes) : décisions de rejet et espèces identiques à la référence TOSA sur 58/58, codes identiques
  sur 54/58 (4 écarts de recadrage), 2 boîtes rejetées des deux côtés. Rejet observé en direct (selftest sur une image
  de sanglier) : 2 boîtes, 2 rejetées, `he_rejected` = `he_classified` = 2 × `hp_posted`.
- Défaut corrigé : le HE lisait `magic` et `done_seq` dans son cache et, après un reset du HE seul, repartait sur l'ancien
  `magic` (demandes fantômes : 2 695 « classifiées » pour 0 demande). Correctif : `boot_id` sur sa propre ligne de cache,
  poignée de main refaite (v2).

**6d. Affichage.** Boîtes et noms d'espèces au-dessus de chaque animal (REQ-021/022), avec le décalage d'un tour prévu ;
validé à l'œil le 2026-12-16 (images HP `1c834a50…` / HE `fab86c6b…`, 512 + `terrain03`).

**6e. Préparation de la mesure d'énergie.** Méthode écrite (`notes/2026-12-16-mesure-energie.md`) ; aucun instrument de
mesure du courant n'est disponible : décision de ne pas mesurer.

**Décomposition du tour 512 en scène vide** (v2, 40 lectures J-Link, `artifacts/mesures/20261217-001158-bi-coeur.json`) :
capture caméra 49 ms, prétraitement 9 ms, détecteur 104 ms, affichage 17 ms, soit 179 ms ; tour 183,05 ms, reste 4 ms.
C'est cette décomposition qui oriente la phase suivante : le NPU ne représente que 57 % du tour.

### Phase 7 — Optimisations du chemin chaud du HP, v3 à v6.3 (2026-12-19)

**Objectif.** Réduire le tour de 183 ms sans toucher aux modèles ni à leurs résultats : recouvrir le travail du M55 avec
le calcul du NPU, et accélérer ce qui reste. Audit : `notes/2026-12-19-audit-boucle-hp.md`, `…-audit-chemin-hp.md`,
`…-plan-double-tampon.md`.

**Méthode.** Chaque version est contrôlée **à l'octet** (voir §5) puis rejouée sur 48 images : 58 boîtes, décisions et
espèces identiques à la référence. Chaque gain mesuré est comparé au gain posé dans l'audit.

| Version | Changement | Tour scène vide | Gain |
|---|---|---|---|
| v3 | redimensionnement caméra séparable en Helium (Cortex-M55 MVE) | 183 → 169,6 ms (5,82 img/s) | redimensionnement 45,5 → 32,85 ms, capture 49 → 34 ms |
| v4 | conversion RGB888 → codes int8 par *gather* d'octets | 169,6 → 164,1 ms (6,05 img/s) | prétraitement 9 → 3 ms |
| v5 | affichage de l'image N−1 dessiné pendant l'attente du NPU | 164,1 → 145,5 ms (6,78 img/s) | −18,6 ms |
| v6 | double tampon RGB : image N+1 capturée et redimensionnée pendant le NPU de N | 145,5 → 109,9 ms (9,1 img/s) | −35,6 ms ; tour limité par le NPU (105 ms) |
| v6.1 | robustesse : correctifs R6 (HP) et R2 (HE) | 109,6 ms | R6 : 10/10 resets du HP seul sans faute ; R2 non tenue |
| v6.2 | conversion Helium de l'imagette droite côté HE | 109,0 ms | classification HE 86,65 → 82,70 ms |
| v6.3 | reprise rapide du HE (REQ-035) | 109,65 ms (9,06 img/s) | reprise en 0,43 / 0,485 / 0,64 s |

- v4 : placer le tampon RGB en DTCM n'apporte aucun gain mesurable (affichage 17 → 18,25 ms) ; option laissée à OFF.
- v6.1 : l'annonce « 58/58 au rejeu » était fausse. Le HE construit pour cette version (`a30ece31…`) classait autrement
  que la v6 (7 espèces sur 58 différentes, 58 logits écartés). Le HE reconstruit sans option redonne l'empreinte de la v6 ;
  la référence juste est **v6.1b** (HP v6.1 + HE v6). Ce HE n'a plus été utilisé.
- v6.1b : REQ-035 non tenue (reprise du HE en 1,23 à 4,31 s, 5 cas sur 6 au-delà de 2 s) ; cause : `he_ready` restait à 1
  et le démarrage du HE et la republication du HP n'étaient pas séparés (`notes/2026-12-19-audit-he-mailbox.md`).
- v6.2 : le miroir de l'imagette en Helium **fige le HE** dans `ethosu_wait` : option laissée à OFF (miroir en C).
  Selftest 5 animaux : `e2e_us` 273,7 ms (302 au plus).
- v6.3 : démarrage interne du HE mesuré : plateforme 7 ms, modèle 4 ms. REQ-035 tenue.

**Annexe « Rapide » (même jour).** Question : combien d'images par seconde avec une détection encore utile ?
- Tour mesuré : 416 = 79,8 ms, 320 = 79,4 ms, 512 = 109 ms ; **plafond ≈ 79,5 ms**, qui vient de l'enchaînement
  capture/redimensionnement et non du capteur (programmé à 33,3 ms par trame). 416 retenu comme variante « rapide et utile ».
- Livrée sur la v6.3 : scène vide 79,75 ms, 12,45 img/s ; selftest 4 animaux : tour 94,8 ms (10,5 img/s), `e2e_us`
  187,7 ms (216 au plus), HE 66,6 ms ; rejeu 48 : 58 boîtes, rappel 0,8958, chaîne 0,7917.
- **Option A (capteur VGA)** : suspendue, tour 79,2 ms, scène noire même en 720p (éclairage) ; option non jugée.

**Annexe « Qualité » (même jour, sur PC).** Question : un détecteur 640 donne-t-il de meilleures détections, à environ
1 image/s ? (`notes/2026-12-19-annexe-qualite.md`)
- Sur PC, 640 contre 512 int8 : au seuil 0,25, animaux retrouvés 550/685 contre 549/685 ; 66/97 contre 63/97 entre 24 et
  48 px (+3,1 points) ; vides signalées 67/329 contre 81/329.
- Contrepartie : l'int8 comprime les scores de classe de la tête de stride 32, étage après étage (rapport des maxima
  int8/flottant 0,96 → 0,74 → 0,64 en 640, sans compression en 512). Rejeu de 48 images en 640 : 39/48 en int8 contre
  43/48 en flottant ; variantes d'export MAX, KL, AA et calibration 128 sans gain (33 à 40/48).
- Avec le rejet `fond12` (marge −8) : le 640 à 0,25 / 0,15 / 0,10 retrouve 438 / 447 / 452 animaux, 40 / 42 / 43 sur 97 entre
  24 et 48 px, signale 20 / 27 / 34 vides, chaîne au rejeu 48 de 0,7292 / 0,7708 / 0,7917 ; le 512 à 0,25 donne 433, 40, 28
  et 0,8125 : écarts dans le bruit pour environ 95 ms de NPU de plus (POSÉ).

**Seuil de détection.** 0,25 gardé, 0,15 écarté (PC, avec rejet `fond12`) : 549 → 433 animaux (0,25) contre 561 → 434
(0,15) sur 685 ; vides 81 → 28 contre 112 → 38 sur 329 : 0,15 gagne 1 animal pour 10 fausses alertes de plus
(`notes/2026-12-19-seuil-et-rejet.md`). La marge −8 du rejet est conservée : dans le domaine, le rejet reste faible quelle
que soit la taille (2,2 % en natif, 4,9 % à 32 px, top-1 des non rejetées 86–89 %).

**Autres essais du jour.** Passe Aidge réduisant les `Rescale` du détecteur (mise de côté : gain sur PC seulement) ;
Vela 5.2 (écartée : gain d'estimateur seulement) ; filtre ou égalisation des images sombres (écarté) ; spécification d'un
capteur livrant directement du 512×512 (suspendue avec l'option VGA).

### Phase 8 — v6.4 à v6.7, essai 640 sur carte, gel du code (2026-12-20)

**Objectif.** Terminer la robustesse (état Défaut), puis gratter ce qu'il reste sous le NPU, mesurer l'option 640 sur la
carte et geler le code.

- **v6.4, état Défaut du HP (REQ-035 côté HP).** Toute erreur caméra ou d'inférence du HP passe par `HP_FAIL(code)` :
  incrément de `hp_faults`, attente de 2 s, redémarrage du cœur (SYSRESETREQ) ; `hp_faults` survit au reset. 5/5 fautes
  injectées (code 9, erreur d'inférence) : HP repris en 2,24 à 2,28 s, première classification du HE 5,35 à 5,42 s après
  l'injection ; tour 109,65 ms inchangé ; rejeu 48 identique. **Réserve** : les chemins d'erreur caméra, `get_image_data`
  et initialisation du NPU n'ont pas été testés matériellement.
- **v6.5, recadrage à tables.** Recadrage précalculé scalaire (`crop_fast.cpp`) et hachage FNV-1a retiré du chemin
  nominal. Selftest 5 animaux : tour 150,6 → 141,7 ms, recadrage HP 23,8 → 14,4 ms, `e2e_us` 272,9 → 264,3 ms ; gain réel
  −9,4 ms contre −17 posé. 0 octet d'écart sur 5 805 recadrages (hôte) et 10 imagettes (carte). **Réserve** : sans le
  hachage, le HE ne contrôle plus l'intégrité des imagettes.
- **v6.6, recadrage sous le NPU.** Recadrage et publication de l'image N−1 déplacés en tête du crochet NPU de l'image N.
  Selftest : tour 142,5 → 131,8 ms, `e2e_us` 264,5 → 258,1 ms. **Réserves** : gain de 10,7 ms inférieur aux 14,4 ms de
  recadrage (le HE démarre plus tard) ; le repli (publier l'image précédente si le crochet n'a pas tourné) n'a pas été testé
  par injection.
- **v6.7, arène du HE en SRAM0.** Cause trouvée d'un ralentissement du NPU pendant la classification (détecteur 121,5 ms HE
  en marche, 105 ms HE arrêté ; selftest : 117 ms contre 105 ms à vide) : les arènes du détecteur (HP) et du classifieur (HE)
  partageaient la SRAM1. L'arène du HE passe en SRAM0 (`0x023B8400`, 293 888 o réservés pour 264 592 o occupés).
  Selftest 5 animaux : tour 131,03 → 118,05 ms, détecteur 121,47 → 108,5 ms, `e2e_us` 257,3 → 230,7 ms (max 262,3) ;
  scène vide 109,65 ms inchangée. **Réserve** : 29 Kio de marge d'arène seulement.
- **Rapide 416 sur v6.7** : scène vide 78,65 ms (12,53 img/s) ; selftest 4 animaux : tour 77,7 ms (12,66 img/s), `e2e_us`
  184,4 ms (240,5 au plus), HE 67,7 ms, recadrage HP 11,7 ms ; rejeu 48 identique hors temps.
- **Essai 640 sur la carte (v6.7)** (`artifacts/firmware/qualite-640-v6.7-2026-12-20/LISEZMOI.md`) : 512 → 640, scène vide
  tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms ; selftest 5 animaux tour 118,05 → 286,6 ms, `e2e_us`
  230,7 / 262,3 → 481,3 / 500,2 ms ; rejeu 48 rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292 ; pas de trame noire,
  `hp_stalls` et `hp_dropped` à 0. La carte égale la référence TOSA 640 : la perte vient de l'int8, pas du firmware.
  **Verdict : faisable, mesuré, non adopté ; le 512 reste le défaut.**
- **Gel du code le 2026-12-20** (référence v6.7). Livraison : une commande reconstruit les cinq images
  (`scripts/dev/construire_livraison.sh`, 415 s mesurées) et compare taille et sha256 à l'archive (5 sha identiques), puis
  contrôle l'absence de recouvrement mémoire (`docs/LIVRAISON.md`).
- **Énergie** : décision de ne pas la mesurer faute d'instrument ; aucun mode « piège photographique » implémenté. Estimation
  [POSÉ, facteur 2] : 115 à 265 mW pour le système en continu à 9 img/s (`notes/2026-12-20-estimation-energie.md`) ; elle ne
  figure pas dans le rapport.
- Piste « affichage LCD en Helium » déclassée : le travail du HP sous le NPU (≈ 69 ms) ne déborde pas du NPU en 512.

### Phase 9 — Mode démo et vidéo (2026-12-20 et 12-21)

**Objectif.** Montrer la chaîne sur des images choisies, sans dépendre de la scène devant la caméra
(`notes/2026-12-20-mode-demo.md`).

- **Première tentative (injection d'images brutes) abandonnée.** Le débit d'écriture de la J-Link vers la SRAM, cœur en
  marche, est de 75 Kio/s [MESURÉ], quelle que soit la vitesse SWD (4 000, 12 000 ou 20 000 kHz) ; une image 512² RGB565
  (512 Kio) met 6,83 s, soit 0,15 img/s ; en RGB888, ≈ 10,2 s.
- **Solution retenue.** Image JPEG 512² décodée par le HP (bibliothèque TJpgDec, licence permissive compatible avec
  l'AGPL v3), option `-DDUAL_DEMO=ON` réservée au HP ; le build sans option reste identique à l'octet à la v6.7. Qualité 70,
  JPEG ≤ 40 Kio : décodage 74 ms en moyenne (92,5 au plus), **1,26 img/s** (0,96 à la qualité 85), tour 110,3 ms, `hp_stalls`
  et `hp_dropped` à 0 [MESURÉ]. Selftest 5 animaux : 5/5 boîtes (IoU 0,93 à 0,99), 5/5 espèces ; à la qualité 85, 4/5 boîtes.
- **Carte contre PC** sur 5 images : boîtes à 1 px près (5 px sur un bord), espèces identiques sur 8 boîtes sur 9 (le
  décodeur de la carte diffère de celui de Pillow d'environ 1 code).
- **Jeu de démo** : 52 images CC BY, CC0 ou CDLA-Permissive-1.0 (crédits dans `artifacts/demo/CREDITS.md`, noms d'auteurs
  corrigés le 2026-12-21) ; référence PC (détecteur 512, `fond12`, marge −8, miroir, JPEG q70) : 40 images justes sur 52.
- **Script de vidéo** : 28 images en boucle, essai sur la carte 28/28 prises, 0 erreur, boucle de 136,6 s. Un générique et un
  diaporama sont générés (`scripts/demo/diaporama.py`).
- **Échecs montrés volontairement** (`artifacts/demo/SELECTION.md`) : un bouquetin lu lièvre, chamois ou sanglier ; une scène
  multi-animaux de nuit infrarouge (oiseaux hors liste) ; un cerf de nuit infrarouge non détecté.
- **Limites** : formats RGB bruts jamais essayés sur la carte ; l'injecteur n'a pas tourné plus de 20 images de suite hors
  du script de vidéo ; ce mode remplace la caméra et n'est pas la configuration de référence.

---

## 3. Évolution du firmware

Tous les chiffres sont MESURÉS sur la carte, scène vide sauf mention. « – » = non relevé. HE inchangé = même image que la
ligne précédente. Archives dans `artifacts/firmware/<version>/`. Le « selftest » est l'image d'essai embarquée à plusieurs
animaux (5 sauf indication).

| Version (date) | Apport | Tour (ms) | Cadence (img/s) | `e2e_us` moy. / max (ms) | HP (sha256 début) | HE (sha256 début) |
|---|---|---|---|---|---|---|
| HP seul 416 (12-09) | détecteur 416 + 10 espèces, miroir, vote | – (7,8 à 8,3 img/s) | 7,8 à 8,3 | – | non relevée | – |
| T8 bi-cœur 416 (12-16) | HP + HE pipelinés, double tampon | 112 | 8,8 | 117 / 131 (3 images) | non relevée | non relevée |
| 512 + `terrain03` (12-16) | détecteur 512 par défaut | 183,1 (5 animaux : 216,3) | 5,39 | 320 / 331 | `1c834a50…` | `fab86c6b…` |
| 512 + `fond11` (12-16) | classe fond, marge −16 | 182,7 (216,3) | 5,4 | 325 / 333 | `eaddcff7…` | `52c0d8e1…` |
| 512 + `fond12` (12-16) | marge −8 | 182,7 (215,6) | 5,4 | 320 / 331 | `eaddcff7…` | `56b6a7ef…` |
| v2 (12-16) | correctif du `magic` périmé | 183,05 | 5,39 | – | `a03cf446…` | `fd378a57…` |
| v3 (12-19) | redimensionnement Helium | 169,6 | 5,82 | – | `5f19dba5…` | `fd378a57…` |
| v4 (12-19) | prétraitement Helium | 164,1 | 6,05 | – | `137a31c8…` | `fd378a57…` |
| v5 (12-19) | affichage sous le NPU | 145,5 | 6,78 | – | `1bf2f0af…` | `fd378a57…` |
| v6 (12-19) | double tampon RGB | 109,9 | 9,1 | – | `b5795aae…` | `fd378a57…` |
| v6.1 (12-19) | robustesse R6 et R2 | 109,6 | – | – | `8b5d0e8e…` | `a30ece31…` (fautif, abandonné) |
| v6.1b (12-19) | HP v6.1 + HE v6 (référence juste) | 109,6 | – | – | `8b5d0e8e…` | `fd378a57…` |
| v6.2 (12-19) | conversion Helium côté HE | 109,0 | – | 273,7 / 302 | `0183bb0d…` | `8d297927…` |
| v6.3 (12-19) | reprise du HE (REQ-035 tenue) | 109,65 (selftest : 153,97) | 9,06 | 278 / 302 (selftest) | `0183bb0d…` | `4c812b8d…` |
| v6.4 (12-20) | état Défaut du HP | 109,65 (selftest : 150,6) | – | 272,9 | `44321f62…` | `4c812b8d…` |
| v6.5 (12-20) | recadrage à tables | 109,97 (selftest : 141,7) | – | 264,3 | `4ab43309…` | `acbbe6ab…` |
| v6.6 (12-20) | recadrage sous le NPU | 109,65 (selftest : 131,8) | – | 258,1 | `750109f7…` | `acbbe6ab…` |
| **v6.7 (12-20), référence gelée** | arène du HE en SRAM0 | 109,65 (selftest : 118,05) | 9,06 | 230,7 / 262,3 | `750109f7…` | `316a2b34…` |
| Rapide 416 sur v6.3 (12-19) | détecteur 416 | 79,75 (selftest 4 : 94,8) | 12,45 | 187,7 / 216 | `ba832e4f…` | `4c812b8d…` |
| Rapide 416 sur v6.7 (12-20) | détecteur 416 | 78,65 (selftest 4 : 77,7) | 12,53 | 184,4 / 240,5 | `0ddf5bbf…` | `316a2b34…` |
| 640 sur v6.7 (12-20), non adopté | détecteur 640 | 260,6 (selftest : 286,6) | 3,8 | 481,3 / 500,2 | `c16e9c93…` | `5fce8933…` |
| Démo v6.7 (12-20), hors référence | JPEG injecté par la J-Link | 110,3 | 1,26 (limité par la J-Link) | – | `fc8f0561…` | `316a2b34…` |

Détails complémentaires :
- Le détecteur reste à 104–105 ms de NPU en 512 de la v2 à la v6.7 ; seuls le travail du M55 et son recouvrement ont changé.
- En 512, le tour en scène vide (183,05 → 109,65 ms) est donc limité par le NPU depuis la v6. Les gains de la v6.5 à la v6.7
  se voient surtout avec des animaux (selftest : 150,6 → 118,05 ms) et sur la latence de bout en bout (272,9 → 230,7 ms).
- Tailles des images (octets) : HP 2 028 800 (v1) à 2 031 744 (v6.5 à v6.7), HE 837 776 à 839 040 ; total v6.7 :
  2 031 744 + 838 992 = 2 870 736 o sur 4,46 Mio de MRAM visibles. Variante 416 : HP 1 985 936 o.

---

## 4. Pistes explorées

Étiquettes des verdicts : adoptée, écartée, suspendue, non explorée. Chiffres [PC] sauf mention.

### 4.1 Adoptées

| Piste | Chiffre qui a tranché |
|---|---|
| Bi-cœur HP + HE, boîtes par mémoire partagée | aller-retour 3,7 µs ; T6 puis T8 sur la carte [MESURÉ] |
| Pipelining HP / HE (double tampon) | tour 112 ms contre 7,8–8,3 img/s en HP seul ; `hp_stalls` 0 [MESURÉ] |
| Plusieurs animaux par image (5 au plus) | `e2e_us` 331 ms au plus avec 5 animaux [MESURÉ] |
| Résolution 512 carré | +12,4 points sur 24–48 px (62,9 contre 50,5 %), vides inchangées ; −39 % de cadence |
| Imagette en miroir | espèce 66,2 → 72,2 % (image seule) |
| Vote temporel de l'espèce | espèce juste 72,2 → 75,5 % |
| Augmentation « terrain » (`terrain03`) | nuit 64,2 contre 54,2 % ; test +3,06 points à conditions égales |
| Classe « fond » (`fond11`, puis `fond12`, marge −8) | vides −79 à −80 % ; animaux perdus 7/528 (banc), 6/94 (cervidés) |
| Quantification `--clipping KL` ; `--cls-floor 8` et `--cls-range 16` ; `--silu-table` ; `--rescale-maxpool` | voir phases 3 et 4 |
| Affichage sous le NPU (v5) | tour −18,6 ms |
| Double tampon RGB (v6) | tour −35,6 ms |
| Redimensionnement Helium (v3), prétraitement Helium (v4) | −13,4 ms et −5,5 ms |
| Conversion Helium côté HE (v6.2) | classification HE −3,95 ms |
| Reprise du HE (v6.3) et état Défaut du HP (v6.4) | REQ-035 : 0,64 s au plus ; HP repris en 2,24 à 2,28 s |
| Recadrage à tables et hachage hors chemin nominal (v6.5) | recadrage 23,8 → 14,4 ms ; gain réel −9,4 ms contre −17 posé |
| Recadrage sous le NPU (v6.6) | tour −10,7 ms (≤ 14 espérés) |
| Arène du HE en SRAM0 (v6.7) | tour −13 ms au selftest, détecteur 121,5 → 108,5 ms |

### 4.2 Écartées ou non retenues

| Piste | Chiffre qui a tranché |
|---|---|
| Résolution 384 | quantification : 79,4 → 74,5 % sur les pièges ; 47,9 ms pour rien |
| Entrée 16:9 (512×288) | 47,7 % sur 24–48 px contre 50,5 % pour le 416 carré ; flottant 512×288 : 76,77 % contre 83,21 % (512 carré) |
| Tuiles 2×2 (SAHI-like) | 24–48 px 58,3 % (même que 512 seul) ; variante G4P 61,1 % (+2,8 points, une boîte) pour 416–520 ms de NPU contre 104 ms et des animaux en trop ×3 |
| Deux passes (plein champ puis zoom natif) | +1,0 point (A/B) et +2,1 points (C) sur 24–48 px ; critère +3 non atteint |
| 640 carré (E3 sur la carte) | +3,1 points sur 24–48 px (PC) ; tour 260,6 ms, rejeu 48 chaîne 0,8125 → 0,7292 [MESURÉ] |
| `terrain05` | test 83,57 % contre 84,59 % ; nuit 63,2 contre 64,2 % |
| `fond11` à marge −16 sur fonds forestiers | animaux perdus 41/215 (19 %) |
| Seuil de détection 0,15 | +1 animal pour +10 fausses alertes |
| Filtre ou égalisation des images sombres | détecteur : aucun filtre ne fait mieux que 64,2 % ; imagette : +7,0 points la nuit mais faux rejets 22,9 → 10,4 %, jour inchangé |
| Passe Aidge réduisant les `Rescale` (P1/P1b) | gain visible sur PC seulement, mise de côté |
| Vela : poids en SRAM, Concat | gains de 0,11 ms (poids en SRAM) et 0,2 % (Concat) : abandonnés ; leviers réels identifiés : 60 `Rescale` (22,8 ms, 22,5 %) et 2 MatMul du PSA (35,5 ms, 35,1 %) |
| Miroir de l'imagette en Helium (HE) | fige le HE dans `ethosu_wait` ; miroir en C conservé |
| Affichage LCD en Helium | le travail HP sous le NPU (≈ 69 ms) ne déborde pas ; gain attendu nul en 512 |
| Capteur VGA / image 512 livrée par le capteur | 79,2 ms, scène noire même en 720p ; suspendue |
| Mesure de l'énergie, mode piège photographique | pas d'instrument de mesure du courant ; estimation POSÉE seulement |
| Trame fraîche (2026-12-31) | SIMULÉ : l'ordre prévu porte le tour de 109,7 à 119,4 ms ; un autre ordre rajeunit l'image de 77 ms, marge de 2 ms au pire cas |
| Vela 5.3 (2026-12-31) | 2 648 commandes du NPU sur 2 689 identiques à la 5.1.0 : gain d'estimateur seulement |

### 4.3 Jamais explorées (ou sans verdict chiffré)

- Statistiques locales (6) et disque externe (8) : aucune exigence ne les demande.
- Banc caméra réel, mode caméra adapté (REQ-107), jeu d'essai équilibré de nuit / infrarouge d'au moins 100 images de
  24–48 px.
- Écrêtage par nœud de la tête de stride 32 (suspendue avec le 640) et calibration élargie limitée à cette branche.

---

## 5. Méthodes de vérification

1. **Référence Python du pré/post-traitement et build hôte du C++.** Décodage YOLOv10 (`mountain.yolov10_decode`, comparé
   au décodeur C++ par `make check-decoder`), recadrage, redimensionnement (`scripts/board/verif_redim.py --hote`),
   recadrage à tables (5 805 recadrages comparés sur l'hôte).
2. **Référence TOSA int8.** Le même graphe int8 est exécuté sur PC ; la carte doit en rendre les sorties exactes. Les
   écarts ont servi à trouver l'erreur du SPPF (§ phase 4) et le HE fautif de la v6.1.
3. **Rejeu J-Link.** La J-Link arrête le cœur à l'entrée de la chaîne, écrit une image de test à la place de celle de la
   caméra et relit les résultats (`scripts/board/replay_chain.py`) : 10,8 s par image, dont 95 % en écriture. Le rejeu de 48
   images (58 boîtes) compare boîtes, espèces, logits et codes à la référence ; il n'éprouve ni l'optique ni l'exposition.
   Rejeu de 586 images pour le banc complet.
4. **Contrôle à l'octet.** Après toute optimisation du chemin d'image, comparaison des tampons sur la carte avec la voie C :
   0 octet différent sur 786 432 o pour 5 trames (3 réelles, 2 injectées couvrant les 256 valeurs), dans les deux tampons du
   double tampon (`verif_redim.py`, `verif_preprocess.py`, `verif_recadrage.py`).
5. **Lecture des compteurs par J-Link** (`lire_dual.py`, `g_stats`, `g_chain`, `g_dual`) : tour, détecteur, `hp_stalls`,
   `hp_dropped`, `e2e_us`, 40 lectures à chaud par mesure. Le mode d'emploi impose de tenir une série de mesures dans une
   seule commande verrouillée.
6. **Bancs de données.**
   - Missouri Camera Traps (CDLA-Permissive-1.0) : 1 196 images sur disque, 1 006 évaluées après écart de 190 images hors
     champ, 685 boîtes d'animaux et 329 images vides ; critère « animal retrouvé » = IoU ≥ 0,5 ; les images vides signalées
     sont des majorants, car l'annotation oublie des animaux.
   - iNaturalist (observations « niveau recherche », CC0 / CC BY / CC BY-SA) : classifieurs 5 puis 10 espèces ; découpage par
     observateur (0 observateur en commun entre entraînement et test) ; banc de 586 images.
   - WSU Lynx (CDLA-Permissive-1.0) : négatifs forestiers et évaluation du rejet (600 vides, 300 cervidés).
   - Sous-jeu 150 : 150 images enrichies en petits animaux (graine 20261216) pour mesurer les 24–48 px.
7. **Journal de mesures unique** (`scripts/bench/mesures.py ajouter …`) : chaque chiffre a une étiquette, un commit et une
   commande rejouable ; 35 journaux sur 83 portent un arbre modifié, donc ne se rejouent pas exactement au commit indiqué.
8. **Vérification d'ensemble** (`scripts/dev/verifier.py`) : tests Python, compilation, parités C++ ↔ Python ; version
   rapide pendant le travail, complète après chaque fusion.
9. **Verrou de la carte** : une seule carte, partagée sous verrou (`scripts/board/carte.py`) ; l'état du firmware chargé
   est noté (`artifacts/carte/etat.json`) pour qu'aucune mesure ne soit faite sur la mauvaise image.

---

## 6. Résultat final face aux exigences

Configuration finale : détecteur 512 carré (HP) + classifieur `fond12` (HE), rejet à marge −8, bi-cœur pipeliné, firmware v6.7
(HP `750109f7…`, HE `316a2b34…`), code gelé le 2026-12-20. Statuts : tenue / partielle / non tenue / non mesurée.

| Exigence | Cible | Mesuré | Étiquette | Statut |
|---|---|---|---|---|
| REQ-002 entrée | ≥ 320×320 | 512×512 | MESURÉ | tenue |
| REQ-003 latence | ≤ 1 000 ms | `e2e_us` 230,7 ms en moyenne, 262,3 au plus (5 animaux, v6.7) ; 640 : 500,2 ms | MESURÉ | tenue |
| REQ-006 cadence | ≥ 1 img/s | 9,06 img/s en 512 (scène vide) ; 12,53 en 416 ; 1,26 en mode démo | MESURÉ | tenue |
| REQ-012 | ≤ 5 détections | 5 animaux traités, 0 perte | MESURÉ | tenue |
| REQ-016 top-1 | ≥ 80 % | 83,73 % int8 (85,02 % avec miroir), 10 espèces | PC | tenue, proche de la cible |
| REQ-017 rappel | ≥ 70 % | Missouri 1006, 512 int8 : 81,31 % ; banc 586 : 88,91 % ; sous-jeu 150 : 62,5 % | PC | tenue, sous réserve des petits animaux |
| REQ-018 perte int8 | ≤ 5 points | 416 : −1,1 point ; 320 : −1,6 point ; 512 : −1,9 point (proxy de rappel à seuil 0,25, pas un mAP) | PC | tenue (proxy) |
| REQ-019 poids int8 | int8 | détecteur et classifieur int8 sur la carte ; rejeu 48 : 58/58 décisions identiques | MESURÉ | tenue |
| REQ-020 NPU | convolutions sur l'U55 | tout sur le NPU (416, 512, 640) ; NPU 104–105 ms (Vela 101,2) | PC / MESURÉ | tenue |
| REQ-024 / 025 | HP / HE | détecteur 105 ms sur HP, classification 84,26 ms sur HE (5 imagettes) | MESURÉ | tenue |
| REQ-026 | mémoire partagée | aller-retour 3,7 µs, 1 000 échanges sans erreur | MESURÉ | tenue |
| REQ-033 boîte ≥ 24×24 | rappel 24–48 px | 62,9 % (61/97) en 512 ; ≈ 1 sur 2 en 320 | PC | partielle |
| REQ-034 énergie | ≤ 150 mW | non mesurée (aucun instrument) ; estimation POSÉE 115–265 mW à 9 img/s, facteur 2 | POSÉ | non mesurée |
| REQ-004 SRAM | ≤ 8 Mo | arène détecteur 1 840 800 o, zone partagée 492 160 o, arène HE 264 592 o | MESURÉ | tenue (total non relevé en un seul chiffre) |
| REQ-005 MRAM | ≤ 4,5 Mo | 2 870 736 o (HP + HE, v6.7) | MESURÉ | tenue |
| Tampon capteur | ≤ 1,5 Mo [POSÉ] | image 1280×720 RGB565 : 1,76 Mio | POSÉ | non tenu à la lettre ; contournement non documenté |
| REQ-007 | redimensionnement | prétraitement 9 ms (v2), 3 ms (v4) | MESURÉ | tenue |
| REQ-008 / 009 | boîtes et scores | rejeu 48 : 0 octet de différence avec TOSA | MESURÉ | tenue |
| REQ-010 / 011 | seuil 0,25, NMS 0,45 | seuil 0,25 gardé ; 0,15 écarté ; 0,30 évalué : −2 points sur 24–48 px en 416 | PC | tenue |
| REQ-013 / 014 | imagette, espèce | recadrage 14,5 ms (5 animaux, v6.6 sous le NPU) ; espèce juste si retrouvé 90,79 % (banc 586, PC) | MESURÉ / PC | tenue |
| REQ-015 | enchaînement | `hp_stalls` 0, `hp_dropped` 0 | MESURÉ | tenue |
| REQ-021 / 022 | affichage annoté | validé à l'œil le 2026-12-16 ; espèce de l'image N−1 | MESURÉ (visuel) | tenue |
| REQ-023 | temps sur console | temps lus par la J-Link ; code console présent, non relevé (cavaliers J15 à déplacer) | – | partielle |
| REQ-027 | ONNX fp32 en entrée | chaîne `alif-aidge-export` | – | tenue |
| REQ-028 | commande unique | `bash scripts/dev/construire_livraison.sh`, 415 s, 5 sha identiques | MESURÉ | tenue |
| REQ-029 | SETOOLS / PRG USB | flash par `carte.py flasher`, environ 75 s | MESURÉ | tenue |
| REQ-030 | AGPL v3 | dépend de la licence d'Ultralytics ; non vérifiée juridiquement | – | non vérifiée |
| REQ-031 / 032 | 50–100 000 lux ; −10 à +40 °C | aucun banc de lumière ni de température | – | non mesurées |
| REQ-035 | reprise NPU < 2 s | HE : 0,43 / 0,485 / 0,64 s (10/10 resets, v6.3) ; HP : 2,24–2,28 s après faute injectée (5/5) | MESURÉ | tenue (HE) ; HP hors cible de 2 s car l'attente de 2 s est voulue ; **non tenue si la caméra devient muette** (SIMULÉ, limite 7) |
| REQ-036 init caméra | < 3 s | non chronométrée | – | non mesurée |
| REQ-108 à 111 | 256 / 128 MAC, 400 / 160 MHz | U55-256 sur HP, U55-128 sur HE ; fréquences non revérifiées séparément | – | tenue (matériel) |

### Limites connues

1. **Classifieur proche de la cible** : top-1 int8 83,73 % (cible 80 %) ; espèce juste si retrouvé 90,79 % sur le banc, mais
   seulement 10 espèces plus un fond, sur la faune alpine d'iNaturalist.
2. **Nuit et infrarouge** : top-1 64,2 % sur 201 imagettes (aucune espèce alpine de nuit dans le jeu) ; l'heuristique
   « niveaux de gris » confond infrarouge et noir et blanc diurne ; deux des trois échecs de la vidéo sont des scènes de nuit.
3. **Petits animaux de 24 à 48 px** : environ 1 sur 2 en 320 et 416, 62,9 % en 512 (PC, 97 boîtes, ±1 boîte = ±1 point).
   Le gain de +12,4 points est mesuré sur PC seulement ; sur la carte, seule la cadence est mesurée en 512. Le banc de 586
   images n'a aucune boîte < 48 px.
4. **Images vides signalées** : majorants (annotation incomplète) ; 26,4 % (87/329) en 512 avant rejet `fond12`, contre
   23,7 % en 416 et 19,2 % en 320. Fonds alpins réels non mesurés ; seuil de rejet réglé sur 10 fausses détections ; forte
   variance entre sites (perte de 19 % à −16 avec `fond11` sur WSU).
5. **Énergie non mesurée** : aucun instrument ; la consommation lue sur nos images inclurait le sous-système de débogage
   (`PD_DBSS`), absent d'un firmware de production ; aucune veille entre deux images. Pas de mode piège photographique.
6. **Marge d'arène du HE de 29 Kio** (264 592 o occupés contre 293 888 o réservés) : à revoir pour tout nouveau classifieur.
7. **Chemins non testés matériellement** : erreurs caméra, `get_image_data` et initialisation du NPU de l'état Défaut du HP
   (seule l'erreur d'inférence a été injectée) ; intégrité des imagettes côté HE (hachage désactivé à partir de la v6.5) ; zone
   partagée au-delà de `0x023B8280` (écriture observée sans erreur, sans test dédié). Au simulateur seulement (2026-12-31, SIMULÉ,
   `notes/2026-12-31-cloture-pistes.md`) : le repli du recadrage sous le NPU fonctionne ; **une caméra qui n'envoie plus rien fige le HP** ;
   un reset du HP seul pendant une classification désaccorde la boîte aux lettres. Deux options corrigent ces défauts, OFF par défaut et
   jamais essayées sur la carte : `DUAL_CAMERA_DELAI_MS` et `DUAL_HE_RESYNC`.
8. **Terrain non évalué** : le rejeu J-Link ne teste ni l'optique ni l'exposition ; pas de banc caméra réel, pas d'essai en
   conditions de lumière ou de température de REQ-031/032, REQ-036 non chronométrée.
9. **Décalage d'un tour** : l'espèce affichée est celle de l'image N−1 (pipelining).
10. **Détecteur non réentraîné** (consigne) ; il garde ses limites sur les petits animaux et la nuit.
11. **Licence** : AGPL v3 contaminante pour le détecteur ; impossible à réutiliser tel quel pour un produit commercial.

---

## 7. Pièges et leçons

### Chaîne outil et quantification
- **Fork obligatoire** : utiliser `aidge_tosa` du porteur (pas l'officiel) et la branche `feat/ethos-be-lowering` d'`aidge_export_ethos` ;
  sinon l'export échoue ou Vela refuse le modèle. Le SDK teste la signature de l'option `ethos_be` et s'en passe sans
  prévenir.
- **Python 3.11 ou 3.12 uniquement** (pas 3.13) ; entrées ONNX dans [0, 1] et en NCHW ; le build vérifie que l'export visait
  le bon sous-système (`--target hp` ne se compile pas en HE).
- **`Slice` et NHWC** : le fork coupe encore l'axe des `Slice` comme s'il était en NCHW ; remplacer par des `Split`.
- **Convention d'entrée** du SDK ≠ celle du kit d'Alif : ne pas mélanger les modèles des deux.
- **La quantification est l'étape piégeuse** : sans réglage, les logits de classe sont écrasés (pas de 1,5 à 2,6 logits).
  `--cls-floor`, `--cls-range`, `--clipping KL` et la calibration sur plusieurs images (le SDK ajuste l'échelle de sortie sur
  une seule image) ont fait passer le rappel de 82,8 % à 91,6 %. La perte int8 d'un détecteur peut venir d'une tête précise
  (stride 32 en 640), pas d'un tenseur isolé : plusieurs variantes d'export n'y changent rien.
- **Vela 5.1.0 et le `RESCALE`** derrière un max-pool (SPPF) : n'est pas exécuté sur le NPU ; correctif d'export
  `--rescale-maxpool`. Toujours comparer la carte à une référence TOSA, image par image.
- **Estimations Vela** : 2 ms mesurés pour 1,99 ms estimé (classifieur 128), 43 ms pour 52,2 ms (détecteur 320), 104 ms pour
  101,2 ms (détecteur 512) : la règle « les mesures Alif valent environ 2 fois Vela » ne s'est pas vérifiée sur nos modèles.

### Carte, J-Link, flash
- **Un seul port série** : avec les cavaliers J15 par défaut, c'est l'UART du Secure Enclave (55 000 bauds) ; la console
  applicative est sur UART2 à 115 200 bauds. Lire les compteurs par J-Link plutôt que déplacer les cavaliers.
- **La J-Link ne voit les cœurs que si `PD_DBSS` reste alimenté** (le profil d'exécution du SDK le coupe).
- **Les mesures lues après coup** : le HAL laisse la caméra ré-écrire son tampon dès le retour de `get_image_data` ; lire une
  trame brute par la J-Link après coup ne vaut rien. Selon l'endroit où l'on arrête le cœur, le premier arrêt tombe sur
  l'un ou l'autre point de la boucle (double tampon) : caler la phase des scripts de mesure.
- **Une série de mesures dans une seule commande verrouillée** : le verrou se relâche entre deux commandes ; un reflash au
  milieu de la série d'un autre a invalidé des mesures.

### Mémoire partagée et bi-cœur
- **Zone NOLOAD** : ni copiée ni mise à zéro au démarrage ; toute valeur non initialisée explicitement est aléatoire (premier
  relevé incohérent). Les valeurs absolues de `he_boot` et `he_stale` sont aléatoires : seuls les écarts comptent.
- **Cache du HE** : lecture de `magic` et `done_seq` en cache et écriture en write-back : un reset du HE seul reprenait
  l'ancien `magic` et fabriquait des demandes fantômes. Solution : `boot_id` sur sa propre ligne de cache, renouvelé en dernier.
- **Contention SRAM1** : les arènes TFLM du HP et du HE ne doivent pas partager le même bloc ; le NPU du HP ralentit d'environ 16 %
  pendant la classification du HE sinon (121,5 contre 105 ms, v6.7).
- **Les gains posés dans un audit ne se retrouvent pas toujours** : recadrage −9,4 ms réels contre −17 posés ; recadrage sous le
  NPU −10,7 contre ≤ 14 ; arène du HE : la première explication (travail HP sous le NPU) était fausse, la cause réelle était
  la contention de la SRAM1.

### Méthode
- **Un « 58/58 » annoncé n'est pas un « 58/58 » mesuré** : contrôler chaque image de firmware par le rejeu et l'empreinte.
- **Références différentes, chiffres différents** : toujours indiquer le jeu, le classifieur, le miroir, le vote ; deux
  « chaîne 416 » à 79,9 % et 77,82 % viennent de deux configurations.
- **Le rejet du fond dépend du domaine** : réglé sur des fonds américains, il se comporte différemment (19 % d'animaux perdus
  avec `fond11` à −16 sur WSU).

---

## 8. Points où les sources se contredisent

Tous résolus dans le texte ci-dessus, sauf ceux marqués « non résolu ».

1. **Chaîne 416 : 79,9 % ou 77,82 %** : deux configurations différentes sur les mêmes 586 images (classifieur du 12-09 avec
   miroir et vote, contre classifieur régénéré sans vote). Résolu.
2. **Top-1 de l'élève : 83,8 % ou 81,53 %** : le premier vient de l'export du 2026-12-09 (sans journal JSON), le second de
   sa régénération le 12-16. Le gain de `terrain03` se chiffre à +3,06 points à conditions égales. Origine de l'écart :
   non résolue.
3. **« Animal retrouvé » en 416 : 92,3 % contre 91,47 %** : écart de 0,83 point non isolé (détecteur réexporté, réglages de
   vote). Non résolu. En 512, 90,1 % contre 88,91 % s'explique par le rejet du fond (7 images).
4. **Rappel 24–48 px du 512 en flottant : 64,95 %, 59,26 % ou 66,67 %** : les deux premiers viennent du même run avec des
   ventilations différentes (tailles ramenées à 416 ou natives) ; le troisième, d'une autre voie d'export dont la sortie
   brute n'a pas été conservée. Non résolu pour le troisième ; il n'est pas cité.
5. **« Les mesures Alif sur carte valent environ 2 fois Vela »** : contredit par nos mesures (+2,7 % en 512).
6. **SRAM : 8 Mo ou 13,5 Mo** : 8 Mo vus par un cœur avec le SDK ; 13,5 Mo sur la puce. Résolu. La correspondance entre
   REQ-101 à 105 et les postes du budget n'est pas écrite dans les sources : non résolu.
7. **REQ-035** : une page de faits antérieure à la v6.3 la donne « non mesurée », puis « non tenue sur la v6.1b » ; elle est
   tenue sur la v6.3 (HE) et sur la v6.4 (HP). Résolu par la date.
8. **Gain du recadrage et de la contention** : gain posé −17 ms, gain mesuré −9,4 ms ; première explication de l'écart au
   selftest (117 ms contre 105 ms) par le travail du HP, remplacée par la contention SRAM1 (v6.7). Résolu par la mesure.
9. **v6.1 « 58/58 »** : annoncé, puis démenti par le rejeu (HE fautif). Résolu.
10. **Missouri : 1 196, 1 006 ou 1 014** : 1 196 images sur disque, 1 006 évaluées, 685 boîtes + 329 vides ; 1 014 est une
    somme à ne pas faire. Résolu.
