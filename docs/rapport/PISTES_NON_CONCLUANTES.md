# Pistes explorées et non concluantes

Document pour le rapport et la soutenance (cycle 146, 2026-12-20, code gelé ; pistes 43, 45 et 46 ajoutées le 2026-12-31). Il recense les pistes abandonnées,
suspendues, écartées ou déclassées du projet, avec ce qui a été essayé et pourquoi cela n'a pas servi.

**Étiquettes** (inchangées, telles que dans les sources) : MESURÉ = sur la carte, firmware identifié · PC = sur le poste
(référence TOSA int8, flottant, Vela) · SIMULÉ = simulateur · POSÉ = hypothèse. « non relevé » = l'information n'est pas
dans les sources lues. Les chiffres viennent de `docs/autopilote/PISTES.md`, `docs/autopilote/PLAN.md`,
`notes/2026-12-19-annexe-qualite.md`, `notes/2026-12-19-annexe-rapide.md`, `AGENTS.md` et du tableau
`artifacts/mesures/TABLEAU.md`. Rien n'est présenté comme mesuré s'il ne l'est pas.

**Rubriques de chaque fiche** : 1 idée d'origine · 2 implémentation · 3 banc · 4 résultats face à la référence ·
5 coût · 6 gain · 7 verdict et cause · 8 non essayé.

**Références du moment** : détecteur 512 = 104 ms de NPU (MESURÉ, carte) ; v6.7 : tour 109,65 ms en scène vide
(MESURÉ, `AGENTS.md`) ; 512 int8 seul, sous-jeu 150 images Missouri : 24–48 px 62,9 % (61/97), global 62,5 %, vides
10/49 (PC, `PISTES.md` §29).

---

## Tableau de synthèse

| # | Piste | Statut | Gain | Coût | Verdict en une ligne |
|---|---|---|---|---|---|
| A | Détecteur 640 (piste 28, annexe Qualité) | clos : faisable, mesuré, non adopté (E3 carte, cycle 148) | +4,1 pt sur 24–48 px avant rejet (PC, int8, 150 images) ; après rejet fond12 : 0 pt (40/97 = 40/97, PC) | +103 ms de NPU (MESURÉ, carte), arène 3 456 Kio, double tampon perdu | l'int8 comprime la tête stride 32 et le rejet efface le gain ; sur la carte (E3, MESURÉ) tour 260,6 ms, rappel rejeu 0,8125 contre 0,8958 |
| B | 640, arène en SRAM6–9 (piste 28, E0) | abandonnée (plan B) | – | NPU 8,8× plus lent en SRAM8 (MESURÉ) | SRAM8 inutilisable pour l'arène |
| C | Écrêtage par nœud stride 32 (piste 51) | suspendue avec le 640 (non essayée) | – | non relevé | à ne tenter que si le 640 redevient utile |
| D | Détecteur 544 (repli) | écarté, non exporté en int8 | 24–48 px 67/97 en flottant (PC) | NPU 123,71 ms estimé Vela (PC) | +6 images vides, arène à la limite |
| E | TTA miroir | écartée | −1 à +2 boîtes sur 97 (« moyenne », PC flottant) | ≈ +200 ms (POSÉ) | dans le bruit |
| F | Imagette 160 | non concluante | iNat +3,5 pt, nuit −5,5 pt (PC int8) | HE ≈ 130 ms (POSÉ) | la perte de nuit annule le gain |
| G | Classifieur MobileNetV2-0.75 / 1.0 en 224 | non entraîné / écarté | aucun top-1 | HE 10,53 ms par inférence (0,75, PC) | pas de poids pré-entraînés ; mémoire HE |
| H | Prétraitement filtré | écarté | ≤ 1 pt global (PC flottant) | +10 à 20 ms (POSÉ) | fausses alarmes en hausse |
| I | Tuiles 2×512 et 2×2 (piste 27) | abandonnée | 0 pt (G4), +2,8 pt = 1 boîte (G4P) (PC, 50 images) | 4 à 5× le NPU | pas de gain de rappel |
| J | Deux passes avec zoom (piste 29) | abandonnée | +1,0 à +2,1 pt (PC, 150 images) | 115,8 à 122,0 ms de NPU moyen | les animaux manqués n'ont aucune détection |
| K | Augmenter artificiellement la résolution | non mesurée en tant que telle | – | – | jugée sans gain d'après I, J et la chaîne caméra |
| L | Entrée 16:9 (piste 12) | non retenue | aucun en flottant (47,7 % contre 50,5 %, PC) | non relevé | pas de gain |
| M | Filtre des images sombres (piste 32) | détecteur et imagette écartés | imagette nuit +7,0 pt (PC) | ~7 ms/image (POSÉ) | rejet du fond dégradé, jeu trop petit |
| N | Capteur VGA / réduit (option A, pistes 47) | suspendue | tour 79,2 ms (MESURÉ) = sans gain | I2C, 4 registres AE/AWB | scène noire même en 720p (éclairage), gain attendu nul |
| O | P1b / passe Rescale (piste 44) | mise de côté | Vela −14,3 ms (PC) ; carte 0 ms (MESURÉ) | 1,5 jour | le gain de l'estimateur n'existe pas sur le NPU |
| P | Vela 5.2 (piste 37 bis) | écartée | estimé −29,8 ms (PC) ; carte 0 ms (MESURÉ) | – | gain d'estimateur seulement |
| Q | Vela A3 / A6 (piste 37) | abandonnées | 0,11 ms / 0,16 ms (PC) | – | détecteur limité par le calcul NPU |
| R | Miroir MVE côté HE (piste 49) | exclu | – | – | fige le HE dans `ethosu_wait` |
| S | Affichage LCD en Helium (piste 34) | déclassée | 0 ms en 512 ; ~1 ms en Rapide 416 (POSÉ) | F à M | le travail HP sous le NPU ne déborde pas |
| T | Énergie et mode piège photographique (piste 18) | abandonnée (décision humaine 2026-12-20) | – | – | retirée du rapport, REQ-034 « non mesurée » |
| U | `DUAL_PATCH_HASH` désactivé (piste 42) | désactivé par défaut (v6.5) | HE 82,8 → 84,8 ms (MESURÉ) : aucun | – | gardé comme réserve : plus de contrôle d'intégrité |
| V | Seuil de détection 0,15 (piste 50) | écartée | +1 animal | +10 fausses alertes | 0,25 gardé |
| W | Capture en mode continu (piste 36) | rétrogradée | ≈ 1 ms (POSÉ) | – | HAL ne l'accepte pas |
| X | Rejet « espèce inconnue » (piste 20) | reportée | 17,3 % des inconnus rejetés (PC) | – | non portée sur la carte |
| Y | `terrain05` (piste 16) | abandonné | 63,2 % de nuit (PC) | – | moins bon que `terrain03` |
| Z | Trame fraîche (piste 43) | simulée, non adoptée | âge de l'image 136 → 59 ms (SIMULÉ) | marge de 2 ms sous le NPU au pire cas | l'ordre prévu ralentit le tour (109,7 → 119,4 ms, SIMULÉ) ; l'autre ordre demande une mesure sur la carte |
| AA | Vela 5.3 (piste 45) | abandonnée | estimé −29,8 ms (PC) ; mêmes commandes du NPU à 98 % | – | c'est surtout le modèle de coût de Vela qui a changé |

