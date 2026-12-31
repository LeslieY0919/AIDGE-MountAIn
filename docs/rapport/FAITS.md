# Dossier de faits pour le rapport final (cycle 59)

Date : 2026-12-16. Aucune prose de rapport : uniquement des faits, chacun avec son **étiquette** et sa **source**.
Étiquettes : **MESURÉ** (carte, firmware identifié) · **PC** (ce poste : référence TOSA int8, flottant GPU, estimation Vela) · **SIMULÉ** · **POSÉ** (hypothèse).
Les « Vela » sont des estimations (étiquette PC). Aucun chiffre n'a été recalculé ni inventé ; une somme ou un écart calculé ici est marqué « calculé ».
Sources abrégées : `TAB §x` = `artifacts/mesures/TABLEAU.md`, section x ; `AGENTS` = AGENTS.md ; `PISTES §n` = `docs/autopilote/PISTES.md` ; `PLAN` = `docs/autopilote/PLAN.md` ; `N:` = fichier de `notes/`.
Les jeux d'évaluation sont distincts (ne pas comparer deux lignes de jeux différents) :
**banc 586** = 586 images iNaturalist de test (chaîne complète) ; **Missouri 1006** = pièges photo annotés (685 animaux, 329 vides) ; **sous-jeu 150** = 150 images de Missouri enrichies en petits animaux (97 boîtes de 24–48 px, 49 vides, graine 20261216) ; **48 images** = rejeu carte.

## 1. Exigences

Statuts : **tenue** / **non tenue** / **non mesurée** / **partielle**. Configuration courante : détecteur 512 carré (HP) + classifieur `fond12` (HE), rejet à marge −8, bi-cœur pipeliné.

### 1.1 Exigences prioritaires

| REQ | Cible | Statut | Valeur obtenue | Étiq. | Source |
|---|---|---|---|---|---|
| REQ-002 | entrée ≥ 320×320 | tenue | 512×512 par défaut (HP) | MESURÉ | TAB §resolution-detecteur (2026-12-16 10:52) ; AGENTS « Bi-cœur » |
| REQ-003 | ≤ 1 000 ms / image | tenue | 5 animaux : `e2e_us` 320 ms en moyenne, 331 ms au plus (fond12 : moy. 320, max 331) ; scène vide : tour 182,7 ms | MESURÉ | TAB §bicoeur-512-fond12 (18:01, 18:02) ; AGENTS « fond12 » |
| REQ-006 | ≥ 1 img/s | tenue | 9,06 img/s sur la v6.3 (109,65 ms inchangé de la v6.4 à la v6.7) en 512 (scène vide), 12,53 img/s en 416 « Rapide » (v6.7) ; version d'origine du 512 : 5,4 img/s (scène vide), 4,58 img/s (5 animaux) | MESURÉ | TAB §bicoeur-512-fond12 (18:01, 18:02) ; AGENTS « v6.3 », « Rapide 416 sur v6.7 » |
| REQ-012 | ≤ 5 détections / image | tenue | 5 animaux traités sur l'image d'essai (selftest), 146 demandes / 146 réponses, 0 perte ; limite de 5 aussi dans le rejeu (`max-per-class 5`) | MESURÉ | AGENTS « Latence 0 / 5 animaux » ; TAB §resolution-detecteur (10:52) |
| REQ-016 | top-1 ≥ 80 % | tenue | top-1 int8 `fond12` 83,7 % (85,0 % avec miroir, celui du firmware), test 10 espèces ; `terrain03` 84,59 % (flottant 85,39 %) | PC | PISTES §30 (verdict fond12) ; TAB §classifieur-terrain03, §rejet-fond (17:35) |
| REQ-017 | rappel ≥ 70 % | tenue, sous réserve | banc 586 : animal retrouvé 88,91 % (512 + fond12) ; Missouri 1006, 416 int8 : 79,6 % ; sous-jeu 150 (enrichi en petits), 512 : 62,5 % ; 512 int8 sur Missouri 1006 : **81,31 %** (flottant GPU 83,21 %) [PC, TAB §ct1006-tosa-int8-512] | PC | TAB §rejet-fond (17:41), §reference-pieges-photo, §res (08:05), §resolution-pieges-flottant-sq512 |
| REQ-018 | perte int8 ≤ 5 pts | tenue (proxy, pas un mAP) | rappel du détecteur 416, int8 contre flottant : 95,23 % contre 96,37 % (−1,1 pt, calculé) ; détecteur officiel 320, 296 images : 91,6 % int8 contre 93,2 % flottant (−1,6 pt, calculé) ; détecteur 512, Missouri 1006 : 81,31 % int8 contre 83,21 % flottant (−1,9 pt global, −2,1 pts sur 24–48 px, calculé ; proxy de rappel à seuil 0,25, pas un mAP) | PC | TAB §socle (02:58) ; AGENTS « Précisions et rappels » |
| REQ-019 | poids int8 | tenue | détecteur et classifieur exportés int8 (Aidge → TOSA → Vela) et exécutés sur la carte ; rejeu 48 images : 58/58 décisions identiques à la référence TOSA | MESURÉ | TAB §bicoeur-512-fond12 (17:58) ; AGENTS |
| REQ-020 | convolutions sur l'Ethos-U55 | tenue | `tout_sur_npu` = 1 pour les exports 416, 512, 640 ; sur carte : détecteur 512 en 104 ms de NPU (Vela : 101,2 ms) | PC (Vela) / MESURÉ (temps) | TAB §resolution-vela-sq512, §det640-export-vela ; TAB §resolution-detecteur (10:52) |
| REQ-024 | détecteur sur M55-HP | tenue | détecteur 512 sur HP, 104 ms | MESURÉ | TAB §bicoeur-512-fond12 (18:01) |
| REQ-025 | classifieur sur M55-HE | tenue | classification HE 88,05 ms pour 5 imagettes (miroir) | MESURÉ | TAB §bicoeur-512-fond12 (18:02) |
| REQ-026 | boîtes par mémoire partagée | tenue | aller-retour HP↔HE 3,7 µs en moyenne (min 3,5, max 4,0), 1 000 échanges, 0 erreur, 0 délai ; zone partagée 492 160 o en SRAM0 | MESURÉ | `artifacts/mesures/20261216-042648-bi-coeur.json` ; TAB §bi-coeur (04:26) ; AGENTS « Bi-cœur » |
| REQ-033 | boîte ≥ 24×24 px | partielle | rappel des animaux de 24–48 px : 62,9 % (61/97) en 512, 50,5 % (49/97) en 416, même sous-jeu 150 ; en 320, « une fois sur deux » | PC | PISTES §4 ; N:2026-12-16-resolution-416-512.md ; AGENTS |
| REQ-034 | ≤ 150 mW | **non mesurée** (aucun instrument disponible) | aucun instrument de mesure du courant (décision humaine 2026-12-16) ; l'optimisation d'énergie est abandonnée (décision humaine 2026-12-20) | POSÉ | N:2026-12-16-mesure-energie.md ; PLAN J4 |

### 1.2 Autres exigences de CLAUDE.md §6

