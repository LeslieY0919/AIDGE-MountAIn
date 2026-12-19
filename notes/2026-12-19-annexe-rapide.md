# Annexe « Rapide » : combien d'images par seconde, avec une détection encore utile ? (plan, cycle 101)

Date : 2026-12-19. Auteur : agent 01. Plan seulement : aucun code, aucune commande sur la carte. Le projet principal
(v6.1, HP `8b5d0e8e…` / HE `a30ece31…`) ne change pas ; l'annexe est une démonstration à part, construite avec des
options CMake et des images séparées.

Étiquettes : **MESURÉ** = carte, firmware identifié ; **PC** = ce poste (Vela 5.1.0, référence TOSA int8) ;
**POSÉ** = calcul ou hypothèse, à trancher par la mesure indiquée. Les chiffres PC de cette note sont enregistrés
(`artifacts/mesures/*annexe-rapide*.json`, sujet `annexe-rapide`).

## 0. Résumé

- **Le goulot change de nature sous 416 px.** À 512 le NPU borne le tour (105 ms, MESURÉ). Dès 416 le NPU ne dépasse
  plus 60 ms, et c'est **la caméra en mode mono-image** qui impose environ 66,7 ms par image (15 img/s) [POSÉ,
  raisonnement §2.2] : 416, 320 et 256 donneraient alors la **même** cadence avec l'architecture actuelle.
- **Pour dépasser 15 img/s il faut deux choses ensemble** : un détecteur ≤ 320 **et** un redémarrage de la caméra
  assez rapide pour tenir dans le blanking vertical du capteur (le « capteur réduit » de la note du cycle 75, repris
  à 320). Plafond alors : **30 img/s** (cadence du capteur), atteint à ~29 img/s en 320 [POSÉ].
- **La perte de détection est forte en dessous de 416** sur les petits animaux : à 320, 42 % des animaux de 24–48 px
  contre 50 % à 416 et 63 % à 512 ; à 288 et 256, ~27 % [PC]. 288 est pire que 320 en int8 : piège de quantification.
- **Recommandation** : « rapide mais utile » = **416 sans nouveau code** (≈ 15 img/s, −43 ms sur la v6.1) ; « record »
  = **320 + capteur réduit** (≈ 29 img/s) ; 256 n'apporte aucune cadence de plus (borne caméra) pour −15 points de rappel.

## 1. Les plafonds

### 1.1 NPU du détecteur (HP, U55-256, 400 MHz)

| Entrée | Temps NPU | Étiquette | Arène (SRAM) | Remarque |
|---|---|---|---|---|
| 512 | **105 ms** (`npu_ms`, v6.1 ; 104 ms détecteur seul) | MESURÉ | 1,84 Mo | Vela 101,2 ms (PC) |
| 416 | **59,0 ms** | MESURÉ (HP seul, 2026-12-09) | 1,22 Mo | Vela 59,4 ms (PC) |
| 320 | **31,2 ms** | MESURÉ (2026-12-09) | 0,72 Mo | Vela 31,4 ms (PC) |
| 288 | 25,06 ms | PC (Vela, cette note) | 572 Kio | jamais flashé |
| 256 | **19,5 ms** (19,9 avec 32 images de calibration) | PC (Vela, cette note) | 453 Kio | jamais flashé ; carte/Vela = 0,995 à 1,03 sur trois tailles (`etalonnage-vela`), donc 19,4 à 20,1 ms attendus [POSÉ] |

Toutes ces entrées utilisent `--cls-range 16 --silu-table --rescale-maxpool` (même export que la v6.1). Les poids
sont les mêmes à toutes les tailles (MRAM 1 645 Kio, `result.json`).

### 1.2 Le HE (U55-128, 160 MHz)

- **Classification** (v6.1, MESURÉ, cycle 93/P3) : 86,65 ms pour 5 imagettes, soit **17,3 ms par imagette**
  (miroir compris : deux inférences de 6,1 ms estimées par Vela + conversions). Sans le miroir : ≈ 9–10 ms par
  imagette [POSÉ] ; le miroir vaut +2,6 points de chaîne complète en 320 (79,2 % contre 76,6 %, PC, 586 images).
