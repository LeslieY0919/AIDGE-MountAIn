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

### E3 — build prêt (cycle 105, branche `exp/qualite-640`, PC seulement, carte non touchée)

**Images** [PC, construites, non flashées] : `artifacts/firmware/qualite-640-fond12-e3-2026-12-19/` (`.mram.bin` et `.axf`).

| Image | sha256 (16 premiers) | Taille | MRAM |
|---|---|---|---|
| HP 640 | `aff1a509dac03ece` | 2 109 312 o | `0x80008000` à `0x8020B400`, sous la limite `0x80300000` (reste ≈ 0,87 Mio) : le HE n'a pas à bouger |
| HE 640 | `eceda99331ff06d5` | 838 064 o | `0x80300000`, inchangé |

Le HE 640 a **son propre sha** : le modèle et la taille sont ceux du HE v6.1b (`fd378a57…`, 838 064 o), seule l'adresse de la zone partagée change. **Sans option, le build redonne à l'octet** le HP `8b5d0e8e78e55a8b` (2 030 528 o) et le HE `fd378a5796f99470` (838 064 o) de la v6.1b (reconstruits ce cycle, `sha256sum` identiques). `dual_mem_check.py --hp … --he …` : **OK** (aucun recouvrement) ; il n'a pas eu besoin d'adaptation. `python scripts/dev/verifier.py --rapide` : vert.

**Carte mémoire** (relevée par `readelf -S`) :

| Bloc | Contenu | Adresse, taille | Occupé |
|---|---|---|---|
| SRAM0 | arène HP 640 (`.bss.arene_640`, `ACTIVATION_BUF_SZ 0x361000`) | `0x02000000`, 3 542 016 o (Vela : 3 539 200 o) | 99,9 % de l'arène |
| SRAM0 | zone partagée HP/HE (`.bss.dual_shared`, `dual_shared_640.ld`), **déplacée** dans les deux images | `0x02361000`, 492 192 o, fin `0x023D92A0` | 8 Kio libres jusqu'à `0x023E0000` ; région HE SRAM0 : `0x023E0000`, 128 Kio (vide) |
| SRAM1 (HP) | RVB 640² du HAL + LCD (`.bss.qualite_sram1`) | `0x08000000`, 2 062 528 o sur 2 097 152 | marge 34 624 o (la note avait compté 98 Kio : l'en-tête TIFF et l'alignement en prennent une partie) |
| SRAM1 (HE) | arène HE | `0x08200000`, 512 Kio | inchangé |
| SRAM8 | trame caméra brute (`.bss.qualite_sram8`, `extended_sram`) | `0x63200000`, 1 843 200 o sur 2 097 152 | |
| DTCM HP | libre de tampon B (double tampon coupé) | | |

Options CMake (HP et HE : `-DDUAL_DETECTOR=640`) : arène, scripts `cpp/pipeline_dual/qualite640.ld` et `dual_shared_640.ld`, région SRAM0 du HP raccourcie à `0x361000` et celle du HE à `0x023E0000` (`dual.cmake`), `-DDUAL_DOUBLE_TAMPON` à OFF par défaut, `extended_sram` activé et `DETECTOR_RAW_SRAM8` (`cpp/detector_runner/main.cpp` met SRAM8 sous tension et dans la MPU avant `camera_init`). Détecteur : `exp-det640-2026-12-16-generated` (export 640 de E1 : `--rescale-maxpool --silu-table`, plancher 8, `--cls-range 16`, 64 images de calibration), réutilisé, pas régénéré.

**Reconstruction** : `source scripts/board/env.sh && for c in HP HE; do l=$(echo $c | tr A-Z a-z); cmake -S cpp/pipeline_dual -B build/q640_$l -G Ninja -DTARGET_BOARD=AppKit-e7 -DALIF_CAMERA_MODULE=MT9M114 -DALIF_SDK=$PWD/external/organisateur/alif_aidge_sdk -DALIF_SUBSYSTEM=$c -DDUAL_DETECTOR=640 && cmake --build build/q640_$l -j8; done` (≈ 3 min de configuration et ≈ 10 min de compilation par image).