Plus aucune piste n'est ouverte sans verdict au 2026-12-31 ; celles qui demandent la carte ou la caméra sont en fin de document.

---

## A. Détecteur 640 et annexe « Qualité » (pistes 28 et annexe Qualité)

1. **Idée d'origine.** Idée de l'humain : accepter environ 1 img/s (REQ-006 ≥ 1 img/s, REQ-003 ≤ 1 000 ms) et dépenser
   le temps en précision. Le 640 vise les petits animaux (24 px à 512 = 48 px natif à 640, `PISTES.md` §28). Leviers
   évalués : 640, TTA miroir, imagette 160, 544, prétraitement filtré (`notes/2026-12-19-annexe-qualite.md` §0, §2).
2. **Implémentation.** Branches `exp/qualite-640` (commit `362a59ff`, non fusionnée), `exp/det640`, `exp/det640-carte`.
   Option `-DDUAL_DETECTOR=640` et `-DDUAL_DOUBLE_TAMPON=OFF` ; plan mémoire A : arène dans SRAM0 à `0x02000000`
   (3 542 016 o), zone partagée déplacée à `0x02361000`, RVB 640² et LCD en SRAM1, trame caméra en SRAM8 (`qualite640.ld`,
   `dual_shared_640.ld`). Images construites, non flashées : HP `aff1a509dac03ece` 2 109 312 o, HE `eceda99331ff06d5`
   (`artifacts/firmware/qualite-640-fond12-e3-2026-12-19/`). Export : `exports/npu/exp-det640-2026-12-16`.
3. **Banc.** Missouri Camera Traps, 1 006 images (685 animaux dont 97 de 24–48 px, 329 vides) ; sous-jeu 150 images
   (mêmes 97 petits animaux, 49 vides) ; rejeu 48 images iNat. Scripts `scripts/detector/eval_camera_traps.py`,
   `qualite_e1.sh`, `seuil_et_rejet.py`. Étiquette PC (sauf E0 : MESURÉ).
4. **Résultats.**
   - Int8 TOSA 640 contre 512, 1 006 images, seuil 0,25 (PC) : animaux 549 → 550/685 ; 24–48 px 63 → 66/97 ; vides
     81 → 67/329. Seuil 0,15 : 561 → 570 ; 64 → 69 ; 112 → 91 (`annexe-qualite.md`, « E1 — verdict »).
   - Sous-jeu 150, int8 : 24–48 px 62,9 → 67,0 % (+4,1) ; global 62,5 → 66,4 % ; vides 10 → 6/49 (PC).
   - Après rejet `fond12` m = −8 (PC, section E2) : 512 à 0,25 = 433/685, 40/97, 28 vides, chaîne rejeu 0,8125 ; 640 à
     0,25 = 438, 40/97, 20 vides, chaîne 0,7292 ; à 0,15 = 447, 42/97, 27, 0,7708 ; à 0,10 = 452, 43/97, 34, 0,7917.
   - Rejeu 48 sans rejet : 39/48 animaux retrouvés en 640 (0,8125) contre 43/48 en 416 (0,8958), chaîne 0,6875 contre
     0,7917 (PC).
   - Diagnostic (cycle 114, PC) : le flottant 640 retrouve 43/48 ; l'int8 écrase les scores forts de la tête stride 32 :
     score moyen des animaux retrouvés 0,684 contre 0,857 en flottant ; maxima int8/flottant 0,96 → 0,74 → 0,64
     (`PLAN.md` l. 85). Variantes d'export : MAX 40/48, calib128 40/48, KL 36/48, AA 33/48 (aucune n'atteint 43/48).
     Abaisser le seuil de l'int8 640 à 0,05 donne 44/48.
5. **Coût.** NPU +103 ms (MESURÉ, carte : 105 → 208 ms) ; Vela 195,15 ms contre 101,24 ms pour le 512 (PC) ; tour 260,6 ms, 3,8 img/s
   (MESURÉ, carte) ; arène 3 456,25 Kio d'un seul tenant, marges minces (34 624 o en SRAM1) ; deux images à relier ; double
   tampon retiré. Redimensionnement lisant SRAM8 : +5 à 10 ms (POSÉ).
6. **Gain.** Brut : +3 boîtes sur 24–48 px à 0,25 (PC). Net après rejet fond12 : 0 boîte sur 24–48 px à 0,25 ; +5
   animaux sur 685 (+0,7 pt) ; chaîne du rejeu plus faible. Écarts d'une à cinq boîtes sur 97 : dans le bruit.