- **Détection alternée sur le HE** (estimation Vela, PC, cette note, export `--target he`) : MDv6 en **256 : 60,4 ms**
  (16,6 img/s seul) ; en **320 : 99,3 ms** (10 img/s). Rapport HE/HP : 3,0 (256) et 3,2 (320) [PC].
  **Écartée** pour l'annexe, trois raisons :
  1. la caméra plafonne à 30 img/s, déjà atteints par le HP seul en 256/288/320 : le HE ne ferait que s'ajouter à un
     flux qui n'existe pas ;
  2. le HE sert déjà la classification (17,3 ms par animal), sa disponibilité est précisément ce qui borne la cadence dès
     que la scène a des animaux ;
  3. les poids du détecteur (1 645 Kio) ne tiennent pas dans la zone du HE : de `0x80300000` à la fin de la MRAM il
     reste ≈ 1,53 Mo (MRAM 4,46 Mio moins 3 145 728 o, calcul), dont 0,84 Mo déjà pris par le classifieur [POSÉ,
     calcul sans la carte ; `dual_mem_check.py` trancherait].

### 1.3 Caméra MT9M114

- **Cadence du capteur : 30 img/s** en 1280×720 (`cam_aet_min/max_frame_rate` = `0x1E00`, `frame_length_lines` 1000,
  `line_length_pck` 1600 à 48 MHz = 33,3 ms par trame) [SOURCÉ : pilote d'Alif, notes `prospection-chaine` et
  `audit-chemin-hp`]. La fiche technique donne 36,7 img/s en 720p, 75 en VGA, 120 en QVGA [fiche, non vérifié sur la
  carte, **POSÉ**]. Les configurations d'Alif à 320×320 / 640×480 restent à 30 img/s.
- **Mode de capture : mono-image uniquement.** Le HAL d'Alif refuse `HAL_CAMERA_MODE_CONTINUOUS` (« Only single shot
  mode is supported ») ; le support du multi-tampon CPI sur l'E7 n'est pas établi (`prospection-chaine` Q2). Chaque
  image exige un `camera_start()` explicite.
- **Fenêtre de blanking vertical** : 720 lignes actives sur 1000 → ≈ 9,3 ms par trame pendant lesquelles un
  `camera_start()` donne une capture dès la trame suivante [POSÉ, calcul sur les registres ci-dessus ; à mesurer].