| REQ | Statut | Valeur / remarque | Étiq. | Source |
|---|---|---|---|---|
| REQ-004 SRAM ≤ 8 Mo | tenue | arène détecteur 1 840 800 o (scène vide, 512) ; zone partagée 492 160 o ; image caméra 1280×720 RGB565 = 1,76 Mio (PISTES §23) ; total non relevé en un seul chiffre | MESURÉ / POSÉ (total) | TAB §resolution-detecteur ; AGENTS ; PISTES §23 |
| REQ-005 MRAM ≤ 4,5 Mo | tenue | images v2 : HP 2 028 880 o + HE 838 064 o = 2 866 944 o (somme calculée, §2.1 bis ; v1 : 2 866 576 o) ; `dual_mem_check.py` OK | MESURÉ | AGENTS « fond12 » |
| REQ-101 à 105 (budgets §2) | tenue (la correspondance REQ ↔ poste n'est pas lue dans les sources) | arène détecteur 1 840 800 o ≤ 2,5 Mo ; poids détecteur 1 645 Kio (Vela) ≤ 3 Mo ; poids classifieur `fond12` 683,3 Kio (Vela) ≤ 1 Mo ; arène classifieur : 258 Kio (Vela, alpes10) ≤ 512 Ko ; tampon capteur ≤ 1,5 Mo : **non tenu si image 1280×720 RGB565 pleine (1,76 Mio)**, contournement non documenté ici | PC (Vela) / MESURÉ (arène 512) | TAB §resolution-vela-sq512, §rejet-fond (17:35), §socle ; PISTES §23 |
| REQ-007 redimensionnement | tenue | prétraitement 9 ms (512) | MESURÉ | TAB §resolution-detecteur (10:52) |
| REQ-008/009 boîtes et scores | tenue | rejeu 48 images : 0 octet de différence avec TOSA 512 + terrain03 | MESURÉ | TAB §resolution-detecteur (10:52) |
| REQ-010/011 seuil 0,25 / NMS 0,45 | tenue | seuil 0,25 utilisé dans toutes les mesures du §2 ; 0,30 évalué (−2 points sur 24–48 px en 416, PC) | PC | N:2026-12-16-resolution-416-512.md |
| REQ-013 imagette | tenue | recadrage HP 23,9 ms pour 5 imagettes (4,7 ms par animal en 416 + 5 espèces) | MESURÉ | TAB §bi-coeur ; AGENTS |
| REQ-014 espèce par imagette | tenue | espèce juste si retrouvé : 90,79 % (banc 586, 512 + fond12, PC TOSA) | PC | PISTES §30 (cycle 53) |
| REQ-015 enchaînement | tenue | pipelining HP/HE, `hp_stalls` 0, `hp_dropped` 0 | MESURÉ | TAB §bicoeur-512-fond12 |
| REQ-021/022 affichage annoté, nom d'espèce | tenue (validation à l'œil) | validé par l'humain le 2026-12-16, images HP `1c834a50` / HE `fab86c6b` ; l'espèce affichée est celle de l'image N−1 | MESURÉ (visuel) | PLAN J4 |
| REQ-023 temps sur console | partielle | temps lus par la J-Link (`g_stats`, `g_chain`) ; console UART2 demande de déplacer les cavaliers J15 (geste humain) ; statistiques locales sur console encore à faire | – | AGENTS ; PLAN J4 |
| REQ-027 ONNX fp32 en entrée | tenue | chaîne d'export `alif-aidge-export` ; non mesurée comme telle | – | AGENTS |
| REQ-028 binaire par commande unique | tenue | une commande reconstruit les images livrées : `source scripts/board/env.sh && bash scripts/dev/construire_livraison.sh` (environ 7 min, 415 s mesurées le 2026-12-20) ; elle construit HP 512, HP 512 selftest, HE, HP 416 et HP 416 selftest, compare taille et sha256 à l'archive (5 sha identiques) puis lance `dual_mem_check.py` sur les couples HP 512 + HE et HP 416 + HE (aucun recouvrement) ; code 0 si tout passe | MESURÉ | `docs/LIVRAISON.md` §2 |
| REQ-029 programmation par SETOOLS / PRG USB | tenue | flash par `carte.py flasher` ; environ 75 s par flash (SDK) | MESURÉ | AGENTS « Flash » |
| REQ-030 AGPL v3 | non vérifiée | dépend de la licence d'Ultralytics ; voir §5 | – | CLAUDE.md §2 |
| REQ-031 50 à 100 000 lux, REQ-032 −10 à +40 °C | non mesurées | aucun banc de lumière ni de température ; J4 non fait | – | PLAN J4 |
| REQ-035 reprise NPU < 2 s | tenue pour le HE (v6.3) ; HP repris en 2,24 à 2,28 s (v6.4, attente de 2 s voulue) ; **non tenue si la caméra devient muette** | 10/10 resets du HE seul en 0,64 s au plus ; 5/5 fautes d'inférence du HP ; caméra muette : le HP attend sans limite, corrigé par une option OFF par défaut (`DUAL_CAMERA_DELAI_MS`) | MESURÉ ; caméra : SIMULÉ | §2.4 ; `notes/2026-12-31-cloture-pistes.md` |
| REQ-036 init caméra < 3 s | non mesurée | `board::camera_init` appelé au démarrage (`cpp/pipeline_runner/main.cpp`), non chronométré ; aucun journal dans `artifacts/mesures/` | – | code |
| REQ-108/109 256 / 128 MAC, REQ-110/111 400 / 160 MHz | tenue (matériel) | U55-256 sur HP, U55-128 sur HE ; fréquences non revérifiées séparément | – | AGENTS « Matériel » |
| REQ-107 caméra 1280×720 | tenue (config. du kit) | MT9M114 en 1280×720 RGB565, configuration n° 2 | – | N:2026-11-17-contraintes-carte-et-kit.md |

## 2. Chronologie des configurations

Chaque ligne = un état de la chaîne. « – » = non relevé dans les sources. Étiquette entre crochets.

### 2.1 Détecteur (MDv6-YOLOv10-c officiel, sorties int8)

| Entrée | Détecteur (carte) | Arène (carte) | Cadence boucle | Rappel pièges Missouri 1006 (int8 / flottant) | Rappel 24–48 px | Vides signalées (int8 / flottant) | Source |
|---|---|---|---|---|---|---|---|
| 320 | 31,2 ms [MESURÉ] (43,3 avant `--silu-table`) | 722 592 o [MESURÉ] | 12,7 img/s [MESURÉ] | 75,6 / 76,5 % [PC] | ≈ 50 % (« une fois sur deux ») [PC] | 19,2 / 18,2 % [PC] | N:2026-12-09-resolution-dix-especes-miroir-vote.md ; AGENTS |
| 384 | 47,9 ms [MESURÉ] | 1 037 984 o [MESURÉ] | 9,3 img/s [MESURÉ] | 74,5 / 79,4 % [PC] | – | 17,9 / 22,8 % [PC] | idem |
| 416 | 59,0 ms [MESURÉ] | 1 217 184 o [MESURÉ] | 7,8 à 8,3 img/s [MESURÉ] ; bi-cœur T8 : tour 112 ms, 8,8 img/s [MESURÉ] | 79,6 / 80,3 % [PC] | 50 % (Missouri) ; 50,5 % (sous-jeu 150) [PC] | 23,7 / 29,2 % [PC] | idem ; TAB §reference-pieges-photo ; TAB §bi-coeur (05:58) |
| 512 | 104 ms [MESURÉ] (Vela 101,2) | 1 840 800 o [MESURÉ] | 5,4 img/s, tour 182 ms [MESURÉ] | **81,31 % int8** (557/685) / 83,21 % flottant GPU [PC, c62, 2026-12-17] ; sous-jeu 150 int8 : 62,5 % [PC] | **62,89 % int8** (61/97, ventilation réf. 416, Missouri 1006) / 64,95 % flottant (63/97) [PC] ; sous-jeu 150 : 62,9 % | **87/329 = 26,4 % int8** / 84/329 = 25,5 % flottant [PC] ; sous-jeu 150 : 10/49 | TAB §resolution-detecteur ; TAB §resolution-pieges-flottant-sq512 |

Verdict 384 : « n'apporte rien », la quantification perd 5 points sur les pièges (79,4 → 74,5 %) [PC] (N:2026-12-09-resolution-dix-especes-miroir-vote.md).
Coût du 512 contre le 416 à l'origine : cadence −39 % (8,8 → 5,4 img/s, MESURÉ, source PISTES §4) ; la v6.3 porte le 512 à 9,06 img/s, gain +12,4 pts sur 24–48 px [PC, sous-jeu 150].

**Rappel 24–48 px consolidé** [PC] : Missouri 1006 (97 boîtes, tailles ramenées à 416 px, ventilation `par_seuil_ref416`, seuil 0,25), sauf mention. Source : `artifacts/res/`.