7. **Verdict et cause.** Clos : **faisable, mesuré, non adopté ; le 512 reste le défaut**. E1 passée, gain effacé par le rejet du fond à l'étape E2 (438 contre 433 animaux sur 685, 40 contre 40 en 24–48 px, chaîne au rejeu 48 de 0,73 contre 0,81) ; E3 sur la carte (MESURÉ, cycle 148, `exp/640-v67`, v6.7) : scène vide tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms ; selftest 5 animaux tour 118,05 → 286,6 ms, `e2e_us` 230,7/262,3 → 481,3/500,2 ms ; rejeu 48 rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292, égal à la référence TOSA 640 (la perte vient de l'int8, pas du firmware) ; aucune trame noire, stalls et drops à 0. Gain seulement sur les petits animaux, sur PC (E1 : +3 animaux de 24–48 px, −14 images vides signalées). Cause : l'int8 comprime les scores de classe de la
   tête stride 32 étage après étage, aucun tenseur fautif unique n'est trouvé (PSA non étayé), et le rejet `fond12` retire
   les boîtes de petits animaux que le 640 gagnait. Le 640 a été mesuré sur la carte au cycle 148 (voir ci-dessus).
8. **Non essayé.** écrêtage par nœud de `classes.2.1.0` et
   `classes.2.1.1` avec calibration élargie à cette branche (piste C) ; référence TOSA 640 à seuil 0,10 sur la carte ;
   sondes `--taps` pour trouver le tenseur fautif ; E4 (TTA en int8) et E5 (classifieur 160 avec recette `fond12`).

## B. 640 avec arène en SRAM6–9 (piste 28, étape E0)

1. **Idée.** Placer l'arène du 640 (2,54 Mio estimés, puis 3 456 Kio) dans SRAM6–9 (5,25 Mio) pour libérer SRAM0/1
   (`PISTES.md` §13 et §28).
2. **Implémentation.** Images de banc `cpp/detector_runner/`, option `DETECTOR_ARENA_BANK=sram1|sram0|sram8`
   (`arene_sram.ld`, `arene_sram8.ld`), détecteur 320, arène réservée 1 Mio ; `artifacts/firmware/qualite-e0-banc-debit-2026-12-19/`.
   Images `e0_sram1` `2ae94c18…`, `e0_sram0` `8f1f3717…`, `e0_sram8` `de3fb533…`.
3. **Banc.** 40 lectures J-Link par image (`lire_banc_e0.py`), `npu_ms` constant ; MESURÉ.
4. **Résultats.** Détecteur 320 : SRAM1 31 ms (rapport 1,00), SRAM0 31 ms (1,00), SRAM8 272 ms (8,8). Résolution 1 ms,
   donc SRAM0/SRAM1 = 1,00 ± 0,03.
5. **Coût.** NPU ×8,8 en SRAM8 ; SRAM8 ne contient d'ailleurs que 2 Mio (l'arène 640 en demande 3,4).
6. **Gain.** Aucun pour SRAM8. Le résultat utile est que SRAM0 est aussi rapide que SRAM1 (plan A du 640).
7. **Verdict.** Plan B (arène en SRAM8) abandonné : 8,8 ≫ 1,5 (seuil du plan). Cause : SRAM6–9 est cadencée à 160 MHz.
   L'hypothèse initiale (×4–5, POSÉ d'après Alif) était trop optimiste.
8. **Non essayé.** Arène 544 (≈ 2 029 Kio) en SRAM8 : impossible de toute façon avec ×8,8.

## C. Écrêtage par nœud de la tête stride 32 (piste 51)

1. **Idée.** Écrêter par nœud `classes.2.1.0` et `classes.2.1.1` pour éviter la compression des scores du 640.
2. **Implémentation.** Aucune ; pas de branche (`PISTES.md` §51 : suspendue avec le 640, écrêtage non essayé).
3. **Banc.** Prévu : rejeu 48 en 640 ≥ 43/48 et rapport des maxima int8/flottant > 0,9 (PC).
4. **Résultats.** Aucun. Mesures de contexte (PC) : rejeu 48 flottant/int8 512 → 43/43, 416 → 40/43, 640 → 43/39 ;
   rapport médian stride 32 : 0,90 en 512, 1,00 en 416, 0,86 en 640.
5. **Coût.** non relevé (le 640 coûte +103 ms de NPU, MESURÉ, carte).
6. **Gain.** Aucun. Gain espéré [POSÉ] : retrouver le niveau flottant du 640.
7. **Verdict.** Suspendue avec le 640. L'int8 n'abîme pas les grands plans en 512 ; cas isolé à surveiller : plan de 508 px, logit 4,0 → 0,25 (PC).
8. **Non essayé.** Tout.

## D. Détecteur 544 (repli de l'annexe Qualité)

1. **Idée.** Intermédiaire entre 512 et 640 dont l'arène tient en SRAM1 (sous-produit de la comparaison des tailles).
2. **Implémentation.** Export `exports/npu/exp-qualite-2026-12-19-sq544` (mêmes options que le 512), Vela 5.1.0. Pas de
   branche ni de firmware.
3. **Banc.** Flottant, sous-jeu 150 et 1 006 images, réduction caméra (PC). Int8 non mesuré ; commande prête dans
   `annexe-qualite.md` (« Export 544 »).
4. **Résultats.** 24–48 px : 61 (512), 67 (544), 65 (576), 64 (608), 67 (640) sur 97 (sous-jeu 150, flottant). Sur 1 006 :
   24–48 px 67 (+6,2), global 577 (+1,6), vides 82 (+6) contre le 512 (PC).
5. **Coût.** Vela 123,71 ms et arène 2 029,8 Kio pour 2 048 Kio de SRAM1 HP (PC) ; estimation POSÉE 114 ms.
6. **Gain.** Flottant seulement ; courbe non monotone, écarts dans le bruit.
7. **Verdict.** Repli resté théorique : plus de fausses alarmes, arène à la limite, jamais mesuré en int8 ni sur la carte.
8. **Non essayé.** Export int8 évalué, firmware, carte.

## E. TTA miroir de la détection

1. **Idée.** Détecter sur l'image et son miroir et fusionner les boîtes, pour récupérer des animaux manqués (E4 de l'annexe).
2. **Implémentation.** Option `--tta-miroir {union,moyenne}` de `scripts/detector/eval_camera_traps.py` (fonction
   `fusion_miroir`) ; rien dans le firmware.