- **Coût du redimensionnement 1280×720 → S×S** (Helium séparable, `camera_resize.cpp`) : **32,85 ms en 512**
  (`redim_cam_ms`, MESURÉ, v6.1) ; l'algorithme est linéaire en pixels de sortie, soit
  `R(S) ≈ 1,2 + 0,125·10⁻³·S² ms` [POSÉ, extrapolation d'un point] : 416 → 22,9 ms ; 320 → 14,0 ms ;
  288 → 11,6 ms ; 256 → 9,4 ms. Avec le capteur réduit (spec cycle 75, non encore implémentée), R devient la
  conversion RGB565 → RGB888, ≈ 3–5 ms en 512 [POSÉ, spec] donc ≈ 1,2–2 ms en 320.

### 1.4 Affichage

`draw_ms` : 17–18,4 ms en 512 (MESURÉ), 6 ms en 320 (MESURÉ, `detector_runner`, 2026-12-08), 9 ms en 320 avec
boîtes (MESURÉ, `pipeline_runner`). Le coût suit les pixels de l'image du modèle (`LCD_IMAGE_SCALE` = 1) :
416 ≈ 12 ms, 256 ≈ 4,5 ms [POSÉ]. **Depuis la v5 l'affichage se fait sous le NPU** : il n'est un plafond que si
`draw + redimensionnement` dépasse le temps NPU (`dt_depasse` > 0). En 320 : ≈ 7 + 14 = 21 ms sous 31 ms de NPU, donc
caché ; en 256 : 4,5 + 9,4 = 14 ms sous 20 ms, caché [POSÉ]. **Désactiver l'affichage ne devrait rien gagner** ; la
mesure de l'étape 3 le vérifie.

### 1.5 Recapitulatif des temps annexes au tour

Tour v6.1 = NPU + surcoût série : 109,6 − 105 = **4,6 ms** (MESURÉ). Décomposition [POSÉ] : prétraitement 3 ms et
décodage 0,5 ms proportionnels aux pixels, ~1 ms fixe, soit `surcoût(S) ≈ 1,1 + 3,5·(S/512)²` :
416 → 3,4 ms ; 320 → 2,5 ms ; 288 → 2,2 ms ; 256 → 2,0 ms.

## 2. Le goulot à chaque résolution

### 2.1 Bornes

- **Borne NPU** : `T_npu ≈ NPU + 1 ms (contention, 105 contre 104 mesuré) + surcoût`.
- **Borne caméra** : le capteur tourne librement à 33,3 ms par trame. En mono-image, `camera_start()` est appelé
  **après** le redimensionnement (invariant I1 du double tampon). La trame se termine à l'instant d'un vsync ; le
  redimensionnement dure R ; le démarrage suivant tombe donc après le vsync de la trame suivante si R > blanking
  (9,3 ms), et la capture ne commence qu'à la trame d'après.

### 2.2 Le raisonnement de la borne caméra [POSÉ]

Cas de l'architecture actuelle (R de 9 à 23 ms en 256–416, supérieur au blanking de 9,3 ms) : le démarrage manque la
trame qui suit, la trame utile est celle d'après, et le cycle vaut **2 trames = 66,7 ms**, quel que soit R tant que
R < 33,3 ms. Si R > 33,3 ms (512 : 34 ms), le cycle vaut 3 trames = 100 ms (la note `plan-double-tampon` §« bornes »
prévoyait déjà « 100 ms » à 34 ms de redimensionnement). Cohérent avec les mesures : à 512 le NPU (110 ms) masque le
cycle de 100 ms et `dt_attente_us` = 0 (MESURÉ). **Il n'existe aucune mesure à un tour plus court que 110 ms depuis la
v5/v6 : c'est la première chose que le banc doit établir (étape 1).**

Cas du capteur réduit : R devient 1–2 ms, inférieur au blanking : le démarrage tombe avant la trame suivante, le cycle
vaut **1 trame = 33,3 ms** [POSÉ ; si faux, ping-pong de tampons bruts, étape 2b].

### 2.3 Cadence attendue, scène vide

| Entrée | NPU (+1) + surcoût | Caméra, archi actuelle | **img/s actuel** | Caméra, capteur réduit | **img/s capteur réduit** | Goulot final |
|---|---|---|---|---|---|---|
| 512 | 105 + 4,6 = **109,6 ms** (MESURÉ) | 100 ms (R = 34) | **9,1** (MESURÉ) | 33,3 | 9,1 | NPU |
| 416 | 60 + 3,4 = 63,4 ms | **66,7 ms** | **15,0** | 33,3 | 15,8 | NPU (caméra masquée) |
| 320 | 32,2 + 2,5 = 34,7 ms | **66,7 ms** | **15,0** | 33,3 | **28,8** | NPU, à la limite de la caméra |
| 288 | 26,1 + 2,2 = 28,3 ms | 66,7 ms | 15,0 | 33,3 | **30,0** | caméra |
| 256 | 20,5 + 2,0 = 22,5 ms | 66,7 ms | 15,0 | 33,3 | **30,0** | caméra (NPU libre à 33 %) |

Toutes les cases hors 512 sont **POSÉ** (la seule mesure de la colonne est le 512). Au-delà de 30 img/s : seul le 256
a du NPU de reste ; viser les 36,7 img/s de la fiche technique demande de rallonger la trame du capteur
(`0xC88C`/`0xC88E`, `frame_length_lines`) : option 5, hors mission « utile ».

### 2.4 Avec des animaux (HE et recadrage HP)

Sur une scène avec k animaux par image, en continu : recadrage HP 4,7 ms par animal (MESURÉ, 23,9/5) en série après
le NPU (tant que `DUAL_CROP_UNDER_NPU` n'est pas adoptée) ; HE 17,3 ms par animal. Cadence = 1000 / max(tour HP, HE),
pour 320 + capteur réduit (tour de base 34,7 ms) [POSÉ] :

| Animaux par image | Tour HP (recadrage série) | HE | **img/s** | Avec recadrage sous le NPU (k ≤ 4) |
|---|---|---|---|---|
| 0 | 34,7 | – | **28,8** | 28,8 |
| 1 | 39,4 | 17,3 | **25,4** | 28,8 |
| 2 | 44,1 | 34,6 | **22,7** | 28,8 (HE 34,6 ≈ borne) |
| 5 | 58,2 | 86,7 | **11,5** (HE) | 11,5 |

Le HE borne à partir de 2 animaux par image ; le terrain nominal (CLAUDE.md §5 : la plupart des images sont vides) se
trouve sur les deux premières lignes. Sans miroir (option à ajouter) : HE ≈ 10 ms par animal, donc ≈ 20 img/s à 2
animaux [POSÉ], pour −2,6 points de chaîne.

## 3. La perte de détection

Source : référence TOSA int8, seuil 0,25, mêmes exports (`--cls-range 16 --silu-table --rescale-maxpool`, 64 images de
calibration, écrêtage MSE). Pour 320/416 la carte redonne **exactement** les résultats TOSA (MESURÉ, 2026-12-09,
rejeu des 1 006 images).

**A. Sous-jeu de 150 pièges photo (`artifacts/res/sous_jeu_150.json`)** : conçu pour les petits animaux (97 des 104
boîtes ont 24–48 px à la taille de référence 416). Un animal « 24–48 px » mesure ~18–37 px en 320, ~15–30 px en 256.

| Entrée | Rappel global | Rappel 24–48 px | Images vides signalées | Fausses alarmes / image avec animal | Source |
|---|---|---|---|---|---|
| 256 | **28,8 %** (30/104) | 27,8 % (27/97) | 3/49 | 0,079 | PC, cette note |
| 288 | 26,0 % (27/104) | 26,8 % (26/97) | 7/49 | 0,178 | PC, cette note |
| 320 | **43,3 %** (45/104) | 42,3 % (41/97) | 7/49 | 0,149 | PC, cette note |
| 416 | **51,0 %** (53/104) | 50,5 % (49/97) | 10/49 | 0,099 | PC (cycle 69) |
| 512 | **62,5 %** (65/104) | 62,9 % (61/97) | 10/49 | 0,109 | PC (cycle 69) |

**Le 288 est pire que le 256 et le 320** : l'int8 y est fragile, comme à 384 (74,5 % int8 contre 79,4 % en flottant sur
Missouri, note du 2026-12-09). **Chaque résolution doit être revalidée en int8** ; ne jamais interpoler. Le 288 est
écarté. Les rappels globaux de 320/256 sont **très pessimistes** pour un usage normal (jeu biaisé vers les petits
animaux).

**B. Jeu complet Missouri (1 006 images, 685 animaux, annotations manuelles)**, int8, seuil 0,25 :

| Entrée | Animaux retrouvés | Images vides signalées | 24–48 px | Étiquette |
|---|---|---|---|---|
| 256 | **non mesuré** | – | – | à faire (Reste) |
| 320 | **75,6 %** (flottant 76,5 %) | 19,2 % | ≈ 50 % (« une fois sur deux ») | PC = carte (2026-12-09) |
| 416 | **79,6 %** (flottant 80,3 %) | 23,7 % | 50 % | PC = carte |
| 512 | 83,2 % en flottant (int8 non lancé sur les 1 006) | 25,5 % (84/329, flottant) | 66,7 % (flottant) | PC |

**C. Grands animaux (iNaturalist, 586 images de test)** : rappel int8 89,9 % (320) contre 92,5 % (416) ; chaîne
complète (dix espèces, miroir) 79,2 % (320) contre 79,9 % (416) [PC = carte, 2026-12-09]. Au-dessus de 48 px la
résolution coûte peu.

**Verdict « utile »** (seuil REQ-017, rappel ≥ 70 % [POSÉ] ; et au moins ~40 % des 24–48 px, pour que la démonstration
ne soit pas un détecteur de gros animaux seulement) : **416 oui, 320 oui (75,6 %, 42 % sur le sous-jeu), 288 non
(quantification), 256 non à ce stade** (28,8 % sur le sous-jeu ; jeu complet non mesuré).

## 4. Plan en 5 étapes

Ordre : chaque étape a une mesure qui l'autorise ou l'arrête. Agents : 01 (banc, builds), 02 (code HP/HE), 03 (PC,
précision), 05/09 (capteur).

### Étape 0 : préparer 416 et 320, sans carte (agent 01, PC, ≈ 0,5 j)

- Générer les sources du détecteur 320 : `alif-aidge-gen-model --export-dir exports/npu/orch-01-2026-12-19-rapide-sq320-hp-c64
  --out exports/npu/orch-01-2026-12-19-rapide-sq320-hp-c64-generated` (export déjà fait, Vela 31,37 ms, 705 Kio,
  tout sur NPU). Le 416 existe : `-DDUAL_DETECTOR=416`.
- Aucun changement CMake nécessaire : `-DMODEL_DIR=<generated 320>` prime sur `DUAL_DETECTOR` (commentaire de `cpp/pipeline_dual/CMakeLists.txt:32`). Ajouter
  `320` à `DUAL_DETECTOR` n'est qu'une commodité.
- Refaire la **référence TOSA de la chaîne** avec `fond12 m = −8` en 416 et en 320, puis le rejeu 48 images de
  référence (les références existantes sont en 416 avec l'ancien classifieur ou en 512 : `exports/npu/ref-win-2026-12-16-replay50.json`,
  `artifacts/res/rejeu_fond12_*`).
- `dual_mem_check.py` pour chaque image HP (arène 0,72 Mo en 320 : large marge sous SRAM1).

### Étape 1 : banc 416 et 320 sur l'architecture actuelle (carte, ≈ 2 h)

**Étape 1 — commandes prêtes** (cycle 104 : images construites, rien flashé ; carte non touchée).

Images (`artifacts/firmware/rapide-etape1-2026-12-19/`, `LISEZMOI.md`, `dual_mem_check.py` OK) : HP 416 `a6461d16…` (1 984 736 o),
HP 320 `9d5de0cf…` (1 947 728 o), variantes selftest `484455dc…` (416) et `4384078b…` (320), HE v6.1b `fd378a57…` (838 064 o).
Reconstruction : `-DDUAL_DETECTOR=416|320` (le 320 ajouté à `cpp/pipeline_dual/CMakeLists.txt`), `build/rapide_<S>`.
Références TOSA fond12 m = −8 (48 images, `sdk_eval_chain.py --max-per-class 5`, champ `rejet` ajouté) :
`artifacts/res/ref_tosa_fond12_m8_416_c104.json` (58 boîtes, 1 rejetée, chaîne 79,2 %) et `…_320_c104.json` (60 boîtes, 2 rejetées,
chaîne 79,2 %).

```sh
source scripts/board/env.sh; A=artifacts/firmware/rapide-etape1-2026-12-19; M=artifacts/mesures
for S in 416 320; do
  python scripts/board/carte.py flasher --hp $A/hp_$S.mram.bin --he $A/pipeline_dual_he.mram.bin@0x80300000 \
      --note "annexe rapide, $S, HE v6.1b"
  # A. scène vide : 40 lectures (loop_ms = tour, capture_ms, npu_ms, dt_attente_us, draw_ms, hp_stalls)
  python scripts/board/carte.py executer --quoi "annexe rapide $S : lecture scène vide" -- \
      python scripts/board/lire_dual.py --axf $A/hp_$S.axf --n 40 --pause-ms 400 --sortie artifacts/res/rapide_${S}_vide.json
  # B. rejeu 48 images (HP arrêté par la J-Link) contre la référence TOSA
  python scripts/board/replay_chain.py --build $A --axf hp_$S.axf --dataset data/datasets/inat/faune \
      --detector <export détecteur $S> --classifier exports/npu/fond12-2026-12-16-he --max-per-class 5 \
      --reference artifacts/res/ref_tosa_fond12_m8_${S}_c104.json --out artifacts/res/rejeu_rapide_$S.json
  # C. selftest (4 animaux) : reflasher hp_${S}_selftest, puis lire_dual.py comme en A
done
# D. enregistrer (étiquette MESURÉ) : mesures.py ajouter --sujet annexe-rapide --etiquette MESURÉ --titre "bi-cœur <S> scène vide" \
#      --m loop_ms=… --m npu_ms=… --m capture_ms=… --m dt_attente_us=… --commande "<la commande A>"
# E. remise de la référence : carte.py flasher --hp artifacts/firmware/bicoeur-512-fond12-v6.1b-2026-12-19/pipeline_dual_hp.mram.bin \
#      --he artifacts/firmware/bicoeur-512-fond12-v6.1b-2026-12-19/pipeline_dual_he.mram.bin@0x80300000 --note "remise v6.1b"
```

`<export détecteur>` : `exports/npu/exp-resolution-2026-12-16-sq416` ou `exports/npu/orch-01-2026-12-19-rapide-sq320-hp-c64`.
`replay_chain.py` et `lire_dual.py` prennent le verrou eux-mêmes ; vérifier les noms d'options par `-h` (non essayé sur carte).
Le rejeu n'enregistre pas de temps utiles (HP arrêté). Image d'essai : 4 détections (pas 5) en 416 et 320.

- **Chiffre qui tranche l'hypothèse caméra** : `loop_ms` en scène vide (lecture A), avec `npu_ms` et `dt_attente_us`.
  Prédiction : `loop_ms` ≈ 66,7 (± 4) en 416 **et** en 320, `dt_attente_us` de l'ordre de 25–45 ms. Confirmée si 416 ≈ 63–67 et
  320 ≈ 67. Réfutée si `loop_ms` (320) ≈ 35 : la caméra ne borne pas, passer à l'étape 3 (si 416 reste ≈ `npu_ms` + ~5, c'est le NPU).