| Détecteur | Retrouvées / boîtes | Rappel 24–48 px | Vides signalées | Fichier |
|---|---|---|---|---|
| 512 int8 (TOSA, c62) | 61/97 | **62,89 %** | 87/329 = 26,4 % | `ct1006-tosa-int8-512-c62.json` |
| 512 flottant (GPU) | 63/97 | **64,95 %** | 84/329 = 25,5 % | `ct1006-flot-gpu512.json` |
| 416 flottant (ONNX plancher 8) | 50/97 | 51,55 % | 96/329 = 29,2 % | `fl-416.json` |
| 416 int8 | 49/97 (sous-jeu 150) ; « 50 % » Missouri | 50,5 % ; 50 % | 23,7 % | pas de JSON 1006 en int8 : journal `20261215-185438-reference-pieges-photo.json` |
| 320 int8 | – | « une fois sur deux » (≈ 50 %) | 19,2 % | pas de JSON : note 2026-12-08 |

Lecture : pour le 416 int8 et le 320 int8 sur Missouri 1006, aucun JSON de ventilation `par_seuil_ref416` n'existe dans `artifacts/res/` (seuls `fl-416.json` en flottant et la référence sans détail) ; aucune évaluation relancée. Le 416 flottant est la seule ventilation 416 disponible ; à ne pas confondre avec l'int8.

**Désambiguïsation des chiffres 24–48 px** :
- **62,89 %** = 512 int8, 61/97, `par_seuil_ref416` ; **64,95 %** = 512 flottant GPU, 63/97, même ventilation, même jeu ; **66,67 %** = 512 flottant, voie ONNX plancher 8 (`20261216-043813-resolution-pieges-flottant-sq512.json`), non reproduit dans `artifacts/res/` (voir §7 n° 3), à ne pas citer ; **59,26 %** = 512 flottant en tailles natives (32/54, `par_seuil`) ; **65,0 %** = flottant, sous-jeu 150.
- **« 50 % » du 416** = valeur de la référence 09/12 sur Missouri (int8), sans journal de détail ; **50,5 %** = 49/97 sur le sous-jeu 150 ; **51,55 %** = 416 flottant sur Missouri 1006 (50/97).
- **« +12,4 points »** = 62,9 − 50,5, 512 contre 416 sur le **sous-jeu 150** (97 boîtes, int8), non sur Missouri 1006 ; sur Missouri 1006 en 512 : int8 62,89 % contre 416 flottant 51,55 % n'est pas une comparaison à conditions égales (+11,3 points, calculé, à titre indicatif).
Rejeu carte, 48 images, 512 + terrain03 : 48/48 détections identiques, 43/43 espèces identiques, rappel 0,8958, chaîne 0,8333 [MESURÉ] (TAB §resolution-detecteur, 10:52).

### 2.1 bis Décomposition du tour, arène HE et images v2 (512 + fond12)

- **Décomposition du tour, scène vide** [MESURÉ] (`artifacts/mesures/20261217-001158-bi-coeur.json`, images v2, 40 lectures J-Link) : capture caméra 49 ms, prétraitement 9 ms, détecteur 104 ms, affichage 17 ms, reste 4 ms ; tour 183,05 ms, soit 5,39 img/s (49 + 9 + 104 + 17 = 179 ms, calculé ; 183,05 − 179 = 4 ms).
- **Arène du classifieur HE `fond12`** [MESURÉ, cycle 62] : 264 592 o occupés (`he_arena` de `g_dual`, relu par J-Link), 524 288 o réservés (`ACTIVATION_BUF_SZ` 0x80000), estimation de Vela [PC] 258,0 Kio (264 192 o), 6,11 ms ; écart mesure/Vela +400 o (calculé) (AGENTS « Arène du classifieur HE »).
- **Images v2** [MESURÉ, cycle 61] : HP `a03cf446bff6cd78…` 2 028 880 o, HE `fd378a5796f99470…` 838 064 o ; MRAM totale 2 028 880 + 838 064 = **2 866 944 o** (calculé, vérifié), soit 2,73 Mio sur 4,46 Mio visibles ; archive `artifacts/firmware/bicoeur-512-fond12-v2-2026-12-16/` (AGENTS « Correctif du magic périmé »).

### 2.2 Classifieur (MobileNetV2-0,5, entrée 128, HE)

| Étape | Top-1 int8 | Flottant | Jeu | Étiq. | Source |
|---|---|---|---|---|---|
| 5 espèces, 96 px | 85,6 % | 86,9 % | 1 054 imagettes iNat | PC | AGENTS « Précisions » |
| 5 espèces, 128 px | 86,6 % | 89,1 % | idem | PC | idem |
| 10 espèces, 128 px (avant correctifs) | 79,7 % | 84,7 % | test 10 espèces | PC | AGENTS |
| 10 espèces, distillé, `--clipping KL` (« g0 », référence du 2026-12-09) | 83,8 % | – | test 1 862 imagettes | PC | AGENTS ; PLAN J3 ; TAB §classifieur (`reference_2026_12_09_int8` 0,838) |
| élève régénéré 2026-12-16 | 81,53 % (miroir 82,71 %) | 85,61 % | test 1 862 | PC | TAB §classifieur (02:51) |
| `terrain03` (augmentation « terrain » 0,3) | 84,59 % | 85,39 % | test 1 862 | PC | TAB §classifieur-terrain03 (03:22) ; §rejet-fond (ref `ref_terrain03_onnx`) |
| `terrain05` (abandonné) | 83,57 % | 84,48 % | test 1 862 | PC | TAB §classifieur-terrain05-test |
| `fond11` (10 espèces + fond, marge −16) | 84,59 % | 84,8 % (11 classes) | test | PC | TAB §rejet-fond (14:05, 14:20) |
| `fond12` (fonds forestiers WSU, export MAX, marge −8) | 83,73 % ; 85,02 % avec miroir | – | test | PC | TAB §rejet-fond (17:35) |

Nuit / IR (201 images Missouri), top-1 int8 sur 10 classes : g0 54,23 % → `terrain03` 64,18 % → `terrain05` 63,18 % ; jour iNat (1 436 imagettes) : g0 81,48 %, `terrain03` 83,08 %, `terrain05` 83,57 % [PC] (TAB §classifieur-nuit-jour-*).
Budget HE (Vela, estimation) : alpes10 6,11 ms, 258 Kio SRAM ; `fond12` 6,11 ms, MRAM 683,3 Kio [PC] (TAB §classifieur, §rejet-fond 17:35).

### 2.3 Chaîne complète sur le banc 586 (PC, référence TOSA ; la carte rend le même résultat image par image quand elle a été rejouée)

| Configuration | Chaîne | Animal retrouvé | Espèce juste si retrouvé | Étiq. | Source |
|---|---|---|---|---|---|
| 416 + 10 espèces, miroir + vote (référence 09/12) | 79,9 % | 92,3 % | 86,5 % | MESURÉ | TAB §reference-chaine |
| 416 + 10 espèces régénéré KL (a) | 77,82 % | 91,47 % | 85,07 % | MESURÉ (carte = TOSA sur 586/586) | TAB §banc-600-classifieur |
| 416 + `terrain03` (b) | 81,4 % | 91,47 % | 88,99 % | MESURÉ (carte = TOSA sur 586/586) | TAB §banc-600-terrain03 |
| 512 + `terrain03` | 80,38 % | 90,1 % | 89,2 % | PC | TAB §banc-600-tosa-terrain512 |
| 512 + `fond11`, marge −16 | 80,38 % | 89,25 % | – | PC | TAB §rejet-fond (15:49) |
| 512 + `fond12`, marge −8, miroir | 80,72 % | 88,91 % | 90,79 % | PC | TAB §rejet-fond (17:41) ; PISTES §30 |

Comparaison 512 / 416 sur le banc (46 images discordantes : 20 gagnées, 26 perdues, p ≈ 0,4, non significatif ; aucune boîte < 48 px dans le banc) [PC] (PISTES §4).

### 2.4 Cadence et latence sur la carte (bi-cœur HP + HE, MESURÉ)