**Risques à lever sur la carte** (rien n'est testé) :
- Le CPI (DMA de la caméra) écrit en SRAM8 (`0x63200000`), hors de SRAM0/1 : si la trame reste noire ou l'image fige, c'est la première hypothèse. Repli : trame en SRAM0 n'est pas possible (pas de place) ; l'alternative est de raccourcir l'arène (réexport).
- `power_on(PD_DBSS_MASK)` est appelé après `board::init()` et en plus de `keep_debug` (`__wrap_SERVICES_set_run_cfg`) : à vérifier que les deux se composent (le profil d'exécution ne doit pas couper SRAM8 ensuite).
- Le redimensionnement lit la trame en SRAM8 : +5 à 10 ms [POSÉ].
- Scripts J-Link à adresse fixe : `scripts/board/jlink/magic_zero_hp.jlink` vise `0x02340000` (carte du 512) ; `g_dual` est ici à `0x02361000`. `lire_dual.py`, `replay_chain.py` et `reset_dual.py` passent par les symboles de l'`.axf` (à confirmer pour `reset_dual.py`).
- Rejeu : `replay_chain.py` écrit l'image de test « à la place de celle de la caméra » : le tampon RVB 640² n'est plus en SRAM0 ; ses symboles restent ceux de l'`.axf`.

**Commandes carte prêtes** (à lancer par l'agent qui tient la carte ; sauver d'abord l'état par `carte.py statut`) :

```
source scripts/board/env.sh
D=artifacts/firmware/qualite-640-fond12-e3-2026-12-19
python scripts/board/carte.py flasher --attendre 900 --hp $D/pipeline_dual_hp.mram.bin --he $D/pipeline_dual_he.mram.bin@0x80300000 --note "exp qualite E3, 640 + fond12"
sleep 20
python scripts/board/lire_dual.py --n 40 --axf $D/pipeline_dual_hp.axf        # tour, npu_ms, hp_stalls, hp_dropped ; 0 animal puis selftest 5 animaux (e2e_us)
python scripts/board/replay_chain.py --build build/q640_hp --axf pipeline_dual_hp.axf --reference <référence TOSA 640 + fond12>
# remise : v6.1b (HP 8b5d0e8e… + HE fd378a57…, artifacts/firmware/bicoeur-512-fond12-v6.1b-2026-12-19/, HE @0x80300000), puis carte.py statut
```

(les options exactes de `lire_dual.py` et du rejeu : `--help`, ou celles des cycles 93 à 102 dans AGENTS.md.) Attendus (annexe, E3) : `npu_ms` ≤ 230, tour ≤ 350 ms, `hp_stalls` = `hp_dropped` = 0, rejeu identique à la référence 640. Estimation Vela du détecteur : 195,15 ms.

**Référence TOSA 640 + fond12 : non produite** (la chaîne int8 TOSA coûte ≈ 21 s par image en 416 sur `_c104`, davantage en 640, et le PC est pris par E1). Commande, à lancer en tâche de fond (≈ 20 à 30 min pour 50 images, à confirmer ; la règle du rejet du fond à marge −8 s'applique ensuite comme dans `artifacts/res/ref_tosa_fond12_m8_416_c104.json`, dont la ligne `rejet` donne le format) :

```
cd C:/Dev/AIDGE/AIDGE-MountAIn.agents/03-resolution-et-petits-animaux && source scripts/board/env.sh && python scripts/npu/sdk_eval_chain.py --detector exports/npu/exp-det640-2026-12-16 --classifier exports/npu/fond12-2026-12-16-he --dataset data/datasets/inat/faune --max-per-class 5 --jobs 8 --out artifacts/res/ref_tosa_fond12_640_c105.json
```

### E3 sur v6.7 — commandes prêtes (cycle 146, PC, carte non touchée)

Base v6.7 (HP `750109f7…`, HE `316a2b34…`). Depuis la v6.7, CMake refuse `DUAL_DETECTOR=640` avec l'arène du HE en SRAM0 (recouvrement avec la zone partagée 640) : le HE se construit avec `-DDUAL_HE_ARENA_SRAM0=OFF` (arène en SRAM1 `0x08200000`, sans contention puisque l'arène du détecteur 640 est en SRAM0). Aucun code modifié ; les images E3 de la base v6.1b (`qualite-640-fond12-e3-*`) ne sont plus à flasher.

| Image | sha256 (16) | Taille | MRAM |
|---|---|---|---|
| HP 640 | `c16e9c93d60fee9e` | 2 110 352 o | `0x80008000` → `0x8020B390` (sous `0x80300000`) |
| HE 640 | `5fce89333df6bc07` | 838 992 o | `0x80300000` |
| HP 640 selftest | `579b88a341a7548d` | 3 339 184 o | `0x80008000` → `0x803373B0` |
| HE 640 selftest | `65a16dc84dffb962` | 838 992 o | `0x80370000` |

`dual_mem_check.py` OK pour les deux paires. Marges : SRAM0 arène 3 542 016 o + zone partagée jusqu'à `0x023D92A0` (24 928 o libres sous `0x023E0000`) ; SRAM1 HP 1 996 992 o sur 2 097 152 ; SRAM8 1 843 200 o sur 2 097 152. Détail : `artifacts/firmware/qualite-640-v6.7-2026-12-20/LISEZMOI.md`.

Mesure, **une seule commande** (le verrou se relâche entre deux commandes ; le script remet la v6.7 en sortie, même en cas d'échec) :

```
cd C:/Dev/AIDGE/AIDGE-MountAIn.agents/03-resolution-et-petits-animaux && source scripts/board/env.sh && python scripts/board/carte.py executer --attendre 1800 --quoi "E3 640 sur v6.7" -- bash scripts/board/e3_640.sh
```

`scripts/board/e3_640.sh` : (1) flash HP 640 + HE 640 `@0x80300000`, 20 s, `lire_dual.py --n 40` (scène vide, `artifacts/res/e3_v67_vide.json`) ; (2) flash selftest HP + HE `@0x80370000`, `lire_dual.py` (`e3_v67_selftest.json`) ; (3) reflash HP 640 + HE 640, `replay_chain.py` contre `ref_tosa_fond12_m8_640_c109.json` (`rejeu_640_v67.json`) ; (4) remise de `bicoeur-512-fond12-v6.7-arene-he-sram0-2026-12-20/`. Attendus : `npu_ms` ≤ 230, tour ≤ 350 ms, `hp_stalls` = `hp_dropped` = 0 ; référence v6.7 : tour 109,65 ms, détecteur 105 ms. Risques inchangés (trame en SRAM8 noire ou figée : voir plus haut). À enregistrer ensuite par `mesures.py ajouter --etiquette MESURÉ`.

### E3 sur v6.7 — résultats (cycle 148, [MESURÉ] sur la carte)

Images : HP 640 `c16e9c93d60fee9e`, HE 640 `5fce89333df6bc07`, selftest HP `579b88a341a7548d` + HE `65a16dc84dffb962` (`@0x80370000`). Journaux : `artifacts/res/e3_v67_vide.json`, `e3_v67_selftest.json`, `rejeu_640_v67.json` ; enregistrés sous le sujet `qualite-640`.

| | 512 (v6.7) | 640 (E3 sur v6.7) | Écart |
|---|---|---|---|
| Scène vide, tour | 109,65 ms (9,1 img/s) | **260,6 ms (3,8 img/s)** | +151 ms |
| Détecteur (NPU) | 105 ms | **208 ms** (Vela : 195,15) | +103 ms |
| Capture / prétraitement / affichage | – | 46 / 4 / 29 ms | |
| Selftest 5 animaux, tour | 118,05 ms | **286,6 ms** (3,4 img/s) | +168 ms |
| `e2e_us` moyen / max | 230,7 / 262,3 ms | **481,3 / 500,2 ms** | ≈ ×2 |
| HE (5 imagettes) / recadrage HP | 84,3 / 14,5 ms | 84,2 / 14,9 ms | inchangés |
| `hp_stalls` / `hp_dropped` | 0 / 0 | 0 / 0 | |
| Rejeu 48 : rappel / chaîne | 0,8958 / 0,8125 (512) | **0,8125 / 0,7292** | −0,083 / −0,083 |

- **Aucune trame noire ni figée** : `capture_ms` 46 à 55 ms et `g_stats` évolue, le selftest rend les 5 boîtes de `selftest.json` (boîtes identiques, toutes bouquetin). Le risque SRAM8 est levé.
- **Attendus tenus** : `npu_ms` 208 ≤ 230, tour 261 à 287 ms ≤ 350, stalls et drops à 0, REQ-003 (≤ 1 s) et REQ-006 (≥ 1 img/s) tenues.
- **Rejeu 48** : sur 48 images (2 écartées hors champ), 48/48 mêmes nombres de détections que la référence TOSA 640 (`ref_tosa_fond12_m8_640_c109.json`), mêmes images (octets identiques), 39/39 animaux retrouvés par les deux (9 par aucun), espèces identiques 35/39 ; chaîne 0,7292 contre 0,6875 pour la référence. Le rappel 0,8125 est exactement celui du 640 TOSA : la carte reproduit le PC, la perte vient du modèle int8 en 640 sur les gros plans, pas du firmware. Temps du rejeu (HP arrêté) sans valeur.
- **Incident** : le 1er rejeu a tourné sur 586 images (oubli de `--max-per-class 5`, corrigé dans `e3_640.sh`) ; le 2e a échoué sur un `WaitHalt` J-Link sans reproduction ; le rejeu a donc été relancé seul par `scripts/board/e3_640_rejeu.sh` (flash 640, pause de 30 s, rejeu, remise) et a abouti. Une remise v6.7 interrompue a été refaite : carte vérifiée sur HP `750109f7…` / HE `316a2b34…`.

**Verdict E3 : le 640 ne bat pas le 512 sur la précision du rejeu iNat (grands animaux) : −4 animaux sur 48 (0,8125 contre 0,8958), chaîne −0,083.** Son gain est ailleurs : sur les pièges photo, +3 animaux de 24–48 px (66/97 contre 63/97 à 0,25) et −14 images vides signalées sur 329 [PC, E1]. Il coûte **+103 ms de NPU, tour ×2,4 (260 ms, 3,8 img/s) et latence de bout en bout ×2,1 (481 ms)**, avec 25 Kio de marge SRAM0 et le double tampon coupé. Le 512 reste la configuration par défaut ; le 640 n'est défendable que comme mode « petits animaux lointains », au prix d'un recul sur les grands plans (cf. diagnostic int8, section précédente). **E3 clos** : faisable, mesuré, non adopté.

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

### E1 — verdict (cycle 110, [PC])

Int8 TOSA, Missouri 1 006 images, réduction caméra (`qualite_e1.sh`, enregistré : `artifacts/mesures/20261219-195319-qualite-e1-int8-640-512.json`) :

| | 512 | 640 | Écart |
|---|---|---|---|
| Animaux retrouvés, seuil 0,25 | 549/685 | 550/685 | +1 |
| 24–48 px, seuil 0,25 | 63/97 | 66/97 | +3 |
| Images vides signalées, seuil 0,25 | 81/329 | 67/329 | −14 |
| Animaux retrouvés, seuil 0,15 | 561/685 | 570/685 | +9 |
| 24–48 px, seuil 0,15 | 64/97 | 69/97 | +5 |
| Images vides signalées, seuil 0,15 | 112/329 | 91/329 | −21 |

**E1 passe** : le 640 retrouve un peu plus de petits animaux et signale moins d'images vides ; le gain global de rappel est faible à 0,25 (+1).
Mise en garde : sur les **48 images iNat** du rejeu (animaux grands, 50 à 400 px), la référence TOSA 640 retrouve **39/48 animaux (0,8125) contre 43/48 (0,8958) en 416**, chaîne complète 0,6875 contre 0,7917 ([PC], `artifacts/mesures/20261219-201125-annexe-qualite.json`). Cinq animaux sont perdus (aucune détection) : blaireau 350 px, sanglier 409 px, écureuil 74 px, marmotte 85 px, et un lièvre à IoU 0,1 ; un écureuil est gagné. Les grands animaux en gros plan sont donc le point faible du 640 : à garder en tête avant de conclure (le rejeu carte comparera au 640, pas au 416).

### E3 — commandes prêtes (cycle 110, PC, rien n'a été lancé sur la carte)

**Images** (construites, `dual_mem_check.py` OK pour les deux paires) :

| Variante | HP (sha256, taille) | HE (sha256, taille, adresse) | Dossier |
|---|---|---|---|
| 640 sans option | `aff1a509dac03ece`, 2 109 312 o | `eceda99331ff06d5`, 838 064 o, `0x80300000` | `artifacts/firmware/qualite-640-fond12-e3-2026-12-19/` |
| 640 selftest (5 animaux) | `d69f4149464cd363`, 3 338 128 o | `f69dc377d41510d4`, 838 064 o, **`0x80370000`** | `artifacts/firmware/qualite-640-fond12-e3-selftest-2026-12-19/` |

Le selftest embarque une trame 640 × 640 (1,2 Mio) dans la MRAM : le HP dépasse sa fenêtre de 0x2F8000, d'où les options CMake `DUAL_HP_MRAM_SIZE`, `DUAL_HE_MRAM_BASE`, `DUAL_HE_MRAM_SIZE` (`dual.cmake`, défauts inchangés : le 640 sans option redonne `aff1a509…` à l'octet). Il se construit par les commandes de « Reconstruction » ci-dessus, avec en plus pour le HP `-DDUAL_SELFTEST_FEED=ON -DDUAL_SELFTEST_IMAGE=$PWD/exports/npu/qualite-640-2026-12-19-selftest640/selftest_640.rgb`, et pour les deux `-DDUAL_HP_MRAM_SIZE=0x368000 -DDUAL_HE_MRAM_BASE=0x80370000 -DDUAL_HE_MRAM_SIZE=0x10F000` (dossiers `build/q640_{hp,he}_st`).

**Référence TOSA 640 + fond12, m = −8** : `artifacts/res/ref_tosa_fond12_m8_640_c109.json` (même format que les `_416_c104`, 54 boîtes, 2 rejetées ; bruts `artifacts/res/_c109/chain_640.json`). Produite par `sdk_eval_chain.py` (50 images, 14 s par image avec 8 processus) puis `scripts/board/ref_rejet_tosa.py` (nouveau : applique « c[fond] − max(c[espèces]) ≥ marge » ; sur `_c104/chain_416.json` il redonne la référence 416 à l'identique).

**Scripts J-Link à adresse fixe** : seul `magic_zero_hp.jlink` (0x02340000) en avait une ; `jlink/magic_zero_hp_640.jlink` (0x02361000) est ajouté et `reset_dual.py --memoire 640 --magic-zero` le choisit (défaut 512, inchangé). `lire_dual.py`, `replay_chain.py`, `r2_*`, `verif_*` lisent les adresses dans l'`.axf` (vérifié : `g_dual` 0x02361000, `rgb_image` 0x08000000, `raw_image` 0x63200000 dans l'`.axf` 640) : passer l'`.axf` 640.

```
source scripts/board/env.sh
python scripts/board/carte.py statut                      # noter l'état à rétablir (v6.2 demandée ; v6.3 était dessus à 19:49)
D=artifacts/firmware/qualite-640-fond12-e3-2026-12-19
S=artifacts/firmware/qualite-640-fond12-e3-selftest-2026-12-19
# 1. scène vide
python scripts/board/carte.py flasher --attendre 900 --hp $D/pipeline_dual_hp.mram.bin --he $D/pipeline_dual_he.mram.bin@0x80300000 --note "exp qualite E3, 640 + fond12"
sleep 20
python scripts/board/lire_dual.py --n 40 --pause-ms 400 --axf $D/pipeline_dual_hp.axf --sortie artifacts/res/e3_vide.json     # tour, npu_ms, capture_ms, hp_stalls/dropped
# 2. selftest 5 animaux (HE à une autre adresse !)
python scripts/board/carte.py flasher --attendre 900 --hp $S/pipeline_dual_hp.mram.bin --he $S/pipeline_dual_he.mram.bin@0x80370000 --note "exp qualite E3, 640 selftest"
sleep 20
python scripts/board/lire_dual.py --n 40 --pause-ms 400 --axf $S/pipeline_dual_hp.axf --sortie artifacts/res/e3_selftest.json  # e2e_us, rtt_us, he_classified
# 3. rejeu 48 images (firmware 640 sans option reflashé)
python scripts/board/carte.py flasher --attendre 900 --hp $D/pipeline_dual_hp.mram.bin --he $D/pipeline_dual_he.mram.bin@0x80300000 --note "exp qualite E3, rejeu 640"
python scripts/board/replay_chain.py --build $D --axf pipeline_dual_hp.axf --dataset data/datasets/inat/faune --detector exports/npu/exp-det640-2026-12-16 --classifier exports/npu/fond12-2026-12-16-he --reference artifacts/res/ref_tosa_fond12_m8_640_c109.json --out artifacts/res/rejeu_640_fond12_e3.json
# 4. retour à la référence demandée : v6.2 (HE 8d297927…) ; v6.3 si c'est elle que carte.py statut montrait
R=artifacts/firmware/bicoeur-512-fond12-v6.2-he-helium-2026-12-19
python scripts/board/carte.py flasher --attendre 900 --hp $R/pipeline_dual_hp.mram.bin --he $R/pipeline_dual_he.mram.bin@0x80300000 --note "retour v6.2"
python scripts/board/carte.py statut
```

Le selftest 640 (HE à `0x80370000`) : ne pas mélanger avec un HE à `0x80300000` (le flasher vérifie les recouvrements, mais pas la cohérence avec le lien). Attendus : `npu_ms` ≤ 230, tour ≤ 350 ms, `hp_stalls` = `hp_dropped` = 0 ; selftest : 5 boîtes d'espèces égales à `selftest.json` ; rejeu : décisions et espèces égales à la référence 640 (codes : écarts de recadrage possibles, comme en 512).

**Risque principal : trame caméra en SRAM8 (image noire ou figée)**. Le DMA du CPI écrit en `0x63200000`, mémoire à 160 MHz, sous tension par `power_on` après `board::init()`. Détection (J-Link, sans console) : (1) `lire_dual.py` : si `g_stats.capture_ms` reste ≈ 0 ou si `g_stats` ne change pas entre deux lectures, le HAL n'attend pas de trame ; (2) lire 64 octets de `raw_image` (`0x63200000`) deux fois à 1 s d'intervalle (`JLink` `mem8 0x63200000 64`) : tout à 0, ou identique, = DMA muet ou figé ; (3) relire `rgb_image` (`0x08000000`) : uniformément noir (octets du RVB à 0) alors que `raw_image` est non nul = redimensionnement en défaut ; (4) à l'écran : image noire ou immobile. Si le selftest (étape 2) est bon et la scène vide (étape 1) est noire ou figée, la faute est dans la capture SRAM8, pas dans le NPU ni la zone partagée. Autres risques : `PD_DBSS` composé avec `power_on` (voir plus haut) ; fenêtre MRAM du HP 640 sans selftest : 0x8020B400 sur 0x80300000.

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

## Perte des grands plans — diagnostic (cycle 114, PC, carte non touchée)

**Question** : la référence TOSA 640 + fond12 retrouve 39/48 animaux au rejeu (43/48 en 416 et 512). Vient-elle de l'int8 ou du modèle ?

**Réponse** : de l'int8, mais pas par saturation. Le flottant 640 retrouve 43/48 (comme le 512 ; 416 : 40/48) [PC, `artifacts/res/_c114/flot48_*.json`]. Le TOSA int8 écrase les scores forts de la tête stride 32 (grandes boîtes) : score moyen des animaux retrouvés 0,684 contre 0,857 en flottant (512 : 0,764 ; 544 : 0,838 ; 416 : 0,857 ; `result.json` des exports). Des scores flottants de 0,4 à 0,7, déjà proches du seuil 0,25, passent sous 0,25.

**Les cinq animaux perdus** (`scripts/detector/diag_grands_plans.py`, `artifacts/res/_c114/diag.json`) :

| image | côté | flottant 640 | int8 640 (score max) | verdict |
|---|---|---|---|---|
| marmotte 101953828 | 131 px | 0,677, IoU 0,913 | 0,232 | int8 |
| sanglier 114748118 | 630 px | 0,575, IoU 0,993 | 0,139 | int8 |
| lièvre 119285170 | 252 px | 0,719, IoU 0,960 | 0,39 mais mauvaise boîte (IoU 0,105 ; bonne boîte à 0,079) | int8 |
| écureuil 102985110 | 113 px | 0,444 mais boîte trop large (IoU 0,475) | 0,21 | modèle (IoU < 0,5 en flottant) |
| blaireau 162539383 | 538 px | boîte plein cadre (IoU 0,458) | 0,099 | modèle |

Logit « animal » de stride 32 sur l'ancre (flottant → int8) : 8,74 → 6,80 (marmotte), 8,30 → 6,17 (sanglier), 8,94 → 4,41 (lièvre), 9,16 → 4,91 (renard plein cadre, 640 px). En 512 et 416 les mêmes ancres changent de ±0,3 à 0,6 logit seulement (`diag_512.json`, `diag_416.json`).

**Hypothèses**
- a. *Saturation des sorties de classe* : **écartée**. Plus fort code de classe sur les neuf images de la référence sous IoU 0,5 : 54 au plus ; pleine échelle 127 (16 logits, pas 0,126). `code_int8_maximal` de l'export : `cls_p32` 79. Rien n'est aux bornes ; la perte est en amont, dans le réseau.
- b. *Saturation des boîtes (DFL), strides 16 et 32* : **écartée**. Codes de boîte aux bornes : 0 % sur 7 des 9 images, 1,6 % et 3,1 % sur deux ancres de stride 32 ; écart moyen flottant/int8 de 0,07 à 0,75 sur les 64 valeurs DFL ; quand le score passe, l'IoU de la boîte int8 est de 0,83 à 0,98 (marmotte 0,897, sanglier 0,984).
- c. *Calibration sans grand plan* : **écartée**. 14 des 64 images de calibration ont un animal ≥ 60 % du carré central (médiane 0,42 contre 0,48 pour le banc de test). Variantes exportées (`exports/npu/qualite-640-2026-12-19-*`, mêmes options que `exp-det640-2026-12-16`, seul le point indiqué change) :

| variante | rejeu 48 (retrouvés) | chaîne | score moyen int8 (flottant 0,857) |
|---|---|---|---|
| **référence** `exp-det640-2026-12-16` (MSE, 64) | 39/48 | 0,6875 | 0,684 |
| `max` (écrêtage MAX) | 40/48 | 0,7083 | 0,783 |
| `calib128` (128 images) | 40/48 | 0,7500 | 0,696 |
| `kl` | 36/48 | 0,6875 | 0,578 |
| `aa` | 33/48 | 0,6250 | 0,526 |
| `grands32` (32 des 64 images remplacées par des grands plans, `--calib-grands`) | non rejoué | – | 0,627 |
| `grands32max` | non rejoué | – | 0,538 |

**Correction d'export : aucune n'atteint 43/48.** Les variantes sont du bruit de PTQ autour de 36–40 ; aucune n'est adoptable (MAX et calib128 gagnent 1 image sur 48, dans le bruit, et rien n'est mesuré sur Missouri pour elles). Cause plausible non démontrée : l'écrêtage par tenseur d'une activation interne de la branche stride 32 ; trouver le tenseur demanderait des sondes (`--taps`), hors de cette tâche.

**Correction qui marche : abaisser le seuil de l'int8 640** (export inchangé, seule `kConfThreshold` de `model_io.hpp`, 0,25 → 0,10 à 0,15 ; les sorties TOSA sont les mêmes) [PC, `artifacts/res/_c114/chain_base_c*.json`, `ct1006-int8-640-seuils.json`] :

| seuil | rejeu 48 | chaîne | Missouri 1 006 : global | 24–48 px | vides faussement signalées, avant rejet |
|---|---|---|---|---|---|
| 0,25 (référence) | 39/48 | 0,6875 | 550/685 | 66/97 | 67/329 |
| 0,20 | 41/48 | 0,7292 | 561 | 68 | 72 |
| 0,15 | 41/48 | 0,7292 | 570 | 69 | 91 |
| 0,10 | 42/48 | 0,7500 | 581 | 71 | 112 |
| 0,05 | 44/48 | 0,7708 | – | – | – |

Pour mémoire, le 512 int8 à 0,25 : 43/48 au rejeu, Missouri 549 / 63 / 81 ; à 0,15 : 561 / 64 / 112. Le 640 à 0,10 donne donc 581 / 71 pour le même nombre d'images vides (112) que le 512 à 0,15. Le rejet `fond12` m = −8 retire ensuite 67 à 79 % de ces images vides (E2, agent 04) et ne rejette que les 2 mêmes boîtes au rejeu 48 quel que soit le seuil.

**Verdict** : critère « ≥ 43/48 » non atteint par un export ; atteint seulement à 0,05 (44/48), au prix de beaucoup d'images vides. À 0,10 : 42/48 et chaîne 0,75 (contre 0,7917 en 416), le gain 24–48 px du 640 se conserve (71/97 contre 63 pour le 512 à 0,25 et 64 à 0,15). Le 640 reste moins sûr que le 512 au rejeu 48 ; la décision de fusion se pèse sur ce compromis, et le seuil se règle sur la carte au prochain build (HP à regénérer : `kConfThreshold` entre dans l'image, sha différent).

**Modèle flottant** (point 4) : le flottant n'est pas en cause (43/48 à 0,25 comme à 0,15). Variante « 640 + seuil 0,15 » en flottant : 43/48 au rejeu ; Missouri : sous-jeu 150 en section « Leviers », rang 2 (24–48 68 → 71, vides 8 → 14 avant rejet).

**Fichiers** : `scripts/detector/diag_grands_plans.py`, `scripts/detector/rejeu48_flottant.py` (nouveaux) ; `scripts/npu/sdk_eval_detector.py` (option `--calib-grands`, défaut 0 : exports inchangés) ; sorties `artifacts/res/_c114/`, `artifacts/res/ref_tosa_fond12_m8_640_{max,calib128,kl,aa}_c114.json` ; mesures `artifacts/mesures/20261219-213236-qualite-640-{grands-plans,seuil-int8}.json`.

Commande du diagnostic : `source scripts/board/env.sh && python scripts/detector/diag_grands_plans.py --out artifacts/res/_c114/diag.json` (≈ 6 min, TOSA non mis en cache pour les nouveaux exports : 75 s par image).

### Quel tenseur comprime les scores en 640 ? — sondes (cycle 118, PC, carte non touchée)

**Verdict : suspect non trouvé.** L'hypothèse du PSA [POSÉ] n'est pas étayée, et aucun tenseur ne fait décrocher le 640 d'un coup. Aucun levier d'export n'a été essayé (voir plus bas).

**Méthode.** Exports `sdk_eval_detector.py --cls-range 16 --silu-table --rescale-maxpool --taps …` du 640 et du 512 (mêmes options que les exports de référence, 64 images de calibration), puis `scripts/detector/diag_sondes_psa.py` : flottant (onnxruntime, `sondes.onnx`) contre modèle de référence TOSA int8 déquantifié, sur la marmotte (`101953828`) et le renard plein cadre (`12882007`), deux des images perdues en 640 par l'int8. Chaque case : corrélation / erreur relative (‖écart‖/‖flottant‖) / maximum int8 ÷ maximum flottant.

| tenseur (stride 32) | marmotte 640 | renard 640 | marmotte 512 | renard 512 |
|---|---|---|---|---|
| sortie PSA + FFN (layers.10 Add_1) | 0.976 / 0.20 / 0.97 | 0.963 / 0.26 / 1.04 | 0.976 / 0.20 / 0.93 | 0.972 / 0.22 / 0.97 |
| sortie du bloc layers.10 (cv2) | 0.968 / 0.25 / 1.00 | 0.953 / 0.30 / 0.99 | 0.970 / 0.24 / 1.09 | 0.962 / 0.27 / 0.95 |
| entrée des têtes stride 32 (layers.22) | 0.979 / 0.20 / 0.92 | 0.976 / 0.22 / 0.96 | 0.981 / 0.19 / 0.71 | 0.971 / 0.24 / 0.96 |
| classes.2.0.0 | 0.979 / 0.18 / 0.96 | 0.972 / 0.21 / 0.86 | 0.981 / 0.17 / 1.00 | 0.965 / 0.23 / 1.02 |
| classes.2.0.1 | 0.980 / 0.19 / 1.01 | 0.963 / 0.27 / 0.81 | 0.979 / 0.19 / 0.97 | 0.949 / 0.32 / 1.04 |
| classes.2.1.0 | 0.969 / 0.21 / 0.87 | 0.973 / 0.22 / 0.78 | 0.966 / 0.21 / 0.99 | 0.925 / 0.32 / 1.53 |
| classes.2.1.1 | 0.964 / 0.26 / 0.83 | 0.975 / 0.24 / 0.74 | 0.939 / 0.33 / 0.97 | 0.841 / 0.55 / 1.41 |
| cls_p32 (export b) | 0.885 / 0.47 / 0.85 | 0.232 / 1.02 / 0.54 | 0.500 / 0.87 / 0.50 | 0.791 / 0.83 / 0.29 |
| cls_p32 (export c) | 0.885 / 0.48 / 1.02 | 0.232 / 1.06 / 0.64 | 0.500 / 0.87 / 0.50 | 0.791 / 0.83 / 0.29 |
(Exports `sondes640b/512b` : Add_1, cv2, layers.22, classes.2.0.0 ; `sondes640c/512c` : les trois têtes de 64 canaux, avec `--taps-sans-garde` ; `cls_p32` est la sortie du modèle. La ligne « export c » a la même corrélation et les mêmes codes que « export b », mais `model_io.json` y donne un pas de sortie de 0,151 au lieu de 0,126 : le rapport des maxima de cette ligne n'est pas à lire. Les pas des sondes de l'export c n'ont pas été recoupés.)

**Ce que montre la table.**
- **PSA** : la sortie du bloc (`layers.10`, Add_1 et cv2) a la même corrélation et la même erreur en 640 et en 512 (0,95–0,98 et 0,20–0,30 des deux côtés), sans compression du maximum (0,93–1,09). Si l'attention perdait de la précision à 400 positions, elle le montrerait ici : ce n'est pas le cas. **Limite** : l'intérieur de l'attention (MatMul, Softmax) n'est pas sondable : avec une sonde sur ces tenseurs, la quantification d'Aidge s'arrête (`PTQ.cpp:182 childrenSet.size() == 1`, 640 comme 512). Seule la sortie du bloc a été comparée.
- **Pas de décrochage net** : corrélation de 0,95 à 0,98 à chaque étage de la tête stride 32, en 640 et en 512 ; l'erreur relative monte de 0,18–0,21 (classes.2.0.0) à 0,24–0,26 (classes.2.1.1) en 640, avec la même allure en 512.
- **Ce qui est propre au 640 sur le renard plein cadre** : le maximum int8 dérive vers le bas, étage après étage, dans la tête de classe : 0,96 (layers.22) → 0,86 → 0,81 → 0,78 → 0,74 (classes.2.1.1 : 130 en flottant, 96 en int8), puis 0,64 sur `cls_p32` (9,2 → 5,9). La marmotte suit la même pente à partir de classes.2.1.0 (0,87 → 0,83). En 512 les maxima des mêmes étages restent entre 0,97 et 1,5 (jamais comprimés).
- **Saturation** : sur le renard en 640, la sortie de classes.2.1.0 monte à 51 en flottant pour une pleine échelle int8 de ±40 (pas 0,316) : codes à 126 sur 127 et maximum int8 de 39,9. Le 512 n'en est pas là (codes ≤ 38 sur 127). Les valeurs d'une tête qui voit un animal plein cadre en 640 sortent de la plage fixée par la calibration (64 images, 14 grands plans). Piste à vérifier, non démontrée : la marmotte (maximum 25,5 pour ±40, codes ≤ 70) est comprimée sans saturer, donc la saturation n'explique pas tout.
- Les deux exports du même 640 (`b` et `c`, mêmes options, jeux de sondes différents) ne donnent pas les mêmes pas de sortie : l'ajustement de l'échelle de la PTQ bouge à la moindre modification du graphe, ce qui va dans le sens du « bruit de PTQ » noté au point précédent.

**Pourquoi aucun levier n'a été essayé.** Sans suspect unique, il n'y a pas de nœud à corriger. Les deux leviers du sujet ne s'appliquent pas à un tenseur interne : `resserrer_sorties` ne multiplie le facteur d'échelle que d'un Quantizer de **sortie** (le suivant est la déquantification) ; sur un Quantizer interne, le facteur modifierait aussi l'échelle vue par la couche suivante, dont les poids ne changent pas, donc demanderait une compensation en aval (chirurgie de graphe, pas un levier peu coûteux). Un écrêtage par nœud n'est pas exposé par `export_model`. Écrêtage global MAX et calibration enrichie en grands plans : déjà essayés (40/48 et score moyen 0,63 : section précédente).

**Pistes pour la suite** (aucune essayée) : (1) un écrêtage par nœud sur classes.2.1.0 et 2.1.1 (plage élargie ou calibrée sur les seuls grands plans), à bâtir en amont de la quantification ; (2) élargir la calibration de la seule branche stride 32 ; (3) le seuil de confiance, seul levier chiffré à ce jour (section précédente).

**Fichiers** : `scripts/detector/diag_sondes_psa.py` (nouveau) ; `scripts/npu/sdk_eval_detector.py` (option `--taps-sans-garde`, défaut inactif : exports inchangés) ; sorties `artifacts/res/_c118/` (`diag_sondes_{640,512}{,c}.{json,txt}`, `table.md`), exports de diagnostic `exports/npu/qualite-640-2026-12-19-sondes{640,512}{b,c}` (ne pas flasher : la sonde de 64 canaux fausse le rapport d'évaluation).

Commande : `source scripts/board/env.sh && python scripts/detector/diag_sondes_psa.py --export exports/npu/qualite-640-2026-12-19-sondes640b --taille 640 --images marmotte/101953828 renard/12882007` (≈ 1 min ; les exports demandent ≈ 9 min chacun, `MSYS_NO_PATHCONV=1` sous Git Bash à cause des noms de tenseurs en `/`).

## Grands plans en 512 et 416 (cycle 122, PC, carte non touchée)

Même diagnostic qu'en 640, sur les 48 images du rejeu (`scripts/detector/diag_grands_plans.py --images ""`, `rejeu48_flottant.py`, synthèse `scripts/detector/synthese_c122.py`, sorties `artifacts/res/c122_*`). Animal retrouvé = détection de classe animal, conf 0,25, IoU ≥ 0,5. Exports : 512 = `exp-resolution-2026-12-16-sq512` (référence `rejeu_fond12_c61.json`), 416 = `exp-resolution-2026-12-16-sq416` (`ref_tosa_fond12_m8_416_c104.json`). Grand plan : `cote_px` ≥ 300 de la référence (en pixels de la vue de chaque résolution, donc pas la même taille relative) ; second critère comparable : plus grand côté ≥ 0,47 × vue (≈ 300/640).

| | 640 | 512 | 416 |
|---|---|---|---|
| Rappel 48, flottant / int8 | 43 / 39 | 43 / 43 | 40 / 43 |
| Grands plans `cote_px` ≥ 300 (n), flottant / int8 | 20 / 18 (22) | 12 / 11 (14) | 5 / 7 (9) |
| Grands plans ≥ 0,47 × vue (n), flottant / int8 | 20 / 18 (22) | 20 / 19 (22) | 18 / 19 (22) |
| Rapport int8/flottant du logit animal max, stride 32, médiane (min), logit flottant ≥ 4 | 0,86 (0,18) | 0,90 (0,06) | 1,00 (0,91) |
| Stride 16, médiane | 1,02 | 1,07 | 1,09 |
| Stride 8 | trop peu d'ancres (≥ 4) | idem | 0,79 (1 cas) |

Lecture : en 512 l'écart flottant/int8 sur les grands plans est de 1 animal (critère relatif) ; en 416 l'int8 fait même mieux que le flottant. Le rapport stride 32 reste à 0,90 en médiane, mais quatre images ont un rapport < 0,7 (dont un grand plan de 508 px, logit 4,0 → 0,25, perdu en int8 et retrouvé en flottant) : la compression existe en 512, en moins marquée et sans effet sur le compte. Stride 8 : les logits ≥ 4 sont rares, rapport non significatif.

**Verdict** : en 512 l'écart sur les grands plans est de 1 animal (≤ 2) et le rapport médian stride 32 de 0,90 (≥ 0,8) : la piste 51 reste réservée au 640 ; le 512 a un cas isolé (rapport min 0,06), à surveiller seulement.