- **Gain attendu** : 416 : 109,6 → ≈ 66,7 ms (−43 ms, 15 img/s) ; 320 : idem, aucun gain de plus [POSÉ].
- Rejeu 48 sur chaque image : décisions et espèces identiques à la référence TOSA ci-dessus.

#### Résultats de l'étape 1 (MESURÉ, cycle 107, HE v6.1b `fd378a57…`, scène non vide mais sans animal retenu)

| | 512 (v6.2, réf.) | 416 | 320 |
|---|---|---|---|
| image HP | `0183bb0d…` | `a6461d16…` | `9d5de0cf…` |
| tour `loop_ms` | 109,0 | **79,8** | **79,4** |
| cadence | 9,2 img/s | **12,45 img/s** | **12,46 img/s** |
| `dt_attente_us` (attente caméra) | – | 31,0 ms | 51,4 ms |
| `dt_cam_us` (capture sous le NPU) | – | 57,6 ms | 69,5 ms |
| redim. caméra | – | 25,0 ms | 16,5 ms |
| `hp_stalls` / `hp_dropped` | 0 / 0 | 0 / 0 | 0 / 0 |
| rejeu 48 : détections identiques à la réf. TOSA | – | 48/48, 0 octet d'écart | 48/48, 0 octet d'écart |
| espèces identiques (sur 43 retrouvés) | – | 40 | 41 |
| chaîne carte / réf. TOSA | – | 79,2 % / 79,2 % | 81,3 % / 79,2 % |