| Configuration | Scène vide : tour / img/s | 5 animaux : tour / `e2e_us` moy. / max | Classif. HE | Arène détecteur | Source |
|---|---|---|---|---|---|
| HP seul, 416, 10 espèces, miroir + vote | 7,8 à 8,3 img/s | – | 7,1 ms par animal ; recadrage 4,7 ms | 1 217 184 o | AGENTS |
| T6 séquentiel HP+HE, 416 | – | latence estimée 97 ms (somme de mesures, pas une latence mesurée) | 21,76 ms par image (valeur 21 760 en µs, TAB) | – | TAB §bi-coeur (04:53) |
| T8 pipeliné, 416 + ancien classifieur | 112 ms / 8,8 img/s | – / 117 / 131 ms (3 images en direct) | 46,5 ms (`rtt`) | – | TAB §bi-coeur (05:58) ; AGENTS |
| 512 + `terrain03` | 183,1 ms / 5,39 img/s | 216,3 ms (4,58 img/s) / 320 / 331 ms | 87,9 ms | 1 840 800 o | TAB §bi-coeur (11:15) |
| 512 + `fond11` (marge −16) | 182,7 ms / 5,4 img/s | 216,3 ms / 325 / 333 ms | 88,1 ms | – | AGENTS « fond11 » |
| 512 + `fond12` (marge −8, **défaut**) | 182,7 ms / 5,4 img/s | 215,6 ms (4,58 img/s) / 320 / 331 ms | 88,05 ms | – | TAB §bicoeur-512-fond12 |
| **v3 : redimensionnement Helium** | 169,6 ms / 5,82 img/s | – | – | 1 840 800 o | MESURÉ, `artifacts/mesures/20261219-050708-bi-coeur.json` |
| **v4 : prétraitement Helium** | **164,1 ms / 6,05 img/s** | – | – | 1 840 800 o | MESURÉ, `artifacts/mesures/20261219-050708-bi-coeur.json` |
| **v5 : affichage sous le NPU** | **145,5 ms / 6,78 img/s** | – | – | 1 840 800 o | MESURÉ, `artifacts/mesures/20261219-075632-bi-coeur.json` |
| **v6 : double tampon RGB** | **109,9 ms / 9,1 img/s** | – | – | 1 840 800 o | MESURÉ, `artifacts/mesures/20261219-100855-bi-coeur.json`, `…-105911-bi-coeur.json` |
| **v6.1 : robustesse** | **109,6 ms** ; R6 10/10 resets HP sans faute ; R2 1,23–4,31 s (REQ-035 non tenue) | – | – | 1 840 800 o | MESURÉ, `notes/2026-12-19-audit-he-mailbox.md` |

| **v6.1b : référence juste** (HP v6.1 + HE v6) | 109,6 ms | – | – | 1 840 800 o | MESURÉ, AGENTS « v6.1 robustesse » ; rejeu `artifacts/res/rejeu_c102_a_hp61_he6.json` |
| **v6.2 : conversion Helium côté HE** | 109,0 ms (détecteur 105 ms) | tour – / `e2e_us` 273,7 ms moy. / 302 ms max | 86,65 → **82,70 ms** | 1 840 800 o | MESURÉ, AGENTS « v6.2 HE Helium » ; rejeu `artifacts/res/rejeu_v62.json` |
| **v6.3 : reprise du HE** | **109,65 ms / 9,06 img/s** (détecteur 105 ms) | – | – | 1 840 800 o | MESURÉ, AGENTS « v6.3 reprise HE » ; `artifacts/res/r2_reset_he_c108.json`, `artifacts/res/rejeu_v63.json` |
| **v6.4 : état Défaut du HP** | **109,65 ms** (détecteur 105 ms) | – | – | 1 840 800 o | MESURÉ, AGENTS « v6.4 défaut HP » ; `artifacts/firmware/bicoeur-512-fond12-v6.4-defaut-hp-2026-12-20/LISEZMOI.md`, `artifacts/res/rejeu_v64.json` |
| **v6.5 : recadrage rapide** | 109,97 ms ; selftest 5 animaux : tour 141,7 ms (v6.4 : 150,6) | `e2e_us` 264,3 ms (v6.4 : 272,9) | 84,8 ms (v6.4 : 82,8) | 1 840 800 o | MESURÉ, AGENTS « v6.5 recadrage rapide » ; `artifacts/res/rejeu_v65.json` |
| **v6.6 : recadrage sous le NPU** | 109,65 ms ; selftest 5 animaux : tour 131,8 ms | `e2e_us` 258,1 ms | 84,2 ms | 1 840 800 o | MESURÉ, AGENTS « v6.6 recadrage sous le NPU » ; `artifacts/res/rejeu_v66.json` |
| **v6.7 : arène du HE en SRAM0** (**défaut actuel, référence de la carte, code gelé le 2026-12-20**) | **109,65 ms** ; selftest 5 animaux : **tour 118,05 ms**, détecteur 108,5 ms | `e2e_us` **230,7 ms** (max 262,3) | 84,26 ms | 1 840 800 o | MESURÉ, AGENTS « v6.7 arène du HE en SRAM0 » ; `docs/LIVRAISON.md` ; `artifacts/res/rejeu_v67.json` |

Progression du tour en scène vide, MESURÉ : 183,05 ms (v2) → 169,6 (v3) → 164,1 (v4) → 145,5 (v5) → 109,9 (v6) → 109,65 ms (v6.3) → 109,65 ms (v6.4 à v6.7, inchangé).

Progression avec 5 animaux (selftest), MESURÉ : tour 150,6 ms (v6.4) → 141,7 (v6.5) → 131,8 (v6.6) → **118,05 ms (v6.7)** ; `e2e_us` 272,9 → 264,3 → 258,1 → **230,7 ms** (max 262,3 en v6.7).

**REQ-035 (reprise du HE sous 2 s)** : tenue sur la v6.3. 10/10 resets du HE seul repris en 0,43 / 0,485 / 0,64 s (min / moy / max) ; démarrage interne du HE : plateforme 7 ms, modèle 4 ms. Avant correctif (v6.1b) : reprise en 1,23 à 4,31 s, 5 cas sur 6 au-delà de 2 s [MESURÉ, AGENTS « v6.1 robustesse »].

**v6.4 : état Défaut du HP (MESURÉ, carte, cycle 124)** : CLAUDE.md §5 (Défaut → Démarrage après 2 s), piste 38. Chaque erreur caméra ou d'inférence du HP passe par `HP_FAIL(code)` : incrément de `hp_faults`, attente de 2 s, puis SYSRESETREQ du cœur HP ; `hp_faults` survit au reset. Option `-DDUAL_HP_DEFAUT=ON` par défaut, `=OFF` redonne le HP v6.3. HP `44321f62b7c8213c…` 2 031 024 o, HE `4c812b8d…` inchangé. 5/5 fautes injectées (code 9) : HP repris en 2,24 à 2,28 s, première classification du HE relue 5,35 à 5,42 s après l'injection ; `hp_stalls` et `hp_dropped` à 0. Scène vide : tour 109,65 ms, détecteur 105 ms. Rejeu 48 identique à la v6.3. **Réserve** : seule la faute d'inférence (code 9) a été injectée ; les chemins d'erreur caméra, `get_image_data` et init NPU ne sont pas testés matériellement. Sources : AGENTS « v6.4 défaut HP » ; `artifacts/firmware/bicoeur-512-fond12-v6.4-defaut-hp-2026-12-20/LISEZMOI.md`.

**Robustesse au simulateur (SIMULÉ, 2026-12-31, `scripts/dev/simuler_bicoeur.py`)** : les deux images dans Renode, 21 scénarios, 203 s simulées, 141 pannes au hasard, aucune espèce rendue à la mauvaise image. Repli du recadrage sous le NPU : fonctionne. Reset du HP seul pendant que le HE classe : boîte aux lettres désaccordée 10 fois sur 10, 0 sur 10 avec `DUAL_HE_RESYNC`. Caméra muette : HP figé, repris avec `DUAL_CAMERA_DELAI_MS=500`. Options OFF par défaut, non validées sur la carte. Ni caches, ni temps réels.