3. **Banc.** Flottant, sous-jeu 150 images, seuils 0,25 et 0,15, 512 et 640 (PC). Int8 non mesuré.
4. **Résultats.** « Moyenne », 0,25 : 512 63 → 63 (vides 10 → 9) ; 640 68 → 69 (8 → 7). À 0,15 : 512 68 → 69 (15 → 12) ;
   640 71 → 73 (14 → 12). Avec réduction caméra, 640 : 67 → 67 (0,25), 69 → 68 (0,15). « Union » : 512 63 → 67 mais
   vides 10 → 15 ; 640 68 → 69, vides 8 → 10.
5. **Coût.** Une passe NPU de plus (≈ +200 ms, POSÉ), prétraitement miroir, décodeur C++ à modifier (parité
   `make check-decoder`).
6. **Gain.** −1 à +2 boîtes sur 97 (moyenne) : dans le bruit.
7. **Verdict.** Dernier rang (moyenne) ; écartée (union : fausses alarmes ×1,5).
8. **Non essayé.** TTA en int8 TOSA sur 1 006 images (critère E4 : ≥ +3 boîtes et vides ≤ sans TTA), C++.

## F. Imagette du classifieur en 160

1. **Idée.** Plus de pixels dans l'imagette pour la texture du pelage (REQ-106 ; piste 3 « 160 × 160 »).
2. **Implémentation.** Classifieur MobileNetV2-0.5 en 160, sans classe « fond » ; mesures `artifacts/nuit_jour/clsgros-050-160-kl40.json`. Pas de firmware.
3. **Banc.** Top-1 int8 : iNat, Missouri nuit (201 imagettes), Missouri jour (45 imagettes) (PC).
4. **Résultats.** iNat 83,1 → 86,6 % (+3,5) ; nuit 64,2 → 58,7 % (−5,5) ; jour 82,2 → 75,6 % (−6,7). En flottant, nuit
   63,2 → 63,7 %.
5. **Coût.** HE ≈ 130 ms avec 5 imagettes (POSÉ : Vela HE 9,3 ms contre 6,1 ms en 128) ; arène 402 Kio sur 512 ; MRAM 691 Kio.
6. **Gain.** +3,5 pt sur iNat seulement, perte de nuit.
7. **Verdict.** Non concluante : la perte de nuit vient de l'int8 ; pas de version avec classe « fond ».
8. **Non essayé.** E5 : recette `fond12` en 160 avec calibration contenant des images de nuit ; vote à 1 img/s.

## G. Classifieurs plus gros : MobileNetV2-0.75 en 128 et MobileNetV2-1.0 en 224

1. **Idée.** Piste 3 : « largeur 0,75 ; 160 × 160 ; plus de données ; distillation plus longue ; QAT ».
2. **Implémentation.** Entraînement du 0,75 en échec ; export Vela seulement. Pas de branche relevée.
3. **Banc.** Vela HE (PC). Aucun top-1.
4. **Résultats.** 0,75 : Vela HE 10,53 ms par inférence (PC), arène 484 Kio, MRAM 1 428 Kio. 1.0 en 224 : aucun top-1 sur nos
   espèces ; Vela HP 12,1 ms (`AGENTS.md`).
5. **Coût.** 0,75 : ≈ 140 ms au HE (POSÉ) ; l'image HE (≈ 1 583 Kio) dépasserait les 1 495 Kio disponibles depuis
   `0x80300000`. 1.0 en 224 : ≈ 400 à 500 ms (POSÉ), arène 1,44 Mio contre 512 Kio au HE.
6. **Gain.** Aucune preuve de gain.
7. **Verdict.** 0,75 non prioritaire (pas de poids pré-entraînés dans timm, entraînement depuis zéro) ; 1.0 en 224 écarté.
8. **Non essayé.** Entraînement du 0,75 avec un autre point de départ ; HE déplacé à `0x80200000`. QAT : non relevé.

## H. Prétraitement filtré au lieu du bilinéaire du SDK

1. **Idée.** Réduction filtrée (type Pillow) plutôt que le bilinéaire sans filtre de la caméra.
2. **Implémentation.** Mesure seulement (option `--camera` contre Pillow de `eval_camera_traps.py`).
3. **Banc.** Flottant, 1 006 images (PC).
4. **Résultats.** Écart Pillow − caméra : 512 +2 boîtes sur 24–48 et +4 en global ; 640 +1 et +7 ; mais vides +8 et +7.
5. **Coût.** ≈ +10 à 20 ms (POSÉ, filtre boîte en Helium) ; perd l'identité à l'octet avec la voie actuelle.
6. **Gain.** Borne haute ≤ 1 pt global, payée en fausses alarmes.
7. **Verdict.** Écartée.
8. **Non essayé.** Implémentation Helium du filtre, référence TOSA à refaire.

## I. Tuiles 2×512 et 2×2 (piste 27)

