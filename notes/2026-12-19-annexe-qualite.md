# Annexe « Qualité » : plan d'une version à environ 1 image par seconde

Cycle 101, agent 03, 2026-12-19. Pas de carte ni de code embarqué dans ce cycle. Seules mesures nouvelles : des
évaluations courtes en flottant sur PC et un passage de Vela.

**But.** Faire une démonstration annexe qui accepte environ 1 img/s (REQ-006 : au moins 1 img/s ; REQ-003 : au plus
1 000 ms de latence) et qui dépense ce temps en précision. Le projet principal (v6.1, tour 109,6 ms) ne change pas.

**Étiquettes.** MESURÉ = sur la carte, firmware identifié · PC = ce poste (référence TOSA int8, flottant, Vela) ·
POSÉ = hypothèse ou extrapolation. Une valeur sans étiquette reprend celle de la ligne ou du tableau qui la porte.

**Jeu de mesure du détecteur.** Missouri Camera Traps, ventilé par taille d'animal à la référence 416 (option
`par_seuil_ref416`). Le jeu complet compte 1 006 images : 685 animaux annotés, dont **97 de 24 à 48 px**, et 329
images vides. Le sous-jeu de 150 images contient **les mêmes 97 petits animaux** et 49 images vides. Sur 24–48 px,
le jeu complet n'apporte donc aucune puissance statistique de plus que le sous-jeu : **un écart de 1 ou 2 boîtes
(1 à 2 points) reste dans le bruit**.

---

## 0. En bref