**v6.5 à v6.7 : le travail du HP sous le NPU (MESURÉ, carte, cycles 130, 133, 136–137)** : sources AGENTS « v6.5 », « v6.6 », « v6.7 » ; `notes/2026-12-20-contention-npu-v66.md`.
- **v6.5** : recadrage des imagettes précalculé (`crop_fast.cpp`, scalaire) et hachage FNV-1a hors du chemin nominal (`-DDUAL_FAST_CROP=ON`, `-DDUAL_PATCH_HASH=OFF`). Selftest 5 animaux : tour 150,6 → 141,7 ms, recadrage HP 23,8 → 14,4 ms, `e2e_us` 272,9 → 264,3 ms. 0 octet d'écart : 5 805 recadrages comparés sur l'hôte, 10 imagettes relues sur la carte. Rejeu 48 identique à la v6.4. **Réserve** : sans `DUAL_PATCH_HASH`, le HE ne contrôle plus l'intégrité des imagettes.
- **v6.6** : recadrage et publication de l'image N-1 différés en tête du crochet NPU de l'image N (`-DDUAL_CROP_SOUS_NPU=ON`). Tour 142,5 → 131,8 ms, `e2e_us` 264,5 → 258,1 ms ; scène vide inchangée. **Réserve** : le gain de 10,7 ms est inférieur aux 14,4 ms de recadrage, car le HE démarre plus tard ; le repli (publier l'image précédente si le crochet n'a pas tourné) n'a pas été testé par injection.
- **v6.7** : cause trouvée, une contention de la SRAM1 : les arènes du détecteur (HP) et du classifieur (HE) la partagent, et le NPU du HP ralentit pendant la classification du HE (détecteur 121,5 ms HE en marche, 105 ms HE arrêté). L'arène du HE passe en SRAM0 (`-DDUAL_HE_ARENA_SRAM0=ON`, `0x023B8400`, 293 888 o réservés pour 264 592 o occupés). Selftest 5 animaux : tour 131,03 → 118,05 ms, détecteur 121,47 → 108,5 ms, `e2e_us` 257,3 → 230,7 ms (max 262,3). Scène vide 109,65 ms ; `hp_stalls` et `hp_dropped` à 0 ; rejeu 48 identique à la v6.6 hors temps. **Réserve** : 29 Kio de marge d'arène seulement, à revoir pour tout nouveau classifieur.
- **Piste 34 (LCD en Helium) écartée** : le travail sous le NPU ne dépassait déjà pas, le gain attendu est nul (décision de l'orchestrateur, cycle 144).
- **Rapide 416 sur v6.7** : voir §2.6.

**Exemple de la méthode de vérification (v6.1)** : le « 58/58 » annoncé au rejeu 48 de la v6.1 était faux. Le HE `a30ece31…` classait autrement que la v6 (7 espèces sur 58 différentes et les 58 logits écartés de `rejeu_fond12_c61.json`). Le rejeu image par image l'a révélé ; le HE reconstruit sans option redonne `fd378a57…`, et HP v6.1 + HE v6 rejoue identique (v6.1b). Ce HE n'est plus utilisé [MESURÉ, AGENTS « v6.1 robustesse »].

`hp_stalls` et `hp_dropped` valent 0 sur toutes les lignes pipelinées. Rejeu carte 48 images, `fond12` : 58/58 décisions de rejet identiques à TOSA, 54/58 codes identiques (4 écarts de recadrage), 2 boîtes rejetées des deux côtés (TAB §bicoeur-512-fond12, 17:58).
Rejeu des 586 images sur la carte (T7, image T8) : rappel 91,47 %, chaîne 77,82 %, espèce 85,07 %, 0 écart (TAB §bi-coeur, 07:45).

### 2.5 Mode démo pour la vidéo (images injectées par la J-Link)

Sources : `notes/2026-12-20-mode-demo.md` (Format 2, cycles 156 à 158), `artifacts/firmware/demo-512-v6.7-2026-12-20/LISEZMOI.md`, `artifacts/demo/SELECTION.md`.

- **Principe** : le PC écrit des images à la place de la caméra, par la J-Link, dans la SRAM8 ; option `-DDUAL_DEMO=ON`, réservée au HP. Le build sans option reste identique à l'octet à la v6.7 (HP `750109f7…`, HE `316a2b34…`). HP démo `fc8f05610ce5c25f`, 2 038 656 o. [MESURÉ, carte]
- **Débit J-Link** : 75 Kio/s cœur en marche (indépendant de la vitesse SWD de 4 000 à 20 000 kHz). Une image 512² RGB565 (512 Kio) met 6,83 s, soit 0,15 img/s : trop lent. D'où une image JPEG 512² décodée par le HP avec TJpgDec (ChaN), licence permissive compatible avec l'AGPL v3. [MESURÉ, carte]
- **Décodage et cadence** (20 images, qualité 70, JPEG ≤ 40 Kio) : décodage 74 ms en moyenne, 92,5 ms au plus ; **1,26 img/s** (0,96 img/s à la qualité 85) ; tour 110,3 ms ; `hp_stalls` et `hp_dropped` à 0. Le goulot reste la J-Link. [MESURÉ, carte]
- **Selftest 5 animaux** (qualité 70) : 5/5 boîtes à IoU de 0,93 à 0,99 et 5/5 espèces identiques à la v6.7. À la qualité 85 : 4/5 boîtes (perte attendue du JPEG). [MESURÉ, carte]
- **Carte contre PC** : sur 5 images, boîtes à 1 px près (5 px sur un bord), espèces identiques sur 8 boîtes sur 9 ; pas d'égalité exacte car le décodeur de la carte diffère de Pillow d'environ 1 code. [MESURÉ carte contre PC]
- **Jeu de démo** : 52 images CC BY, CC0 ou CDLA-Permissive-1.0, crédits dans `artifacts/demo/CREDITS.md`. Référence PC (TOSA, détecteur 512, `fond12`, marge −8, miroir, JPEG q70) : **40 images justes sur 52**. [PC]
- **Script de vidéo** (cycle 158) : 28 images en boucle, essai carte 28/28 prises, 0 erreur, boucle 136,6 s. [MESURÉ, carte]
- **Limites** : 3 échecs sont montrés volontairement dans la vidéo (source `artifacts/demo/SELECTION.md`) : le bouquetin lu lièvre, chamois ou sanglier, une scène multi-animaux de nuit infrarouge (oiseaux hors liste) et un cerf de nuit infrarouge non détecté ; le classifieur se trompe sur bouquetin et chamois, à l'identique sur PC (l'écart vient de la chaîne, non de la carte) ; formats RGB bruts jamais essayés sur la carte ; l'injecteur n'a pas tourné plus de 20 images de suite hors du script de vidéo. Ce mode remplace la caméra : ce n'est pas la configuration de la v6.7 de référence.

### 2.6 Annexes en cours (provisoire)

**« Rapide » 416 sur v6.3 (MESURÉ, carte, cycle 115)** : HE v6.3 `4c812b8d…` ; images dans `artifacts/firmware/rapide-416-v6.3-2026-12-19/`. Scène vide : tour 79,75 ms, **12,45 img/s**, `hp_stalls` et `hp_dropped` à 0. Selftest 4 animaux : tour 94,8 ms, 10,5 img/s, `e2e_us` 187,7 ms (216 au plus), HE 66,6 ms. Rejeu 48 : 58 boîtes, rappel 0,8958, chaîne 0,7917, identique à l'octet au rejeu v6.1b. Contre la référence TOSA reclassée avec miroir : décisions et espèces 58/58, codes 52/58 (écarts de recadrage de 4 à 12 codes). Plafond d'environ 79,5 ms, en 416 comme en 320 : il vient de l'enchaînement capture/redimensionnement, non du capteur. Remplace les chiffres « Rapide » mesurés sur la v6.1/HE v6.1b (79,8 ms, 79,2 %). Source : AGENTS « Rapide 416 sur v6.3 », `notes/2026-12-19-annexe-rapide.md`, `artifacts/res/comparer_rapide416_v63.json`.