(512 : valeur donnée par l'orchestrateur, non remesurée ici ; `detecteur_ms` lu de `g_stats` vaut 70,9 / 76,8 ms car il englobe
la capture faite sous le NPU en double tampon, il ne faut pas le lire comme le temps NPU : Vela 59 / 31 ms.) Fichiers :
`artifacts/res/rapide_{416,320}_vide.json`, `rejeu_rapide_{416,320}.json`, journal `artifacts/mesures/*annexe-rapide*`.

**Verdict sur l'hypothèse caméra : confirmée dans son principe, fausse dans son chiffre.** Le tour est identique en 416 et en
320 (79,4 à 79,8 ms) alors que le NPU passe de 59 à 31 ms : la caméra borne, pas le NPU. Mais le cycle est de **≈ 79,5 ms
(12,5 img/s)**, pas de 66,7 ms (valeur POSÉE). L'attente du CPU (`dt_attente_us`) grandit de 31 à 51 ms quand le NPU raccourcit :
c'est le signe d'un cycle fixé par le capteur. Le 256 n'apporterait rien de plus.

**Gain** : 512 → 416 : −29,2 ms, +36 % de cadence (9,2 → 12,45 img/s) sans nouveau code, rappel Missouri 79,6 % (PC) ; 416 → 320 : 0 ms.
Le rejeu confirme que les deux images rendent les mêmes boîtes que la référence TOSA ; au 320 la chaîne carte vaut 1 image de plus
que la référence (espèce différente sur 2 images, à examiner : écart de rejet ou d'espèce, non analysé).

**Suite recommandée** : retenir le **416** comme « rapide mais utile » (12,45 img/s). Le **capteur réduit (étape 2) ne se justifie
que s'il raccourcit la période de trame** : si le capteur reste à 12,5 img/s quelle que soit la fenêtre, le gain est nul (le plafond
n'est pas le débit de lecture mais la cadence de trame, probablement fixée par la PLL / le mode MT9M114 en 1280×720). Étape
préalable à ajouter (PC + 1 lecture carte, ≈ 0,5 j) : lire dans le pilote caméra la cadence programmée et les modes à cadence plus
élevée (30 img/s du mode 720p annoncé par le capteur) ; si un mode à 30 img/s est utilisable, le plafond passe à ≈ 33 ms et le 320
devient intéressant (≈ 30 img/s, NPU 31 ms : borne ≈ 35 ms) [POSÉ, non vérifié]. Sinon, s'arrêter au 416.

La v6.2 a été remise sur la carte (HP `0183bb0d…`, HE `8d297927…`, vérifiée par `carte.py statut`).

### Étape 2 : capteur réduit à la taille du détecteur (code agent 02 + capteur 09, carte 01 ; ≈ 1,5 j)

- Reprendre `notes/2026-12-19-spec-capteur-reduit.md` (aucun code n'existe : `DUAL_CAPTEUR_REDUIT` n'est pas dans le
  CMake) en **paramétrant la sortie** : fenêtre 720×720 (décalage 280), sortie 320×320 (rapport 2,25, la largeur doit
  être un multiple de 4 : 320 convient ; les configurations d'Alif réduisent jusqu'à 4×). Lever le `#error` de la spec
  (« DUAL_DETECTOR != 512 »).
- Avant la carte (agent 03, PC) : simuler le scaler du capteur par un filtre box/Lanczos sur les 150 images et refaire
  l'évaluation 320 ; critère de la spec (rappel ≥ celui de 320 actuel − 1 point).
- **Mesure qui tranche** : `loop_ms` en 320 + `dt_attente_us`. **Gain attendu : 66,7 → ≈ 34,7 ms (−32 ms), 28,8 img/s**
  [POSÉ] ; critères de la spec cycle 75 (décalage ≤ 1 px, MAE ≤ 6/255, netteté 0,8–1,5) avec une trame fixe.
- **Condition clé** : `camera_start()` doit repartir dans le blanking (≈ 9 ms) : `redim_cam_ms` ≤ 4 et `dt_attente_us`
  ≈ 0. Sinon **2b** : relancer la capture avant la conversion avec deux tampons bruts de 320×320×2 = 205 Ko (le tampon
  brut d'origine fait 1,84 Mo : copie locale de `hal_camera_alif.c`, phase 2 de la spec). Gain attendu identique.

### Étape 3 : réglages fins, scène vide puis 1, 2 et 5 animaux (carte, ≈ 3 h)

- `DUAL_DRAW_EVERY` (à ajouter, 1/2/4) : **hypothèse à réfuter**, gain attendu 0 ms sur scène vide (affichage sous le NPU).
  Si `loop_ms` baisse ≥ 5 ms, c'est que l'affichage déborde : garder l'option.
- `DUAL_CROP_UNDER_NPU=ON` (branche `exp/recadrage-npu`, étape 14 en cours) : gain attendu −4,7 ms × k jusqu'à
  k ≈ 4 (§2.4), à mesurer avec les variantes selftest 5 animaux et **une variante 1 animal** (à créer par
  `scripts/npu/selftest_image.py`).
- `DUAL_HE_MIROIR=OFF` (à ajouter, nouvelle référence TOSA obligatoire) : HE 17,3 → ≈ 10 ms par animal [POSÉ], coût
  −2,6 points de chaîne (PC). À ne retenir que pour la variante « record ».
- Règle d'adoption de la v6.1 : une option reste si `loop_ms` baisse ≥ 5 ms.

### Étape 4 : validation de l'utilité (PC, ≈ 3 h de machine, 03)

Go/no-go avant de présenter une configuration comme « utile » :
- Missouri 1 006 images, int8 : 320 déjà connu (75,6 %) ; **256 à mesurer** (aucun chiffre) ; seuil de succès : ≥ 70 %
  (REQ-017) ;
- chaîne complète 586 images iNat en 320 avec `fond12` (dix espèces + fond) : rapport aux 79,2 % de la v. ancienne ;
- image vide : ≤ 25 % de fausses images signalées (Missouri) ;
- **si un 288/304/352 était tenté : toujours comparer int8 à flottant** (le 288 s'effondre en int8 : 26,0 %).

### Étape 5 (facultative) : au-delà de 30 img/s

Seul le 256 en a la marge NPU (22,5 ms de tour). Il faudrait raccourcir la trame du capteur (`frame_length_lines` ≈ 818 pour 36,7 img/s selon la fiche technique,
ce qui réduit aussi le blanking à ≈ 4 ms). À ne tenter que si l'étape 4 montre que le 256 passe REQ-017 (peu probable : 28,8 %
sur le sous-jeu). Gain maximum : 30 → 36,7 img/s [POSÉ, fiche].

## 5. Recommandation

| Configuration | Détecteur | Prérequis | Cadence attendue | Rappel (Missouri / 24–48 px sous-jeu) |
|---|---|---|---|---|
| **Référence v6.1** | 512 | – | 9,1 img/s (MESURÉ) | 83,2 % flottant / 62,9 % |
| **Rapide mais utile** | **416** | étape 0 + 1, **aucun code** | **≈ 15 img/s** | 79,6 % / 50,5 % |
| **Record** | **320** + capteur réduit | étapes 0–3 | **≈ 29 img/s** (0–2 animaux : 23–29) | 75,6 % / 42,3 % |
| Écarté | 288 | – | – | quantification fragile (26,0 %) |
| Écarté | 256 | – | 30 img/s (caméra), pas mieux que 320 | non mesuré / 27,8 % |

- **« Record » visé : 320 + capteur réduit, ≈ 29 img/s** (borne NPU 34,7 ms, borne caméra 33,3 ms). Cadence mesurable
  sans animal ; avec 5 animaux par image le HE ramène à 11,5 img/s (même chiffre que pour la v6.1).
- **« Rapide mais utile » : 416**, 15 img/s, gain de 65 % sur la v6.1 sans toucher au code de la chaîne et avec 4 points de
  rappel de moins que 512 sur les 1 006 images (79,6 % contre 83,2 % flottant) : c'est le compromis à montrer en
  soutenance si l'étape 2 échoue.
- Ne pas descendre sous 320 : la cadence plafonne à 30 img/s (caméra) tandis que le rappel des 24–48 px passe de 42 à
  27 %.

## 6. Risques et points ouverts

1. **Tout le raisonnement caméra (§2.2) est POSÉ**, sans mesure à tour court : l'étape 1 le tranche en 2 h. Si le
   cycle n'est pas de 66,7 ms, les colonnes « actuel » sont à refaire, pas les colonnes NPU.
2. **L'extrapolation du coût de redimensionnement** (`R(S)`) vient d'un seul point mesuré ; `redim_cam_ms` le donne en
   lecture directe à l'étape 1.
3. **Qualité du scaler du capteur** : plus fort qu'un bilinéaire (anti-repliement annoncé), mais non mesuré ; à 320 le
   rapport de réduction est 2,25 (contre 1,4 à 512), l'effet sur les petits animaux est le point à vérifier sur PC.
4. **Quantification** : les exports 256/288/320 de cette note utilisent 64 images de calibration iNaturalist ; un 320
   mieux calibré (écrêtage, calibration sur pièges photographiques) pourrait remonter le rappel (non essayé).
5. **Classifieur sur de petites images** : les imagettes 128×128 sont recadrées dans une image de 320 px : un animal de
   18 px est agrandi ×7. L'espèce n'est pas mesurée sur ces cas ; la chaîne complète iNaturalist (grands animaux) ne
   les couvre pas.
6. Aucune de ces options ne change la v6.1 : toutes sont derrière des options CMake OFF ou dans des dossiers de build
   propres (`build/rapide_*`), images sous `artifacts/firmware/annexe-rapide-*` après mesure.

## 7. Reproduire les chiffres PC de cette note

```sh
source scripts/board/env.sh
python scripts/detector/export_onnx_npu.py --size 256 --cls-floor 8       # idem 288
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_<S>_plancher8.onnx --size <S> \
  --dataset data/datasets/inat/faune --calib 64 --eval 30 --cls-range 16 --silu-table --rescale-maxpool \
  --target hp|he --out exports/npu/orch-01-2026-12-19-rapide-sq<S>-hp-c64        # Vela : result.json, champ "ms"
python scripts/detector/eval_camera_traps.py --detector exports/npu/orch-01-2026-12-19-rapide-sq<S>-hp-c64 \
  --dataset data/datasets/camera_traps/missouri --liste artifacts/res/sous_jeu_150.json --jobs 4 --conf 0.25 \
  --cache-dir artifacts/res/cache_tosa --duree 570 --out artifacts/res/ct150-rapide-sq<S>.json   # reprise par le cache
```

Durées sur ce poste : export + Vela ≈ 1,5 min ; évaluation du sous-jeu ≈ 12 à 25 min (relancer la commande, le cache
reprend). Vela HE : 256 → 60,41 ms, 320 → 99,26 ms (`--target he`, sorties `…-rapide-sq256-he`, `…-sq320-he`).