1. **Idée.** Découper 1280×720 en tuiles de 512 chevauchantes (SAHI-like, Akyon et al., arXiv:2202.06934) : +5 à +7 pt
   attendus (POSÉ, tiré d'un jeu aérien).
2. **Implémentation.** Branche `exp/tuiles`, script `scripts/detector/eval_tuiles.py`.
3. **Banc.** 50 images (1 sur 3 du sous-jeu 150 ; 36 boîtes de 24–48 px), int8 TOSA, seuil 0,25 ; PC. Sorties
   `artifacts/res/ct150-tuiles-s50-{G4,G4P}.json`.
4. **Résultats.** 512 seul : global 59,0 %, 24–48 px 58,3 % (21/36), vides 3/12, 0,11 animal en trop/image. G4 (4 passes) :
   56,4 %, 58,3 % (21/36), 2/12, 0,29. G4P (5 passes) : 61,5 %, 61,1 % (22/36), 4/12, 0,37.
5. **Coût.** NPU 416 ms (G4) et 520 ms (G4P) contre 104 ms ; ≈ 2 img/s.
6. **Gain.** 0 pt (G4) ; +2,8 pt (une boîte) pour G4P.
7. **Verdict.** Abandon (critère +5 pt non atteint). Les images du jeu font 2048×1536 ou 1920×1080 : deux tuiles côte à
   côte n'ajoutent pas de résolution ; seule la grille 2×2 (zoom ≈ 1,8) en ajoute. Cela confirme que les petits animaux
   manqués ne le sont pas faute de pixels seulement.
8. **Non essayé.** 1×3 (même échelle que la passe 1) ; la version 2×512 sur 1280×720 de la caméra n'a pas été mesurée ;
   effectif de 50 images : ±1 boîte = ±2,8 points.

## J. Deux passes : plein champ 512 + zoom natif (piste 29)

1. **Idée.** Zoom natif (×2,5) sur les zones douteuses (score entre 0,15 et 0,25) seulement, pour garder la cadence.
2. **Implémentation.** Branche `exp/deux-passes` (`535c685`), `scripts/detector/eval_deux_passes.py`.
3. **Banc.** 150 images Missouri, int8 TOSA, seuil 0,25 (PC). Sorties `artifacts/res/ct150-2passes-{A,B,C}.json`.
4. **Résultats.** Référence 512 : global 62,5 %, 24–48 px 62,9 % (61/97), vides 10/49. A : 63,5 %, 63,9 % (62/97), 10/49,
   passes 2 : 11,3 %. B : identique à A. C : 64,4 %, 65,0 % (63/97), 10/49, 17,3 %.
5. **Coût.** NPU moyen 115,8 ms (A, B) et 122,0 ms (C) contre 104 ms.
6. **Gain.** +1,0 pt (A/B), +2,1 pt (C) : 1 à 2 animaux sur 97.
7. **Verdict.** Abandon (critère +3 pt non atteint). Cause : les animaux manqués n'ont le plus souvent aucune détection,
   même faible, qui déclencherait le zoom.
8. **Non essayé.** Zoom systématique (tuiles, coût NPU ×2 ou plus) ; recadrage de 768 px natif ; plusieurs recadrages.

## K. Augmenter artificiellement la résolution (proposée par l'humain le 2026-12-20)

1. **Idée.** Réduire puis réagrandir l'image, ou super-résolution, pour donner plus de pixels aux petits animaux.
   Proposée par l'humain le 2026-12-20.
2. **Implémentation.** Aucune. **Non mesurée en tant que telle** : aucun script, branche ni banc dédié.
3. **Banc.** Aucun. Raisonnement à partir des pistes I et J (PC) et de la chaîne caméra.
4. **Résultats.** Aucun. Éléments d'argumentation :
   - la caméra du kit livre 1280 × 720 ; la carte garde le carré central de 720 px et le réduit (bilinéaire) à 512 ou
     640 : le 640 est donc une réduction, pas un agrandissement ; il n'y a pas de résolution à « rendre » à ce stade ;
   - l'essai des tuiles 2×2 (agrandissement ×1,8 avec de vrais pixels, images de 2048 × 1536) n'a rien gagné (0 pt en G4,
     +2,8 pt = une boîte en G4P, PC, 50 images) ; la caméra, avec ses vrais pixels limités, serait un cas moins favorable ;
   - la piste 29 montre que les animaux manqués n'ont le plus souvent aucune détection, même faible ;
   - une super-résolution apprise invente des textures, ajoute un modèle sur le NPU, et aucune donnée du MT9M114 n'est
     disponible pour l'entraîner.
5. **Coût.** Non relevé (un modèle de plus sur le NPU ; pas de chiffre).
6. **Gain.** Non mesuré ; jugé sans gain d'après I et J.
7. **Verdict.** Non essayée, jugée sans gain. Ce jugement est un raisonnement, pas une mesure.
8. **Non essayé.** Tout : réduire puis réagrandir sur le banc Missouri, super-résolution apprise, entraînement sur données MT9M114.

## L. Entrée 16:9 non carrée (piste 12)

1. **Idée.** La caméra est en 16:9 : une entrée 512×288 (ou 640×352) évite de calculer sur des bandes vides (`AGENTS.md`).
2. **Implémentation.** Export ONNX non carré ; branche `exp/entree-16x9` d'après `PISTES.md` ; non relevé dans le détail
   (la branche `exp/det640` mentionne « Entrées rectangulaires »).
3. **Banc.** Pièges photo, flottant (PC), `notes/2026-12-16-resolution-416-512.md`.
4. **Résultats.** 512×288 : 47,7 % des animaux de 24–48 px, contre 50,5 % pour le 416 carré.
5. **Coût.** Non relevé.
6. **Gain.** Aucun en flottant.
7. **Verdict.** Non retenue ; en int8 non mesuré.
8. **Non essayé.** Mesure en int8 et sur la carte ; 640×352.

## M. Filtre ou égalisation des images sombres (piste 32)

1. **Idée.** Gamma, égalisation d'histogramme, CLAHE avant la chaîne ou sur l'imagette pour les images de nuit.
2. **Implémentation.** Branche `exp/filtre-sombre` (fusionnée) ; `src/mountain/filtre_sombre.py` ; options
   `--filtre`/`--declencheur` de `eval_camera_traps.py` ; note `notes/2026-12-19-filtre-images-sombres.md`.
3. **Banc.** int8 TOSA, `fond12` MAX, miroir, m = −8 : 201 imagettes de nuit, 45 de jour, 24 séquences (PC).
4. **Résultats.** Détecteur : nuit 64,2 % sans filtre, aucun filtre ne fait mieux (étirement +2 boîtes 24–48 px, −2 vides :
   bruit). Imagette, top-1 nuit : 59,2 % (aucun), 66,2 % (égalisation), 64,7 % (étirement) ; vrais animaux rejetés à
   tort 22,9 / 10,4 / 13,4 % ; fausses détections rejetées 16/18, 12/18, 14/18 ; jour inchangé (71,1 %).
5. **Coût.** ~7 ms/image (POSÉ) pour le détecteur ; coût HE/HP de l'égalisation non mesuré.
6. **Gain.** +7,0 pt de top-1 de nuit, dans l'IC95 du « sans filtre » ; vient surtout du lièvre et de l'écureuil.
7. **Verdict.** Détecteur 🔴 ; imagette 🔴 : l'égalisation fait rejeter 4 fonds de plus (16→12/18), 18 boîtes seulement, banc
   Missouri non élargissable.
8. **Non essayé.** Augmentation à l'entraînement (piste 31, `exp/augment-nuit`, en cours à la date des sources), banc IR élargi.

## N. Capteur VGA / capteur réduit (option A, pistes 47)

1. **Idée.** Programmer le MT9M114 pour sortir 512×288 ou 640×480 : −28 ms de tour et 1,3 Mo de SRAM0 [POSÉ]
   (`PISTES.md` §« Capteur réduit »). Idée du porteur (caméra reconfigurée, CLAUDE.md §2).
2. **Implémentation.** Branches `exp/camera-vga` (commit `06c155f` d'après `TABLEAU.md`), `exp/capteur-reduit-sim`.
   Spécification `notes/2026-12-19-spec-capteur-reduit.md` ; 4 registres AE/AWB à écrire (`0xC918`, `0xC91A`, `0xC920`,
   `0xC922`).
3. **Banc.** Carte, scène vide (MESURÉ) ; simulation sur PC (SIMULÉ).
4. **Résultats.** VGA 416 : tour 79,17 ms ; VGA 320 : 82,31 ms ; v6.3 en 512 : 109,7 ms (`TABLEAU.md`, 2026-12-19 20:18),
   **image noire** dans les deux. Plafond 416/320 ≈ 79,5 ms (MESURÉ, `annexe-rapide.md`) alors que le capteur est
   programmé à 33,3 ms par trame. Simulation PC : aucun rappel exploitable.
5. **Coût.** I2C et 4 registres ; filtre du scaler non documenté ; 10 premières trames à écarter [POSÉ].
6. **Gain.** Nul sur le tour : le redimensionnement coûte au prorata des pixels de sortie ; après le double tampon (v6) il
   est de toute façon caché sous le NPU. Reste l'intérêt mémoire (1,3 Mo de SRAM0).
7. **Verdict.** Suspendue (cycle 115). Cause : plafond issu de l'enchaînement capture/redimensionnement, non du capteur.
8. **Non essayé.** Rejugement avec éclairage (`@@HUMAIN`, `annexe-rapide.md`) ; la sortie 512×288 ; usage pour la mémoire.

## O. P1b : passe Aidge Rescale (piste 44)

1. **Idée.** Réduire les 60 Rescale du détecteur (22,8 ms, 22,5 % de Vela 5.1) en composant les tables SiLU (P1 aplatit les
   Concat, P1b compose la table dans la `QuantizedSiLU` qui la produit) ; règle d'une échelle unique autour des Concat
   (LiteRT/ExecuTorch).
2. **Implémentation.** Branche `exp/passe-rescale` ; `scripts/npu/concat_table.py`, `silu_table.py` ; plan
   `notes/2026-12-19-plan-passe-rescale.md`. Exact à l'octet par construction.
3. **Banc.** Vela 5.1.0 (PC) puis carte (v6, MESURÉ) ; rejeu 48.
4. **Résultats.** Vela : 101,24 → 87,74 ms (P1 seul) → 86,92 ms (P1+P1b, gain de P1b 0,82 ms, PC). Carte : `npu_ms` 106
   contre 105, tour 110,05 ms, 8,97 img/s, rejeu 48 identique 58/58 (MESURÉ, `TABLEAU.md` 2026-12-19 11:53).
5. **Coût.** 1,5 jour (+1 jour pour le groupe A) [POSÉ].
6. **Gain.** −14,3 ms estimés par Vela (PC) ; 0 mesuré sur la carte (+1 ms).
7. **Verdict.** Mise de côté. Cause non établie : hypothèse qu'une passe TABLE coûte autant qu'une passe RESCALE sur le NPU
   réel ; le profilage PMU n'a pas été fait (coût jugé trop élevé avant le gel).
8. **Non essayé.** Profilage PMU ; P2 à P5 (non exacts, nouveau rappel Missouri ≈ 3,7 h chacun).

## P. Vela 5.2 (piste 37 bis)

1. **Idée.** Estimation PC de 71,42 ms (−29,8 ms) pour le détecteur 512 (`notes/2026-12-19-prospection-3.md`).
2. **Implémentation.** Branche `exp/vela52` ; export compilé par Vela 5.2.
3. **Banc.** Carte, `npu_ms` (MESURÉ), rejeu 48 ; `artifacts/mesures/20261219-052744-detecteur-vela52.json`.
4. **Résultats.** Carte : 104 ms comme avec Vela 5.1 ; rejeu 58/58.
5. **Coût.** Non relevé.
6. **Gain.** 0 ms mesuré.
7. **Verdict.** Écartée : gain d'estimateur, pas du flux de commandes (mêmes opérateurs, flux quasi identique).
8. **Suite.** Vela 5.3.0 (piste 45) : comparée le 2026-12-31, même conclusion (fiche AA).

## Q. Vela A3 (poids en SRAM) et A6 (Concat) (piste 37)

1. **Idée.** A3 : copier les poids en SRAM pour éviter les lectures MRAM ; A6 : supprimer les MemoryCopy des Concat.
2. **Implémentation.** Vela 5.1.0 sur `exports/npu/exp-resolution-2026-12-16-sq512/model.tosa`, commit `69320cf`, note
   `notes/2026-12-19-vela-placement.md`. Pas de branche.
3. **Banc.** Estimation Vela (PC).
4. **Résultats.** A3 : 101,24 ms (poids MRAM) contre 101,13 ms (poids SRAM) ; A6 : MemoryCopy 0,16 ms (0,2 %).
5. **Coût.** Non relevé.
6. **Gain.** 0,11 ms et 0,16 ms, sous le seuil d'adoption de 5 ms.
7. **Verdict.** Abandonnées. Cause : détecteur limité par le calcul NPU (28,5 M cycles NPU sur 40,5 M), pas par les poids
   (954 k cycles MRAM, recouverts) ; Concat n'est pas un opérateur NPU. Le constat utile : 60 Rescale (22,8 ms) et 2 MatMul
   du PSA (35,5 ms).
8. **Non essayé.** Rescale et PSA : la passe Aidge (O) n'a rien donné sur la carte ; PSA : réentraînement interdit
   (CLAUDE.md §10).

## R. Miroir MVE côté HE (piste 49)

1. **Idée.** Miroir et conversion int8 de l'imagette en Helium au HE : −9 à −10 ms sur `classify_us` [POSÉ].
2. **Implémentation.** Branche `exp/he-helium` (`da1228b7`) ; `cpp/dual_mailbox/he_fast_preprocess.cpp` ;
   `-DDUAL_HE_MIRROR_MVE=OFF` par défaut (conversion seule : `DUAL_HE_FAST_PREPROCESS`).
3. **Banc.** Carte, moyenne sur 48 images (MESURÉ, cycles 99 et 106).
4. **Résultats.** Conversion seule : `classify_us` 86,65 → 82,70 ms, adoptée (v6.2, −3,95 ms). Avec miroir MVE : le HE
   fige dans `ethosu_wait`, sans faute NPU signalée.
5. **Coût.** Non relevé.
6. **Gain.** Miroir MVE : aucun (gel). Conversion : −3,95 ms (sous les −9/−10 ms posés).
7. **Verdict.** Miroir MVE exclu, cause inconnue.
8. **Non essayé.** Diagnostic du gel du HE avec le miroir MVE.

## S. Affichage LCD en Helium (piste 34)

1. **Idée.** Blit LCD de 17 ms (26 cycles/pixel) à 3–4 ms en Helium ; gain visé −13 à −14 ms [POSÉ], puis « ≤ ~12 ms » (note
   erronée du cycle 134).
2. **Implémentation.** Non commencée (`exp/affichage-helium`).
3. **Banc.** Diagnostic `notes/2026-12-20-contention-npu-v66.md`.
4. **Résultats.** En 512, le travail du HP sous le NPU (69 ms) ne déborde pas ; gain 0. En Rapide 416 : NPU ~70 ms contre
   68,7 ms de travail.
5. **Coût.** F à M [POSÉ].
6. **Gain.** 0 ms en 512 ; au plus de l'ordre de 1 ms en Rapide 416 [POSÉ].
7. **Verdict.** Déclassée (cycle 137). Cause : le ralentissement du NPU venait de la contention d'arène du HE en SRAM1
   (piste 52, adoptée), pas du travail du HP.
8. **Non essayé.** Tout.

## T. Énergie et mode piège photographique (piste 18, REQ-034)

1. **Idée.** Estimer la consommation (≤ 150 mW, POSÉ) et ajouter un mode de veille (PIR, réveil).
2. **Implémentation.** Aucune ; estimation POSÉE `notes/2026-12-20-estimation-energie.md`.
3. **Banc.** Aucun (pas d'instrument ; décision du 2026-12-16).
4. **Résultats.** Estimations POSÉES (facteur 2 d'incertitude) : continu à 9 img/s 65–115 mW puce seule, 115–265 mW avec
   caméra ; 1 img/s avec veille ≈ 25–70 mW ; réveil PIR ≈ 2–8 mW. Chiffres Alif : STOP 1,7 µA, 18 à 27 µA/MHz.
5. **Coût.** Non relevé.
6. **Gain.** Non mesuré.
7. **Verdict.** Abandonnée par décision humaine du 2026-12-20 : mode piège non implémenté, énergie retirée du rapport,
   REQ-034 « non mesurée ».
8. **Non essayé.** Mesure de puissance, modes de veille.

## U. `DUAL_PATCH_HASH` désactivé (piste 42)

1. **Idée.** FNV-1a sur chaque imagette (HP puis HE) : −2,5 ms HP et −6 à −8 ms HE avec 5 animaux [POSÉ].
2. **Implémentation.** Branche `exp/recadrage-helium` (`ce4b96f9`, v6.5) ; `-DDUAL_PATCH_HASH=OFF` par défaut.
3. **Banc.** Selftest 5 animaux, carte (MESURÉ).
4. **Résultats.** HE 82,8 → 84,8 ms ; `e2e_us` 272,9 → 264,3 ms (ensemble de la v6.5) ; hachage coûtait ~2,5 ms HP.
5. **Coût.** Perte du contrôle d'intégrité HP → HE en nominal (aucune erreur relevée).
6. **Gain.** Aucun côté HE ; −9,4 ms de tour pour la v6.5 en bloc, grâce au recadrage.
7. **Verdict.** Désactivé par défaut ; adoptée en tant que réglage, mais le retrait du hachage seul n'apporte rien au HE.
8. **Non essayé.** Somme Helium à la place du FNV-1a.

## V. Seuil de détection 0,15 (piste 50)

1. **Idée.** Abaisser le seuil de 0,25 à 0,15 avec le rejet `fond12`.
2. **Implémentation.** Mesure seulement (`notes/2026-12-19-seuil-et-rejet.md`).
3. **Banc.** Missouri 1 006 images et rejeu 48 (PC).
4. **Résultats.** 433 contre 434/685 animaux ; 24–48 px 40 contre 41/97 ; vides 28 contre 38/329 ; chaîne du rejeu 0,8125
   contre 0,8333.
5. **Coût.** 0 ms HP ; HE +1 à 2 imagettes.
6. **Gain.** +1 animal pour 10 fausses alertes de plus.
7. **Verdict.** Écartée, 0,25 gardé (écarts d'une boîte, PC).
8. **Non essayé.** Mesure sur la carte.

## W. Capture en mode continu (piste 36)

1. **Idée.** Éviter le redémarrage mono-image de la capture (~−40 ms annoncé, périmé).
2. **Implémentation.** Aucune ; analyse du HAL (`notes/2026-12-19-prospection-chaine.md`, Q2).
3. **Banc.** Lecture du code.
4. **Résultats.** `hal_camera_configure()` refuse `HAL_CAMERA_MODE_CONTINUOUS`.
5. **Coût.** Non relevé.
6. **Gain.** ≈ 1 ms [POSÉ] depuis le double tampon.
7. **Verdict.** Rétrogradée.
8. **Non essayé.** Tout.

## X. Rejet « espèce inconnue » par marge (piste 20)

1. **Idée.** Ne pas nommer au hasard un animal hors liste : seuil sur la marge top-1 − top-2.
2. **Implémentation.** Aucune dans le firmware ; `artifacts/rejet_inconnus/terrain03-kl40.json`.
3. **Banc.** 630 imagettes Missouri hors alpes10 (PC).
4. **Résultats.** AUROC 0,811 ; marge ≥ 6 codes : 17,3 % des inconnus rejetés pour 4,4 % de connus rejetés, top-1 connu
   83,8 % (−1,7 pt).
5. **Coût.** 0 (calcul en entiers) ; non mesuré sur carte.
6. **Gain.** 1 inconnu sur 6 rejeté.
7. **Verdict.** Reportée : non intégrée, seuil choisi sur le test lui-même. La classe « fond » (piste 30, `fond12`) l'a remplacée.
8. **Non essayé.** Jeu d'inconnus plus large (humains, véhicules), calibration séparée.

## Y. `terrain05` (piste 16)

1. **Idée.** Plus d'augmentation « terrain » (0,5) que `terrain03`.
2. **Implémentation.** Classifieur ; note `notes/2026-12-16-classifieur-regenere-et-augmentation-terrain.md`.
3. **Banc.** Test alpes10, nuit 201 images (PC, int8).
4. **Résultats.** 83,6 % sur le test, 63,2 % de nuit, contre 84,6 % et 64,2 % pour `terrain03`.
5. **Coût.** Non relevé.
6. **Gain.** Aucun.
7. **Verdict.** Abandonné.
8. **Non essayé.** Non relevé.

---

## Z. Trame fraîche (piste 43)

1. **Idée.** Capturer l'image juste avant de lancer le NPU, pour qu'elle soit plus récente (latence, pas cadence).
2. **Implémentation.** Modèle de la boucle du HP, `scripts/bench/simuler_tour_hp.py`. Pas de firmware.
3. **Banc.** SIMULÉ, calé sur cinq durées MESURÉES (écart maximal 0,2 ms) avec une seule inconnue, la période de la caméra : 39,8 ms, et
   non les 33,3 ms programmées.
4. **Résultats (512, scène vide).** v6.7 : tour 109,7 ms, image vieille de 136 ms quand le NPU démarre. Ordre de la fiche : 119,4 ms et 56 ms.
   Caméra lancée d'abord, puis recadrage et affichage pendant qu'elle travaille : 109,7 ms et 59 ms.
5. **Coût.** Marge de 2 ms sous le NPU au pire cas, en scène vide ; elle disparaît si la période de la caméra atteint 41 ms.
6. **Gain.** −77 ms d'âge d'image, cadence inchangée.
7. **Verdict.** Non adoptée : code gelé, marge trop juste, gain petit devant REQ-003 (230,7 ms MESURÉS pour 1 000 permis).
8. **Non essayé.** Mesure de la période VSYNC sur la carte.

## AA. Vela 5.3 (piste 45)

1. **Idée.** Estimation de 71,43 ms contre 101,24 ms pour le détecteur 512.
2. **Implémentation.** `scripts/npu/comparer_vela.py` : même `.tosa` compilé par les versions 5.1.0, 5.2.0 et 5.3.0.
3. **Banc.** PC : flux de commandes du NPU comparés commande par commande.
4. **Résultats.** 512 : 2 648 commandes sur 2 689 identiques à la 5.1.0 ; 416 : 1 943 sur 1 989. `Rescale` : 60 → 60 et 61 → 61. Les 2 046
   commandes de *pooling* du 512 sont toutes identiques, leur temps estimé est pourtant divisé par deux.
5. **Coût.** Une demi-journée sur PC, aucun flash.
6. **Gain.** Aucun attendu sur la carte.
7. **Verdict.** Abandonnée : c'est surtout le modèle de coût qui a changé, 98 % des commandes du NPU sont les mêmes. Même conclusion que la
   5.2, mesurée sur la carte (P).
8. **Non essayé.** Mesure de la 5.3 sur la carte, jugée inutile.

## Ce qui demande encore la carte ou la caméra

- Mode réduit du capteur (15, 47), banc avec de vraies prises de vue (17), mesure préalable à la trame fraîche (43).
- Deux options de robustesse écrites et testées au simulateur, désactivées par défaut : `DUAL_HE_RESYNC` et `DUAL_CAMERA_DELAI_MS`.
- Détail et protocole : `notes/2026-12-31-cloture-pistes.md`.

## Contradictions et lacunes relevées

Contradictions relevées au cycle 147 et corrigées au cycle 148 dans `PISTES.md`, `PLAN.md` et l'annexe Rapide :

- **P1b / piste 44** : nommée désormais « P1/P1b », branche `exp/passe-rescale`. Les 86,92 ms sont ceux de « P1+P1b » (P1 seul 87,74 ms, gain de P1b 0,82 ms, PC, `03ecdbe`) ; la mesure carte (`npu_ms` 106 contre 105) porte sur `14979cc` ; tête de branche `da76099`.
- **Option A (VGA)** : les trames à 0 ne sont pas un résultat de l'option ; la scène était noire même en 1280 × 720 (v6.3, éclairage). L'option n'a pas été jugée sur l'image. Le « gain attendu nul » reste un motif distinct.
- **Rapide 416, codes** : deux références. 52/58 contre la référence reclassée par `comparer_rejet_tosa.py --classifier exports/npu/fond12-2026-12-16-he --marge -8` (écarts de recadrage de 4 à 12 codes) ; 58/58 décisions, espèces et codes contre `ref_tosa_fond12_m8_416_miroir_c126.json`. Les deux sont vrais.
- **Piste 51** : suspendue avec le 640 (écrêtage non essayé). L'int8 n'abîme pas les grands plans en 512 ; cas isolé : plan de 508 px, logit 4,0 → 0,25.
- **Piste 28** : « E1 passée, gain effacé par le rejet du fond à l'étape E2 » ; clos au cycle 148 (E3 mesuré sur la carte, non adopté). Le « 70,1 % contre 65,0 % » (flottant, 150 images) et le « 61 → 67 » de l'annexe (flottant, 1 006, caméra) sont d'autres jeux : à ne pas mélanger.
- **Piste 27** : la branche est `exp/tuiles` (git) ; `PISTES.md` corrigé.

- **Données manquantes** : coût de la piste 12 en ms, du 544 en int8, du filtre sombre sur
  la carte, de `terrain05` détaillé.