**« Rapide » 416 sur v6.7 (MESURÉ, carte, cycle 138)** : HP `0ddf5bbf…` 1 985 936 o, HE `316a2b34…` ; images dans `artifacts/firmware/rapide-416-v6.7-2026-12-20/`. Scène vide : tour 78,65 ms, **12,53 img/s** (v6.3 : 79,75 ms). Selftest 4 animaux : tour 77,7 ms, 12,66 img/s, `e2e_us` 184,4 ms (240,5 au plus), HE 67,7 ms, recadrage HP 11,7 ms. `hp_stalls` et `hp_dropped` à 0. Rejeu 48 identique à celui de la v6.3 hors temps (58 boîtes, rappel 0,8958, chaîne 0,7917). Source : AGENTS « Rapide 416 sur v6.7 ».

Note sur 109,0 et 109,65 ms : ce sont deux mesures de deux versions (v6.2, v6.3), non une contradiction ; l'écart de 0,65 ms est celui de deux relevés de scène vide.

**« Qualité » 640 (PC, puis MESURÉ carte)** : détecteur 640 contre 512, int8 TOSA, Missouri 1006, réduction caméra. Au seuil 0,25 : animaux retrouvés 550/685 contre 549/685 (global), 66/97 contre 63/97 sur 24 à 48 px (+3,1 points), images vides signalées 67/329 contre 81/329. Au seuil 0,15 : 570/685 contre 561/685, 69/97 contre 64/97, vides 91/329 contre 112/329. Contrepartie : l'int8 fait perdre au 640 de grands plans, rejeu 48 : 39/48 contre 43/48 en flottant [PC ; `notes/2026-12-19-annexe-qualite.md` : la perte vient de l’int8, pas du modèle, le flottant 640 retrouvant 43/48]. **Mesuré sur la carte (v6.7, cycle 148, `exp/640-v67`)** : 512 → 640, scène vide : tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms (+103 ms de NPU) ; selftest 5 animaux : tour 118,05 → 286,6 ms, `e2e_us` 230,7 / 262,3 → 481,3 / 500,2 ms ; rejeu 48 : rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292, identique à la référence TOSA 640 (la perte vient de l'int8) ; `hp_stalls` / `hp_dropped` 0. Verdict : faisable, mesuré, non adopté, le 512 reste le défaut. Source : `notes/2026-12-19-annexe-qualite.md` §E3 sur v6.7, TAB `qualite-640`. Gains PC : `notes/2026-12-19-annexe-qualite.md` §E1, TAB §qualite-e1-int8-640-512.

**Seuil de détection (PC)** : 0,25 gardé, 0,15 écarté. Avec le rejet `fond12`, Missouri : au seuil 0,25 549 → 433 animaux sur 685, vides 81 → 28 sur 329 ; au seuil 0,15 561 → 434 sur 685, vides 112 → 38 sur 329. Le seuil 0,15 gagne 1 animal pour 10 vides de plus. Source : `notes/2026-12-19-seuil-et-rejet.md`.

## 3. Pistes : adoptées et abandonnées

Statut lu dans les fiches de PISTES.md (le tableau de tête est en retard, voir §7). Les piste sans verdict chiffré sont listées à part.

### 3.1 Adoptées

| Piste | Chiffre qui a tranché | Étiq. | Source |
|---|---|---|---|
| 4 Résolution 512 carré | +12,4 pts sur 24–48 px (62,9 contre 50,5 %), vides inchangées (10/49) ; coût −39 % de cadence | PC / MESURÉ | PISTES §4 |
| 10 / 19 Bi-cœur et pipelining | tour 112 ms contre HP seul 7,8–8,3 img/s ; `hp_stalls` 0 | MESURÉ | AGENTS ; TAB §bi-coeur |
| 11 Plusieurs animaux | 5 détections par image, `e2e_us` 331 ms au plus | MESURÉ | PISTES §11 ; AGENTS |
| 16 `terrain03` (nuit/IR) | nuit 64,2 contre 54,2 % (+10 pts) ; test 84,6 contre 83,8 % | PC | PISTES §16 |
| 21 Vote temporel | espèce juste 72,2 → 75,5 % | PC | PISTES §21 ; N:2026-12-09-resolution-dix-especes-miroir-vote.md |
| 30 Classe « fond » (`fond11` puis `fond12`) | `fond11` : vides signalées −80 % (Missouri 229 : 56 → 11), chaîne 0,00 pt, adopté sur carte au cycle 47 ; `fond12`, m = −8 : vides WSU 29 → 6 (−79 %), Missouri 52 → 17, cervidés perdus 6/94, banc 7/528, chaîne 80,72 % | PC / MESURÉ (carte) | PISTES §30 |
| Miroir de l'imagette (`PIPELINE_FLIP`) | espèce, image seule : 66,2 % sans miroir contre 72,2 % avec miroir (151 animaux des pièges) | PC | N:2026-12-09-resolution-dix-especes-miroir-vote.md |

### 3.2 Abandonnées ou non retenues

| Piste | Chiffre qui a tranché | Étiq. | Source |
|---|---|---|---|
| Résolution 384 | quantification : 79,4 → 74,5 % sur les pièges | PC | N:2026-12-09-resolution-dix-especes-miroir-vote.md |
| 12 Entrée 16:9 (512×288) | 47,7 % sur 24–48 px contre 50,5 % pour 416 carré ; flottant 512×288 : global 76,77 % contre 83,21 % (512 carré) | PC | PISTES §12 ; TAB §resolution-pieges-flottant-r512x288 |
| 27 Tuiles 2×2 | G4 : 24–48 px 58,3 %, même que 512 seul ; G4P : 61,1 % (+2,8 pts, une boîte), NPU 416–520 ms contre 104 ms, animaux en trop ×3 | PC | PISTES §27 ; TAB §tuiles-G4, §tuiles-G4P |
| 29 Deux passes | +1,0 pt (A/B), +2,1 pts (C) sur 24–48 px, critère +3 non atteint ; 63,9 / 65,0 % contre 62,9 % | PC | PISTES §29 ; TAB §deux-passes, §deux-passes-AB |
| `terrain05` | test 83,6 % contre `terrain03` 84,6 % ; nuit 63,2 contre 64,2 % | PC | PISTES §16 |
| `fond11` à marge −16 sur fonds forestiers WSU | vides 67 → 41 (−39 %) mais animaux détectés perdus 41/215 (19 % contre 2,2 % sur le banc alpin) | PC | PISTES §30 (WSU Lynx) |
| 28 / 640 carré | flottant : +5,1 pts sur 24–48 px (70,1 contre 65,0 %), int8 TOSA +4,1 pts (67,01 contre 62,89 %) ; Vela 195,2 ms, arène 3 456 Kio > SRAM1 (2,5 Mio) ; 640×384 : flottant 60,9 % contre 66,3 % (512 carré), 94,96 ms. **Mesuré sur carte au cycle 148 : non adopté** (voir « Qualité » 640) | PC / MESURÉ | TAB §det640-tosa-int8-150, §det640-export-vela, §det640x384-* ; PISTES §28 |
| 768, 1024 (flottant) | 768 : 24–48 px 67,0 %, vides 12/49 ; 1024 : global 74,0 %, 18 vides / 49 | PC | TAB §res-flottant-gpu-640-1024 |

### 3.3 Sans verdict chiffré à ce jour

Pistes 5, 6, 7, 8, 9, 13, 14, 15, 17, 18 (énergie : non mesurée), 20, 22, 23, 24, 25, 26 (fiches de cadrage ou en cours) ; 31 (nuit/IR : mesure PC faite, leviers non chiffrés) (PISTES, tableau de tête).
Rejet par seuil de probabilité (piste 30, étape 3) : t = 0,15 rejette 7 fausses détections sur 10 pour 2,4 % d'animaux perdus [PC] (PISTES §30) ; supplanté par `fond11`.

## 4. Corrections techniques notables