- **Le seul levier dont le gain est établi est le détecteur en 640.**
  - En int8 TOSA (sous-jeu de 150 images) [PC] : 24–48 px +4,1 points, rappel global +3,9 points, images vides
    signalées 10 → 6.
  - En flottant sur les 1 006 images, avec la réduction de la caméra [PC] : 24–48 px +6,2 points, rappel global
    +2,3 points.
  - Il coûte environ +100 ms de NPU [POSÉ, d'après Vela], et surtout un **nouveau plan mémoire** : l'arène de
    3 456 Kio ne tient que dans SRAM0.
- **La détection en miroir (TTA)**, mesurée dans ce cycle [PC], gagne 0 à 2 boîtes sur 97 avec la fusion
  « moyenne » pour une passe NPU de plus. Avec la fusion « union », elle gagne 4 boîtes en 512 mais signale 5 images
  vides de plus. Le gain reste dans le bruit : c'est un levier de dernier rang.
- **Classification** : aucun levier n'a de gain prouvé.
  - L'imagette en 160 gagne +3,5 points sur iNat mais perd −5,5 points de nuit en int8 [PC].
  - MobileNetV2-0.75 n'a jamais été entraîné (pas de poids pré-entraînés dans timm).
- **Configuration visée** : détecteur 640, arène dans SRAM0, classifieur `fond12` en 128 avec miroir et vote
  (inchangé), sans TTA tant que l'étape E4 n'a pas conclu.
  - Tour estimé à environ 255 ms [POSÉ], soit 3,9 img/s : très en deçà du budget. Les preuves actuelles ne
    justifient pas de dépenser plus de temps.
  - Le budget restant (environ 600 ms) est réservé aux étapes E4 et E5, qui ne s'adoptent qu'à leur critère.
- **Sous-produit** : en flottant, le 544 rejoint le 640 sur 24–48 px (67 boîtes sur 97 dans les deux cas, réduction
  caméra), pour environ +10 ms de NPU [POSÉ].
  - Son arène serait d'environ 2 029 Kio [POSÉ], contre 2 048 Kio disponibles en SRAM1 côté HP : à la limite.
  - Il signale en revanche 6 images vides de plus que le 512. C'est un repli possible pour l'annexe, et une piste à
    examiner pour le projet principal (décision de l'orchestrateur).

---

## 1. Bilan du budget de 1 000 ms

### 1.1 Temps

Le cœur HP et le cœur HE travaillent en pipeline (T8) : le tour vaut le temps du HP tant que le HE est plus court
que lui. La latence de bout en bout (`e2e_us`) vaut à peu près le tour plus le temps du HE (mesure de référence :
`e2e` 320 ms pour un tour de 216 ms et un HE de 88 ms).

| Poste | v6.1, 512 (référence) | Qualité, 640 sans TTA | Qualité, 640 + TTA miroir |
|---|---|---|---|
| Capture et redimensionnement | 34 ms (MESURÉ, v3), caché sous le NPU par le double tampon | ≈ 47 ms (POSÉ : redimensionnement ×1,4), **non caché** (double tampon retiré, §1.2) | ≈ 47 ms (POSÉ) |
| Prétraitement (codes int8) | 3 ms (MESURÉ, v4) | ≈ 5 ms (POSÉ, ×1,56 pixels) | ≈ 10 ms (POSÉ, vue + miroir) |
| Détecteur (NPU) | 105 ms (MESURÉ, v6) ; Vela 101,24 ms | ≈ 200 ms (POSÉ : Vela 195,2 ms [PC] × 1,027, rapport carte/Vela du 512) | ≈ 400 ms (POSÉ) |
| Décodage, NMS, fusion | 0,5 ms (MESURÉ) | ≈ 0,8 ms (POSÉ) | ≈ 2 ms (POSÉ) |
| Affichage | 17 ms, sous le NPU (MESURÉ, v5) | sous le NPU, 0 ms (POSÉ, crochet v5 conservé) | 0 ms (POSÉ) |
| Recadrage HP, 5 animaux | 23,9 ms (MESURÉ) | ≈ 24 ms (POSÉ) | ≈ 24 ms (POSÉ) |
| **Tour HP**, scène vide / 5 animaux | **109,6 ms** (MESURÉ) / non mesuré en v6.1 | **≈ 255 / 280 ms** (POSÉ) | **≈ 460 / 485 ms** (POSÉ) |
| HE : 5 imagettes, miroir, `fond12` 128 | 86,65 ms (MESURÉ, rejeu v6.1) ; 82,85 ms avec la conversion Helium (MESURÉ, cycle 99) | idem | idem ; ≈ 130 ms en 160 (POSÉ, §2.2) |
| **Latence, 5 animaux** | 320 / 331 ms (MESURÉ, v1 512) | **≈ 370 ms** (POSÉ) | **≈ 570 à 620 ms** (POSÉ) |
| Marge sur 1 000 ms (5 animaux) | – | ≈ 630 ms (POSÉ) | ≈ 380 ms (POSÉ) |

Le rapport carte/Vela de 1,027 a été mesuré avec l'arène en SRAM1. **Avec l'arène en SRAM0, il n'a jamais été
mesuré** : c'est l'objet de l'étape E0.

### 1.2 Mémoire

**État de v6.1** [MESURÉ : sections relevées par `arm-none-eabi-readelf -S` dans les `.axf` de
`artifacts/firmware/bicoeur-512-fond12-v6.1-robustesse-2026-12-19/`] :

| Bloc | Taille | Occupation en v6.1 | Libre |
|---|---|---|---|
| SRAM0 (`0x02000000`) | 4 096 Kio | HP `.bss.sram0` 3 397 824 o : trame caméra 1 843 200, RVB 512² 786 432, LCD 768 000 ; zone partagée HP/HE à `0x02340000`, 492 192 o | ≈ 293 Kio en haut, 10 Kio au milieu |
| SRAM1 (`0x08000000`) | 2 560 Kio | arène HP 2 Mio (occupée 1 840 800 o) ; arène HE `0x08200000`, 512 Kio | 0 |
| DTCM HP | 1 024 Kio | tampon RVB B 786 432 o (double tampon), tas, pile | ≈ 96 Kio |
| SRAM6–9 | 5 376 Kio | rien | tout ; plus grand bloc contigu : **SRAM8, 2 Mio** (`0x63200000`) ou SRAM6A+6B, 2 Mio |
| MRAM (jusqu'à `0x80475C28`, `carte.py`) | 4,46 Mio | HP `0x80008000`, 2 030 528 o ; HE `0x80300000`, 837 920 o | HE : place jusqu'à 1 495 Kio depuis `0x80300000` |

**Besoins du 640** [PC] :

- arène de 3 456,25 Kio (3 539 200 o), **d'un seul tenant**. `--optimise Size` donne la même valeur (3 456,25 Kio,
  195,15 ms ; `exports/npu/exp-qualite-2026-12-19-vela640/`) : le pic est incompressible par Vela.
- RVB 640² : 1 228 800 o. Trame caméra 1 843 200 o et LCD 768 000 o, inchangés.

**Constat du cycle 57** [PC, édition de liens] : sur le plan actuel, SRAM0 déborde de 432 320 o et SRAM1 de
1 458 176 o. Aucun bloc de SRAM6–9 ne contient l'arène : 2 Mio au plus d'un seul tenant, et SRAM7 (`0x63000000`,
512 Kio) n'est pas contigu à SRAM8.

**Plan mémoire A (recommandé)** : l'arène dans SRAM0, seule zone rapide de plus de 3,4 Mio d'un seul tenant.

| Bloc | Contenu | Occupé / taille |
|---|---|---|
| SRAM0 | arène HP 640 à `0x02000000` (3 539 200 o, jusqu'à `0x02360100`) ; zone partagée déplacée à `0x02361000` (492 192 o) | ≈ 4 031 392 / 4 194 304 o (reste ≈ 155 Kio) |
| SRAM1, partie HP | RVB 640² (1 228 800 o) et LCD (768 000 o) | 1 996 800 / 2 097 152 o (reste 98 Kio) |
| SRAM1, partie HE | arène HE, inchangée (`0x08200000`, 512 Kio) | inchangé |
| SRAM8 (lente) | trame caméra brute, 1 843 200 o : écrite par le DMA de la caméra, lue une fois par le redimensionnement | 1 843 200 / 2 097 152 o |
| DTCM HP | libérée : `-DDUAL_DOUBLE_TAMPON=OFF`, car un second RVB 640² (1,17 Mio) ne tient pas dans la DTCM | – |

Ce que coûte ce plan :

- **Les deux images changent d'édition de liens**, car la zone partagée change d'adresse (`dual_shared.ld`). Le
  modèle du HE ne change pas.
- Il faut un tampon caméra placé hors de SRAM0, sans modifier le SDK. C'est la méthode déjà utilisée pour le tampon
  B : un tampon à nous, passé à `hal_camera_set_buffer()`, avec `SRAM8_MASK` et une entrée de MPU par
  `cpp/extended_sram/`.
- Le redimensionnement lit la trame brute en SRAM8 : de 188 Mo/s en lecture, soit environ 3,6 fois moins que
  SRAM1 vue du CPU [MESURÉ, `cpp/sram_probe/README.md`]. Cela ajoute environ 5 à 10 ms [POSÉ].
- Les 98 Kio de marge en SRAM1 et les 155 Kio en SRAM0 sont minces. Une arène de 640 plus grosse après un
  réexport rendrait le plan caduc.

**Plan mémoire B (repli)** : arène en SRAM8 et Vela en `Dedicated_Sram`. **Il ne marche pas pour le 640** : l'arène
dépasse les 2 Mio de SRAM8. Il ne vaudrait que pour le 544, si le débit NPU vers SRAM6–9 était bon (mesure E0).

**Inconnues qui décident** :

1. Le débit du NPU vers SRAM0 comparé à SRAM1. Les deux sont rapides vus du CPU ; vu du NPU, rien n'est mesuré.
2. Le débit du NPU vers SRAM8. `ensemble_vela.ini` la modélise à 0,200 de l'horloge, avec 53 cycles de latence,
   contre 0,889 et 5 cycles pour SRAM0 et SRAM1 [hypothèse d'Alif].
3. La consommation statique de SRAM8 (REQ-034, non mesurée).

---

## 2. Leviers, classés par gain

### 2.1 Détection

Rappel global, rappel 24–48 px et images vides signalées, au seuil 0,25 sauf mention contraire. « Caméra » désigne
la réduction du pilote de la carte (`--camera` : bilinéaire sans filtre, depuis 720 px, RGB565). « Pillow » désigne
la réduction filtrée utilisée jusqu'ici sur PC.

| Rang | Levier | Gain mesuré | Coût | Mémoire | Risque | Verdict |
|---|---|---|---|---|---|---|
| 1 | **Détecteur 640** | int8 TOSA, sous-jeu 150 [PC] : 24–48 62,9 → 67,0 % (+4,1), global 62,5 → 66,4 %, vides 10 → 6 sur 49. Flottant 1 006, caméra [PC, ce cycle] : 24–48 61 → 67 sur 97 (+6,2), global 566 → 582 sur 685 (+2,3), vides 76 → 75 sur 329. Flottant 1 006, Pillow [PC] : +5,2 / +2,8 points, vides 84 → 82 | NPU +95 ms environ (POSÉ) ; capture +13 ms (POSÉ) | arène 3 456 Kio d'un seul tenant : plan A | débit NPU vers SRAM0 inconnu ; marges minces ; deux images à refaire | **à faire** (E0 à E3) |
| 2 | Seuil 0,15 et rejet `fond12` | 640 flottant, sous-jeu 150 [PC] : 24–48 68 → 71, vides 8 → 14 **avant rejet**. Le rejet `fond12` (m = −8) retire 67 à 79 % des images vides signalées (Missouri 229 : 52 → 17 ; WSU : 29 → 6) et perd 1,3 à 6 % des animaux [PC] | 0 ms sur le HP ; +1 à 2 imagettes pour le HE | aucune | interaction 640 × seuil × rejet non mesurée | **à mesurer** (E2) |
| 3 | Détecteur 544 (repli) | flottant 1 006, caméra [PC, ce cycle] : 24–48 67 (+6,2), global 577 (+1,6), **vides 82 (+6)** ; Pillow : 66, 577, 74 | NPU ≈ 114 ms (POSÉ : Vela 512 × (544/512)² × 1,03) | arène ≈ 2 029 Kio (POSÉ, proportionnelle aux pixels) pour 2 048 Kio en SRAM1 HP | aucun export ni int8 ; arène à la limite ; plus de fausses alarmes | **repli** si E0 ou E3 échoue |
| 4 | TTA miroir, fusion « moyenne » | flottant, sous-jeu 150 [PC, ce cycle]. Au seuil 0,25 : 512 63 → 63 (vides 10 → 9) ; 640 68 → 69 (8 → 7). Au seuil 0,15 : 512 68 → 69 (15 → 12) ; 640 71 → 73 (14 → 12). Avec la réduction caméra, 640 : 67 → 67 au seuil 0,25, 69 → 68 au seuil 0,15 | une passe NPU de plus, ≈ +200 ms (POSÉ), plus un prétraitement miroir | la vue miroir réutilise l'arène | gain de −1 à +2 boîtes sur 97, dans le bruit ; décodeur C++ à modifier (parité `make check-decoder`) | **dernier rang** (E4) |
| 5 | TTA miroir, fusion « union » | 512 : 63 → 67, mais vides 10 → 15 ; 640 : 68 → 69, vides 8 → 10 [PC] | idem | idem | fausses alarmes ×1,5 | écartée |
| 6 | Prétraitement filtré au lieu du bilinéaire du SDK | écart Pillow − caméra, flottant 1 006 [PC, ce cycle] : 512 +2 boîtes sur 24–48 et +4 en global ; 640 +1 et +7 ; mais vides +8 et +7 | ≈ +10 à 20 ms (POSÉ, filtre boîte en Helium) | aucune | perd l'identité à l'octet avec la voie actuelle (référence TOSA à refaire) ; fausses alarmes en hausse | **écartée** : borne haute ≤ 1 point global, payée en fausses alarmes |
| – | Tuiles 2×2 et 2×512, deux passes, 768 et 1024, 16:9, filtres des images sombres | voir PISTES 12, 27, 28, 29, 32 [PC] | – | – | – | abandonnés, non rouverts |

Comparaison des tailles intermédiaires, en flottant sur le sous-jeu 150 avec la réduction caméra, au seuil 0,25
[PC, ce cycle] (24–48 px sur 97 boîtes ; vides sur 49 images) :

| Taille | 512 | 544 | 576 | 608 | 640 |
|---|---|---|---|---|---|
| 24–48 px | 61 | 67 | 65 | 64 | 67 |
| Vides | 8 | 11 | 9 | 9 | 6 |

La courbe n'est pas monotone : entre 544 et 640, les écarts restent dans le bruit, sauf sur les fausses alarmes, où
le 640 est le meilleur partout.

### 2.2 Classification

Toutes les valeurs de top-1 sont en int8, sauf mention contraire. Référence : `terrain03` en 128 (base de
`fond12`) : iNat jour 83,1 %, Missouri nuit 64,2 %, Missouri jour 82,2 % (45 imagettes) [PC,
`artifacts/nuit_jour/terrain03-kl40.json`]. `fond12` avec miroir : 85,0 % sur le test [PC].

| Rang | Levier | Gain mesuré | Coût HE (5 imagettes, miroir) | Mémoire | Risque | Verdict |
|---|---|---|---|---|---|---|
| 1 | Vote sur plusieurs images (déjà adopté) | 72,2 → 75,5 % d'espèces justes [PC] | 0 | 0 | à 1 img/s, chaque passage d'animal donne moins d'images (POSÉ) ; les rafales des pièges photo sont du même ordre (≈ 1 img/s), donc la mesure PC est représentative | **garder** ; vérifier la marge sur les séquences (E5) |
| 2 | Imagette en 160 (MobileNetV2-0.5) | iNat 83,1 → 86,6 % (+3,5) ; **Missouri nuit 64,2 → 58,7 % (−5,5)**, jour 82,2 → 75,6 % (−6,7, 45 imagettes) ; en flottant, nuit 63,2 → 63,7 % [PC, `artifacts/nuit_jour/clsgros-050-160-kl40.json`] | ≈ 130 ms (POSÉ : Vela HE 9,3 ms contre 6,1 ms en 128, prétraitement ×1,56) | arène 402 Kio sur 512 ; MRAM 691 Kio : tient | perte de nuit due à l'int8 ; pas de version avec la classe « fond » en 160 | **à refaire** avec la recette `fond12` et une calibration de nuit (E5) |
| 3 | MobileNetV2-0.75 en 128 | aucun top-1 : entraînement en échec (pas de poids pré-entraînés dans timm) | Vela HE 10,53 ms par inférence [PC] ; ≈ 140 ms (POSÉ) | arène 484 Kio sur 512 ; MRAM 1 428 Kio : **l'image HE (≈ 1 583 Kio avec le code) dépasse les 1 495 Kio disponibles depuis `0x80300000`** ; passer le HE à `0x80200000` (l'image HP finit à `0x801F7BC0`) | aucune preuve de gain ; entraînement depuis zéro | **non prioritaire** |
| 4 | MobileNetV2-1.0 en 224 | aucun top-1 sur nos espèces | ≈ 36 à 48 ms par inférence (POSÉ : Vela HP 12,1 ms × 3 à 4, rapport HE/HP), soit ≈ 400 à 500 ms (POSÉ) | arène 1,44 Mio, bien au-delà des 512 Kio du HE ; MRAM ≈ 2,0 à 2,4 Mio (POSÉ) | plan mémoire HE complet à refaire ; HE plus lent que le HP, d'où des `hp_stalls` | **écarté** |
| – | Miroir de l'imagette (déjà adopté) | +0,9 point de top-1 [PC] | compris | – | – | garder |

---

## 3. Plan en étapes

Chaque étape se mesure d'abord sur PC, puis sur la carte. Les étapes sont délégables séparément.

| Étape | Agent | Quoi | Mesure | Continuer si | Arrêter si |
|---|---|---|---|---|---|
| **E0** (carte, court) | 02 ou 03 | Banc de débit du NPU selon la mémoire. Image HP seule, détecteur 320 (arène 722 592 o, `cpp/detector_runner/`), l'arène placée par section dans SRAM1 (référence 31,2 ms, MESURÉ), puis SRAM0 (RVB 320² au lieu de 512² pour faire la place), puis SRAM8 (avec `cpp/extended_sram/`) | `npu_ms`, 40 lectures J-Link ; `mesures.py` (MESURÉ) | SRAM0 ≤ 1,05 × SRAM1 : plan A | SRAM0 > 1,3 × SRAM1 : 640 abandonné, repli sur le 544 (en SRAM1) ; SRAM8 ≤ 1,5 × SRAM1 : le plan B redevient possible pour le 544 |
| **E1** (PC, long, en tâche de fond) | 03 | Int8 TOSA 640 contre 512 sur les 1 006 images, réduction caméra, seuils 0,25 et 0,15. En parallèle, export 544 et Vela (arène réelle) | rappel global, 24–48 px, vides ; arène 544 | 640 : ≥ +3 points sur 24–48 et ≥ +1,5 point en global, vides ≤ celles du 512 | gain int8 sur 24–48 < +2 points (2 boîtes) : le 640 ne vaut pas le plan mémoire |
| **E2** (PC) | 04 | Chaîne 640 avec `fond12` m = −8, aux seuils 0,25 et 0,15 (`eval_chaine_rejet.py`, `eval_vides_rejet.py`, banc 586, Missouri 229, WSU) | vides après rejet ; animaux perdus ; chaîne sur le banc 586 | seuil 0,15 : vides après rejet ≤ celles du 512 au seuil 0,25 (Missouri 17/229), et 24–48 px ≥ 640 au seuil 0,25 | sinon, garder le seuil 0,25 |
| **E3** (code, puis carte) | 02 (liens) et 03 (export) | Image « Qualité » : `-DDUAL_DETECTOR=640 -DDUAL_DOUBLE_TAMPON=OFF`, plan mémoire A (arène SRAM0, zone partagée à `0x02361000` dans les deux images, RVB et LCD en SRAM1, trame caméra en SRAM8) ; nouvelle référence de rejeu TOSA 640 | `dual_mem_check.py` ; `lire_dual.py --n 40` ; rejeu de 48 images ; `e2e_us` avec 0 et 5 animaux | `npu_ms` ≤ 230 ms, tour ≤ 350 ms, `hp_stalls` = `hp_dropped` = 0, rejeu identique à la référence TOSA 640 | édition de liens impossible ou `npu_ms` > 300 ms : repli sur le 544 |
| **E4** (PC, puis C++) | 03 | TTA miroir, fusion « moyenne », en int8 TOSA sur 640 (`eval_camera_traps.py --tta-miroir moyenne`, ajouté dans ce cycle), puis décodeur C++ et parité `make check-decoder` | 24–48 px, global, vides | int8 sur 1 006 images : ≥ +3 boîtes sur 24–48 **et** vides ≤ sans TTA | gain ≤ 2 boîtes : arrêt (c'est le résultat flottant actuel) |
| **E5** (PC, GPU) | 04 | Classifieur 160 avec la recette `fond12` (classe fond, négatifs WSU) et une calibration int8 qui inclut des images de nuit ; puis vérification du vote à 1 img/s (`eval_vote.py`, marge 8) | top-1 int8 sur iNat, Missouri nuit et jour ; rejet du fond (vides WSU, cervidés perdus) | iNat ≥ +2 points, **nuit ≥ 64,2 %**, rejet du fond au moins aussi bon que `fond12` | perte de nuit persistante : rester sur `fond12` en 128 |
| **E6** (carte) | 02 | Mesure finale de la configuration retenue | tour, `e2e_us` avec 0 et 5 animaux, rejeu de 48 images, `mesures.py` (MESURÉ) | REQ-003 et REQ-006 tenues | – |

Les étapes E0 et E1 se lancent en parallèle : E0 tranche la faisabilité, E1 le gain. E3 ne commence que si les deux
passent. E4 et E5 sont indépendantes et facultatives.

### E0 — commandes prêtes (cycle 102, images construites sans la carte)

**Images** [PC, construites, non flashées] : `cpp/detector_runner/`, détecteur 320 (`exports/npu/orch-01-2026-12-19-rapide-sq320-hp-c64`,
sources dans `exports/npu/qualite-e0-2026-12-19-sq320-generated`, estimation Vela 31,37 ms), arène réservée **1 Mio
(`-DDETECTOR_ARENA=0x00100000`)** dans les trois, pour 722 592 o occupés. Seule la section `.bss.NoInit.activation_buf_sram`
du SDK bouge : option CMake `DETECTOR_ARENA_BANK=sram1|sram0|sram8` (`arene_sram.ld`, `arene_sram8.ld` avec
`INSERT BEFORE .bss.sram0` ; SDK intact). Pour SRAM8, `main.cpp` appelle `extended_sram::power_on(PD_DBSS_MASK)` et
`map_in_mpu()` avant l'arène. Dossier : `artifacts/firmware/qualite-e0-banc-debit-2026-12-19/` (`.mram.bin` et `.axf`).

| Image | Adresse de l'arène (`readelf -S`, `nm`) | Taille | sha256 (16 premiers) |
|---|---|---|---|
| `e0_sram1` (référence) | SRAM1 `0x08000000`, 0x100000 | 1 942 320 o | `2ae94c1807513bd7` |
| `e0_sram0` | SRAM0 `0x02000000`, 0x100000 (`.bss.sram0` repoussé à `0x02100000`, fin 0x023C88C0 < 0x02400000) | 1 942 320 o | `8f1f37178bf403ef` |
| `e0_sram8` | SRAM8 `0x63200000`, 0x100000 | 1 942 864 o | `de3fb53351c37aa6` |

Reconstruction : `source scripts/board/env.sh && for b in sram1 sram0 sram8; do cmake -S cpp/detector_runner -B build/e0_$b -G Ninja -DALIF_SUBSYSTEM=HP -DTARGET_BOARD=AppKit-e7 -DALIF_CAMERA_MODULE=MT9M114 -DMODEL_DIR=$PWD/exports/npu/qualite-e0-2026-12-19-sq320-generated -DDETECTOR_ARENA=0x00100000 -DDETECTOR_ARENA_BANK=$b -DALIF_SDK=$PWD/external/organisateur/alif_aidge_sdk && cmake --build build/e0_$b -j8; done`

**Sur la carte** (à lancer par l'agent qui tient la carte ; les trois images sont HP seul ; sauver d'abord l'état de départ) :

```
source scripts/board/env.sh
python scripts/board/carte.py statut        # noter les images de départ (copie : build/depart_carte/, cf. cycle 94)
D=artifacts/firmware/qualite-e0-banc-debit-2026-12-19
for b in sram1 sram0 sram8; do
  python scripts/board/carte.py flasher --attendre 900 --hp $D/e0_$b.mram.bin --note "orch/03 E0 banc de débit NPU $b"
  sleep 20
  python scripts/board/lire_banc_e0.py --axf $D/e0_$b.axf --n 40 --pause-ms 400 --sortie artifacts/res/qualite-e0-$b.json
done
# remettre ensuite HP v6.1 (8b5d0e8e…) et HE (a30ece31…) de artifacts/firmware/bicoeur-512-fond12-v6.1-robustesse-2026-12-19/
```

Attendus : `npu_ms` ≈ 31 (sram1), `arena_used` 722 592 ; la console de l'image sram8 affiche « SRAM8 : power_on 0x0, MPU n ». Verdict : rapport
`npu_ms(sram0)/npu_ms(sram1)` ≤ 1,05 plan A ; > 1,3 abandon du 640 ; `sram8/sram1` ≤ 1,5 plan B possible. Enregistrement (MESURÉ, une ligne
par image) : `python scripts/bench/mesures.py ajouter --sujet qualite-e0-debit-npu --etiquette MESURÉ --titre "Banc E0, détecteur 320, arène SRAM<n>" --m npu_ms=<moyenne> --m arena_used=722592 --m image_sha=<sha> --commande "<la ligne lire_banc_e0.py>"`.
Note : `lire_banc_e0.py` et le flash des trois images n'ont pas été essayés (carte non touchée) ; le .axf et les symboles, si.

### E0 — résultats sur la carte (cycle 103, MESURÉ)

Détecteur 320 (arène 1 Mio, 722 592 o occupés), 40 lectures J-Link par image (`lire_banc_e0.py`, 40 images distinctes) ; `npu_ms` constant sur les 40 lectures. `lire_banc_e0.py` ne relève pas le tour : seul `npu_ms` est mesuré.

| Banc de l'arène | Adresse | npu_ms | Rapport à SRAM1 | sha256 image |
|---|---|---|---|---|
| SRAM1 (référence) | `0x08000000` | 31 | 1,00 | `2ae94c18…` |
| SRAM0 | `0x02000000` | 31 | 1,00 | `8f1f3717…` |
| SRAM8 | `0x63200000` | 272 | 8,8 | `de3fb533…` |

- SRAM8 est bien sous tension et lisible (l'image tourne, arène occupée relue) mais le NPU y est 8,8 fois plus lent (cadence 160 MHz de SRAM6–9, cf. `cpp/sram_probe/README.md`). Le message « power_on 0x0 » n'a pas été lu (pas de console) ; la mise sous tension est établie par le résultat, pas par ce message.
- Résolution de `npu_ms` : 1 ms ; sur 31 ms, le rapport SRAM0/SRAM1 est 1,00 ± 0,03.
- **Verdict E3** : plan A (arène en SRAM0) validé, rapport ≤ 1,05. Plan B (SRAM8) abandonné : 8,8 ≫ 1,5. Le 640 (arène 3,4 Mio) ne tient que dans SRAM0 (4 Mio) sans perte de débit mesurée ; SRAM1 (2,5 Mio) est trop petit. Reste : confirmer à 3,4 Mio que la zone partagée HP/HE et les autres sections tiennent dans SRAM0 (155 Kio + zone partagée à déplacer, cf. §3). Carte remise sur la v6.1b (HP `8b5d0e8e78e55a8b`, HE `fd378a5796f99470`, relus par `carte.py statut`).

### E1 — commande unique (cycle 102)

```
cd C:/Dev/AIDGE/AIDGE-MountAIn.agents/03-resolution-et-petits-animaux && source scripts/board/env.sh && bash scripts/detector/qualite_e1.sh
```

Deux passes (640 puis 512, `exp-det640-2026-12-16` et `exp-resolution-2026-12-16-sq512`, `--camera`, seuils 0,25 0,15, 16 processus),
JSON `artifacts/res/qualite-e1-ct1006-int8-camera-{640,512}.json`, puis `scripts/detector/qualite_e1_mesures.py` : `mesures.py --etiquette PC`
(sujet `qualite-e1-int8-640-512`). Les classes de taille sont celles de la référence 416 (mêmes boîtes pour les deux). Relançable : un JSON fini
est sauté, le cache TOSA reprend le reste. Essai (16 images, 13 retenues) : 640 en 135 s, 512 en 86 s, soit pour 1 006 images environ 2,6 h + 1,7 h
d'après ce débit [POSÉ, extrapolation ; le cache de l'essai économise un peu].

**Export 544** [PC] : `exports/npu/exp-qualite-2026-12-19-sq544` (mêmes options que le 512), Vela 5.1.0 : **123,71 ms, arène 2 029,8 Kio**, tout sur NPU
(l'estimation POSÉE était 114 ms et ≈ 2 029 Kio ; l'arène tient, de justesse, dans 2 048 Kio de SRAM1 HP). Reste à mesurer en int8 : `qualite_e1.sh` ne le
traite pas ; commande : `eval_camera_traps.py --detector exports/npu/exp-qualite-2026-12-19-sq544 --camera --dataset data/datasets/camera_traps/missouri --conf 0.25 0.15 --jobs 16 --out artifacts/res/qualite-e1-ct1006-int8-camera-544.json` (≈ 2 h).

---

## 4. Configuration « Qualité » recommandée et gain attendu

**Configuration visée** :

- détecteur MDv6-YOLOv10-c en **640 × 640**, export identique à `exp-det640-2026-12-16` (SiLU en table,
  `--rescale-maxpool`, plancher 8, `--cls-range 16`) ;
- plan mémoire A, double tampon coupé, affichage sous le NPU conservé ;
- seuil 0,25 (0,15 si E2 passe) ;
- classifieur `fond12` en 128 avec miroir, rejet du fond à m = −8 et vote (inchangés) ;
- pas de TTA, sauf si E4 passe.

| | Référence (v6.1, 512) | Qualité visée | Étiquette |
|---|---|---|---|
| Rappel 24–48 px | 62,9 % (int8, sous-jeu 150) | **≈ 67 %, soit +4 points** (int8, 150) ; +6,2 points en flottant, réduction caméra, 1 006 images | PC |
| Rappel global | 62,5 % (int8, 150) ; 82,6 % (flottant, caméra, 1 006) | **+3,9 points** (int8, 150) ; +2,3 points (flottant, caméra, 1 006) | PC |
| Images vides signalées, avant rejet du fond | 10/49 (int8) | **6/49** (int8) ; 76 → 75/329 (flottant, caméra) | PC |
| Top-1 du classifieur | `fond12` : 85,0 % avec miroir | inchangé (+3,5 points sur iNat seulement si E5 passe sans perte de nuit) | PC |
| Tour / cadence | 109,6 ms / 9,1 img/s | ≈ 255 ms / ≈ 3,9 img/s | POSÉ |
| Latence avec 5 animaux | 320 à 331 ms (v1 512) | ≈ 370 ms | POSÉ |

Ce que la note laisse ouvert :

- **Le gain total attendu est celui du 640, et lui seul** : environ +4 points sur 24–48 px et sur le rappel global,
  et environ 40 % d'images vides signalées en moins, en int8 sur PC.
- La version « Qualité » n'utilisera donc pas tout le budget de 1 000 ms : environ 255 ms suffisent. Les leviers
  qui dépenseraient le reste (TTA, classifieur plus gros) n'ont pas de gain démontré.
- Les compter dans le gain serait présenter du POSÉ comme acquis. Ils restent conditionnés aux étapes E4 et E5.

---

## 5. Mesures et fichiers de ce cycle

- `scripts/detector/eval_camera_traps.py` : nouvelle option `--tta-miroir {union,moyenne}` (fonction
  `fusion_miroir`).
  - Sans l'option, le résultat est inchangé : le 512 et le 640 en flottant redonnent à l'identique 67/104,
    63/97, 10/49 et 72/104, 68/97, 8/49.
- Sorties : `artifacts/res/qualite-tta/` (`ct150-flot-gpu{512,544,576,608,640}*.json`,
  `ct1006-flot-gpu{512,544,640}[-camera].json`).
- Mesures enregistrées (PC) :
  - `artifacts/mesures/20261219-145820-qualite-tta-miroir-flottant-150.json` ;
  - `artifacts/mesures/20261219-150628-qualite-resolution-camera-1006.json`.
- Vela `--optimise Size` du 640 : `exports/npu/exp-qualite-2026-12-19-vela640/` (même arène, même temps).
- Commande type :
  `python scripts/detector/eval_camera_traps.py --pt <dépôt>/models/detector/MDV6-yolov10-c.pt --taille 640 --gpu --camera --dataset data/datasets/camera_traps/missouri --liste artifacts/res/sous_jeu_150.json --conf 0.25 0.15 --tta-miroir moyenne --no-cache --out …`
  (chemin absolu du `.pt` obligatoire depuis un worktree).

## E2 — seuil 640 après rejet

Mesure [PC] (référence TOSA, pas de carte) : détecteur `exp-det640-2026-12-16` (export de référence de
`ref_tosa_fond12_m8_640_c109.json`, int8, caméra), classifieur `fond12` avec miroir, rejet marge −8, par
`scripts/detector/seuil_et_rejet.py --seuils 0.25 0.15 0.10 --ct-cache … --rejeu-cache …` (options ajoutées, défaut
inchangé). Le détecteur n'a pas été relancé sur Missouri (cache de 03 : 550/570/581 avant rejet, identiques) ; seul le
classifieur est ajouté, un seuil par commande (`eval_camera_traps` ne classe qu'au premier seuil d'une liste).
Résultats : `artifacts/res/seuil-rejet640.json`, entrées `seuil-rejet640-ct1006-{s}.json`, `seuil-rejet640-rejeu-{s}.json`.

| Après rejet fond12 (m = −8) | 512 à 0,25 (réf.) | 640 à 0,25 | 640 à 0,15 | 640 à 0,10 |
|---|---|---|---|---|
| Missouri, animaux retrouvés | 433/685 | 438/685 | 447/685 | 452/685 |
| Missouri, 24–48 px | 40/97 | 40/97 | 42/97 | 43/97 |
| Missouri, vides signalées | 28/329 | 20/329 | 27/329 | 34/329 |
| Rejeu 48, animal retrouvé | 0,8750 | 0,7917 | 0,8333 | 0,8542 |
| Rejeu 48, chaîne | 0,8125 | 0,7292 | 0,7708 | 0,7917 |
| Rejeu 48, espèces justes perdues | 0 | 0 | 0 | 0 |
| Boîtes/image Missouri, avant rejet (= charge HE) | 0,705 | 0,660 | 0,743 | 0,816 |
| Boîtes/image Missouri, après rejet | – | 0,475 | 0,512 | 0,539 |
| Coût HE estimé (≈ 16,5 ms/boîte, v6.2 : 82,7 ms pour 5) | ≈ 11,6 ms | ≈ 10,9 ms | ≈ 12,3 ms | ≈ 13,5 ms |

Avant rejet (cache de 03) : 550/66/67, 570/69/91, 581/71/112. Pire cas inchangé : 5 boîtes (REQ-012). Rejeu 48
(0,25 / 0,15 / 0,10) : 1,125 / 1,208 / 1,25 boîtes par image avant rejet (jeu plein d'animaux, non représentatif du terrain).

**Constats.**
- Le rejet efface presque tout le gain de résolution du 640 : sur 24–48 px, 66/97 avant rejet devient 40/97 à 0,25
  (comme le 512). Le classifieur, hors domaine sur Missouri, écarte surtout les boîtes de petits animaux.
- Après rejet, le 640 à 0,25 ne gagne que 5 animaux sur 685 (+0,7 point) et 0 sur 24–48 px face au 512 à 0,25.
  Il gagne 8 images vides en moins sur 329. Mais sur le rejeu 48, il fait **moins bien** (chaîne 0,7292 contre 0,8125).
- Le seuil bas paie un peu : 0,10 donne +14 animaux et +3 en 24–48 px face au 512 à 0,25, pour 6 vides signalées de
  plus ; la chaîne du rejeu remonte à 0,7917, toujours sous le 512 (0,8125). Le 512 à 0,15 (434/685, 41/97, 38/329,
  chaîne 0,8333) fait mieux que le 640 à 0,10 sur le rejeu.
- Le rejeu 48 compte peu d'images (1 image = 2,1 points) ; Missouri a des séquences corrélées : les écarts de 5 à 14
  animaux sont dans le bruit.

**Recommandation.** Le 640 ne bat pas le 512 après rejet : +0,7 à +2 points d'animaux sur Missouri, aucun gain net
sur 24–48 px (40 → 43), et une chaîne du rejeu plus faible, pour environ +95 ms de NPU (POSÉ), une arène de 3,4 Mio
et la perte du double tampon. Si le 640 est tout de même retenu pour d'autres raisons, prendre **0,10** (meilleur
rappel, chaîne 0,7917, coût HE +2 ms) ; sinon rester en 512 et, au besoin, passer à 0,15 (note
`2026-12-19-seuil-et-rejet.md`).