| Sujet | Fait | Chiffre | Étiq. | Source |
|---|---|---|---|---|
| SPPF / RESCALE de Vela | Vela 5.1.0 n'exécute pas sur le NPU un `RESCALE` int8 → int8 placé derrière un max-pool sans autre consommateur (SPPF du détecteur). Correctif : `sdk_eval_detector.py --rescale-maxpool` ; la carte rend alors exactement les résultats de la référence TOSA | avant : sorties de boîtes écartées de 2 à 4 codes en moyenne ; après : 86,8 % d'animaux retrouvés, 73,6 % de chaîne, identiques sur 288 images | MESURÉ | AGENTS ; N:2026-12-09-ecart-npu-tosa-sppf.md |
| `--silu-table` | chaque SiLU en une seule `TABLE` | détecteur 43,3 → 31,2 ms (320) ; arène 824 272 → 722 592 o | MESURÉ | AGENTS |
| `--cls-range 16` + `--cls-floor 8` | l'échelle de sortie des logits de classe était étirée par les ancres de fond (jusqu'à −312) ; pas de 1,5–2,6 logits ramené à 0,13 | rappel 82,8 % (int8 brut) → 86,5 % (`--cls-floor 8`) → 91,6 % (avec `--cls-range 16`), flottant 93,2 % (296 images) | PC | AGENTS « Précisions et rappels » |
| Bi-cœur et pipelining | double tampon HP/HE ; boîte aux lettres en SRAM0 (zone `.bss.dual_shared`, NOLOAD) | aller-retour 3,7 µs ; pas de blocage du HP (`hp_stalls` 0) ; piège : zone non initialisée au démarrage (premier relevé T8 incohérent, corrigé le 2026-12-16 par `dual_hp_boot.cpp`) | MESURÉ | AGENTS ; TAB §bi-coeur |
| Rejet du fond | classe « fond » ajoutée au classifieur, règle `c[fond] − max(c[espèces]) ≥ marge`, sans surcoût HP ; marge −16 (`fond11`) puis −8 (`fond12`) | scène vide : 182,7 ms contre 183 ms ; vides Missouri 56 → 11 (fond11), 52 → 17 (fond12) | MESURÉ (surcoût) / PC (vides) | PISTES §30 ; TAB §bicoeur-512-fond12 |
| Miroir de l'imagette et vote | imagette classée aussi en miroir, espèce votée (`VOTE_MIN_MARGIN=8`) | image seule 66,2 → 72,2 % (miroir) ; vote : 75,5 % (151 animaux des pièges) | PC | PISTES §21 |
| Quantification `--clipping KL` | écrêtage de calibration | top-1 10 espèces int8 83,8 % (09/12) ; le flottant 84,7 % | PC | AGENTS ; PLAN J3 |
| Outil de rejeu J-Link | la J-Link écrit l'image de test à la place de la caméra ; 10,8 s par image, 95 % en écriture | ne teste ni l'optique, ni l'exposition | MESURÉ | TAB §bi-coeur (15:10) ; PISTES « Fragilités » |
| Mesure du banc | critère « animal retrouvé » corrigé : `animaux > 0` et `iou ≥ 0,5` | jour 89,6 % (et non 91,2 %) | PC | compte rendu de l'orchestrateur du jour, fiche 31 de PISTES |

## 5. Jeux de données et licences

| Source | Usage | Licence | Source |
|---|---|---|---|
| iNaturalist (observations « niveau recherche ») | entraînement / test des classifieurs 5 puis 10 espèces ; banc 586 ; découpage par observateur (0 en commun) | CC0, CC BY, CC BY-SA uniquement (10 352 CC BY, 2 496 CC0, 855 CC BY-SA) ; auteur et licence de chaque image dans `sources.csv` | N:2026-12-08-classifieur-mobilenetv2-npu.md |
| Missouri Camera Traps (LILA BC) | évaluation du détecteur (1 006 images, 329 vides) ; nuit / IR (201 images nuit, 45 jour) ; augmentation « terrain » ; fonds vides | CDLA-Permissive-1.0 ; 1 196 images sur disque (voir §7) | PISTES §24, §31 ; N:2026-12-16-classifieur-regenere-et-augmentation-terrain.md |
| WSU Lynx (LILA BC) | négatifs forestiers du classifieur `fond12` ; évaluation 600 vides + 300 cervidés | CDLA-permissive 1.0 (page lila.science lue le 2026-12-16) | PISTES §30 bis |
| MegaDetector MDv6-YOLOv10-c (Ultralytics) | détecteur, non réentraîné | AGPL v3 (contaminante) | CLAUDE.md §2 et §3 |
| NACTI, Caltech Camera Traps | repérés, **non utilisés** | CDLA-permissive 1.0 | PISTES §30 bis |
| Idaho Camera Traps | repéré, **non utilisé** | pas de licence standard : « may not be sold … may be used for scientific publications », citation de l'IDFG ; non équivalente à CC BY 4.0 | PISTES §30 bis |
| Jeux alpins avec images vides | aucun trouvé sur LILA (recherche du 2026-12-16) | – | PISTES §30 bis |

À vérifier avant le rapport (CC BY 4.0) : l'attribution iNaturalist image par image ; l'AGPL v3 du détecteur contre la diffusion du rapport (REQ-030).

## 6. Limites connues

1. **REQ-034 non mesurée** : aucun instrument ; la consommation mesurée sur nos images inclurait le sous-système de débogage (`PD_DBSS`), absent d'un firmware de production ; aucune veille entre deux images (N:2026-12-16-mesure-energie.md).
2. **Gain 24–48 px chiffré sur PC seulement** : +12,4 pts (512 contre 416) sur 97 boîtes du sous-jeu 150 (±1 boîte = ±1 point) ; le banc 586 n'a aucune boîte < 48 px ; carte : seule la cadence est mesurée en 512.
3. **J4 non fait** : banc caméra réel, mode caméra, énergie ; seul l'affichage est validé à l'œil (PLAN J4). Le rejeu J-Link ne teste ni l'optique ni l'exposition.
4. **Résolu (cycle 65)** : rappel 512 int8 sur Missouri 1006 = 81,31 % (557/685), PC, `artifacts/mesures/20261217-005643-ct1006-tosa-int8-512.json` (§2.1) ; le flottant GPU (83,21 %) et le sous-jeu 150 (62,5 %) restent des mesures distinctes.
5. **Images vides signalées = majorants** (annotation incomplète) ; 23,7 % en 416 ; audit à la main non fait (piste 24). **Le 512 en signale davantage** : 26,4 % (87/329) contre 23,7 % pour le 416 et 19,2 % pour le 320, avant le rejet du fond par le classifieur `fond12` ; ce sont des majorants dans les trois cas [PC].
6. **Fonds alpins réels non mesurés** pour le rejet ; seuil réglé sur 10 fausses détections ; WSU = faune américaine, 94 cervidés et 29 vides signalés seulement dans la mesure `fond12` ; forte variance entre sites (perte de 19 % à −16 avec `fond11`).
7. **Nuit / IR** : 201 images de nuit, aucune espèce alpine de nuit ; 64,2 % de top-1 ; heuristique « niveaux de gris » confond IR et noir et blanc diurne ; jeu équilibré de ≥ 100 images IR de 24–48 px manquant (PISTES §31).
8. **Les espèces affichées sont celles de l'image N−1** (pipelining).
9. **Détecteur non réentraîné** (consigne) ; classifieur sur 10 espèces des Alpes + « fond » seulement.
10. **Bi-cœur en 640** : arène de 3 456 Kio hors SRAM1, placée en SRAM0 (plan A) ; mesuré sur la carte au cycle 148, tour 260,6 ms, non adopté.
11. **e2e sans animal non défini** : `e2e_us` garde la dernière valeur écrite ; ne pas la lire comme une mesure de scène vide (AGENTS).

## 7. Incohérences relevées entre sources

Chaque point : **résolu** (source primaire donnée) ou **non résolu** (raison). Les journaux JSON sont dans `artifacts/mesures/` (notés par leur horodatage), les sorties brutes dans `artifacts/res/`.

1. **Chaîne 416 : 79,9 % contre 77,82 %** : **résolu**. Deux configurations différentes sur les mêmes 586 images. 79,9 % = `20261215-185438-reference-chaine.json` (classifieur g0 du 2026-12-09, miroir + vote `-DPIPELINE_FLIP=ON -DPIPELINE_VOTE=ON`, commit 813ebbc arbre modifié, pas de firmware identifié, source `notes/2026-12-09-resolution-dix-especes-miroir-vote.md`). 77,82 % = `20261216-104042-banc-600-classifieur.json` (classifieur régénéré, sans vote ; la carte HP+HE rend les mêmes 586 résultats, `20261216-074501-bi-coeur.json`, commit 9505e88). Le journal du banc porte deux commits (0941a59 en tête, 9505e88 dans `firmware`). Ce n'est pas une régression.
2. **« Animal retrouvé »** : **résolu pour le 512, non résolu pour le 416**. Le critère est le même partout (`iou ≥ 0,5`, `chain.IOU_RETROUVE`, `scripts/npu/sdk_eval_chain.py`, `replay_chain.py`, `eval_chaine_rejet.py`). 512 : 90,1 % (`20261216-131339-banc-600-tosa-terrain512.json`, `terrain03`, sans rejet) contre 88,91 % (`20261216-174157-rejet-fond.json`, fond12 m = −8) : le rejet du fond écarte 7 images dont le vrai animal est rejeté (7/586 = 1,19 point, calculé). 416 : 92,3 % (référence 09/12, vote, pas de journal de détail) contre 91,47 % (`20261216-104042-banc-600-classifieur.json`) : 0,83 point (environ 5 images, calculé), cause non isolée (détecteur 416 réexporté le 12-16, réglages de vote) ; on ne peut pas la trancher sans rejouer la référence du 12-09. Le « jour 89,6 % contre 91,2 % » vient du compte rendu de PISTES §31, sans journal JSON.
3. **Rappel 24–48 px du 512 en flottant** : **résolu en grande partie**. Dans `artifacts/res/ct1006-flot-gpu512.json` (journal `20261216-172053-det640-flottant-1006.json`, commit 7da715d), le même run donne **64,95 %** (63/97 boîtes, tailles ramenées à 416 px) et **59,26 %** (32/54, tailles natives) : l'écart est la ventilation par taille (`par_seuil_ref416` contre `par_seuil`). 65,0 % = sous-jeu 150 (`20261216-170615-res-flottant-gpu-640-1024.json`). 66,3 % = 997 images communes à 512 et 640×384 (`20261216-192616-det640x384-flottant-1006.json`). **Non résolu** : 66,67 % (`20261216-043813-resolution-pieges-flottant-sq512.json`) vient d'une autre voie (ONNX `MDV6-yolov10-c_brut_512_plancher8.onnx`, le plancher 8 sur les logits de classe, commit a613a73 arbre modifié) ; son rappel global est identique (83,21 %) mais la sortie brute n'a pas été conservée : on ne peut pas dire si les 1,7 point viennent du plancher ou du décompte des boîtes.
4. **Top-1 10 espèces** : **résolu pour la comparaison, non résolu pour l'origine**. À conditions égales (1 862 imagettes de test, int8, KL, 40 images par espèce, `20261216-032229-classifieur-ptq.json` et `-classifieur-terrain03.json`, commit da6fc8f) : g0 régénéré 81,53 %, `terrain03` 84,59 % (+3,06 points, calculé). Le 83,8 % de g0 (AGENTS, PLAN) vient de l'export du 2026-12-09 et n'a pas de journal JSON ; le même nom d'entraînement redonne 81,53 % le 12-16 (`20261216-025123-classifieur.json`, champ `reference_2026_12_09_int8` = 0,838). La comparaison de PISTES §16 (84,6 % contre 83,8 %) mélange deux exports : utiliser +3,06 points. Nuit (201 imagettes, `20261216-044713-classifieur-nuit-jour-nuit-g0.json` et `-terrain03.json`, commit d5966a9) : 54,23 % contre 64,18 %.
5. **Cadence 416 pipelinée** : **résolu**. `20261216-055818-bi-coeur.json` (T8, commit bd1ebb9 arbre modifié) : tour 112 ms, `fps_x10` = 88, soit 8,8 img/s sur scène vide ; HP seul 8,0 img/s (`20261215-185438-reference-chaine.json`), 7,8–8,3 dans AGENTS. Gain +6 à +13 % (8,8 / 8,3 et 8,8 / 7,8, calculé), +10 % contre 8,0.
6. **`e2e_us` avec 5 animaux** : **résolu pour `terrain03` et `fond12`, non résolu pour `fond11`**. `terrain03` : max 331,08 ms, moyenne 320,4 ms, HE 87,94 ms (`20261216-111507-bi-coeur.json`, commit 31f6212). `fond12` : max 331 ms, moyenne 320 ms, HE 88,05 ms (`20261216-180201-bicoeur-512-fond12.json`, commit 728a7c4). `fond11` (333 / 325 ms, HE 88,1 ms) : aucun journal retrouvé, valeur d'AGENTS seulement.
7. **Unité de la ligne T6** : **résolu**. `20261216-045318-bi-coeur.json` (commit f48cfa8 arbre modifié) : les champs s'appellent `crop_us_he_par_image` = 15 669 et `classify_us_he_par_image` = 21 760, donc µs (15,7 et 21,8 ms) par image. `latence_estimee_ms_image_animaux` = 97 : 59,04 + 15,67 + 21,76 + 0,40 de décodage = 96,87 (calculé), donc une somme, non une latence de bout en bout. La latence de bout en bout mesurée en 416 est `e2e_us` = 117 ms (T8).
8. **Missouri : 1 196, 1 006, 1 014** : **résolu**. `data/datasets/camera_traps/missouri/frames.jsonl` : 1 196 images. L'évaluation carrée écarte 190 images « hors champ » (`ecartees_hors_champ`) : 1 006 évaluées (`artifacts/res/ct1006-flot-gpu512.json`), dont 677 avec animal et 329 vides (677 + 329 = 1 006). Les 685 sont des **boîtes**, pas des images ; 1 014 (685 + 329) est donc une somme à ne pas faire. La vue 640×384 écarte 16 images : 1 180 évaluées (`ct1006-flot-gpu640x384.json`) ; 997 images communes avec la vue carrée (`20261216-192616-det640x384-flottant-1006.json`).
9. **Tableau de tête de PISTES.md en retard** : **résolu** dans PISTES.md (tableau remis en accord avec les verdicts des fiches, aucun verdict changé).
10. **AGENTS « mesures Alif sur carte ≈ 2 × Vela »** : **résolu**. 512 : 104 ms mesurés (`20261216-180159-bicoeur-512-fond12.json`) contre 101,24 ms estimés (`20261216-043759-resolution-vela-sq512.json`, PC) : +2,7 % (calculé). 320 : 43 ms mesurés contre 52,2 estimés, source `notes/2026-12-08-classifieur-mobilenetv2-npu.md` (pas de journal JSON). La phrase générale d'AGENTS est contredite par nos deux mesures.
11. **Nuit** : **résolu pour 64,2 %, non résolu pour 60,0 % et 97,5 %**. 64,2 % = top-1 int8 `terrain03`, 201 imagettes, classifieur seul (`20261216-044713-classifieur-nuit-jour-nuit-terrain03.json`, commit d5966a9). 60,0 % (ct150, 95 boîtes) et 97,5 % (banc, 40 images) viennent des tableaux de PISTES §31 sans journal JSON : ils mesurent d'autres choses (chaîne contre classifieur seul) et ne se comparent pas.
12. **Budget SRAM** : **résolu pour 8 contre 13,5 Mo, non résolu pour REQ-101 à 105**. 8 Mo = ce que voit un cœur avec le SDK : ITCM 0,25 + DTCM 1 + SRAM0 4 + SRAM1 2,5 = 7,75 Mio (calculé), `RTSS-HP.ld` ; 13,5 Mo = la puce (`utils/global-cfg.db`) ; MRAM 4,46 Mio visibles sur 5,5. Source : AGENTS « Matériel ». La correspondance REQ-101 à 105 n'est écrite ni dans CLAUDE.md §2 ni dans les notes.
13. **Références de commit** : **résolu** (constat). 35 des 83 journaux datés portent `modifie` = true (affichés avec `*` dans le tableau) ; ces mesures ne se rejouent pas exactement au commit indiqué.
