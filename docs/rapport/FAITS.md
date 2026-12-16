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
| REQ-006 | ≥ 1 img/s | tenue | 5,4 img/s (scène vide), 4,58 img/s (5 animaux) | MESURÉ | TAB §bicoeur-512-fond12 (18:01, 18:02) |
| REQ-012 | ≤ 5 détections / image | tenue | 5 animaux traités sur l'image d'essai (selftest), 146 demandes / 146 réponses, 0 perte ; limite de 5 aussi dans le rejeu (`max-per-class 5`) | MESURÉ | AGENTS « Latence 0 / 5 animaux » ; TAB §resolution-detecteur (10:52) |
| REQ-016 | top-1 ≥ 80 % | tenue | top-1 int8 `fond12` 83,7 % (85,0 % avec miroir, celui du firmware), test 10 espèces ; `terrain03` 84,59 % (flottant 85,39 %) | PC | PISTES §30 (verdict fond12) ; TAB §classifieur-terrain03, §rejet-fond (17:35) |
| REQ-017 | rappel ≥ 70 % | tenue, sous réserve | banc 586 : animal retrouvé 88,91 % (512 + fond12) ; Missouri 1006, 416 int8 : 79,6 % ; sous-jeu 150 (enrichi en petits), 512 : 62,5 % ; **512 int8 sur Missouri 1006 non mesuré** (flottant GPU : 83,21 %) | PC | TAB §rejet-fond (17:41), §reference-pieges-photo, §res (08:05), §resolution-pieges-flottant-sq512 |
| REQ-018 | perte int8 ≤ 5 pts | tenue (proxy, pas un mAP) | rappel du détecteur 416, int8 contre flottant : 95,23 % contre 96,37 % (−1,1 pt, calculé) ; détecteur officiel 320, 296 images : 91,6 % int8 contre 93,2 % flottant (−1,6 pt, calculé) | PC | TAB §socle (02:58) ; AGENTS « Précisions et rappels » |
| REQ-019 | poids int8 | tenue | détecteur et classifieur exportés int8 (Aidge → TOSA → Vela) et exécutés sur la carte ; rejeu 48 images : 58/58 décisions identiques à la référence TOSA | MESURÉ | TAB §bicoeur-512-fond12 (17:58) ; AGENTS |
| REQ-020 | convolutions sur l'Ethos-U55 | tenue | `tout_sur_npu` = 1 pour les exports 416, 512, 640 ; sur carte : détecteur 512 en 104 ms de NPU (Vela : 101,2 ms) | PC (Vela) / MESURÉ (temps) | TAB §resolution-vela-sq512, §det640-export-vela ; TAB §resolution-detecteur (10:52) |
| REQ-024 | détecteur sur M55-HP | tenue | détecteur 512 sur HP, 104 ms | MESURÉ | TAB §bicoeur-512-fond12 (18:01) |
| REQ-025 | classifieur sur M55-HE | tenue | classification HE 88,05 ms pour 5 imagettes (miroir) | MESURÉ | TAB §bicoeur-512-fond12 (18:02) |
| REQ-026 | boîtes par mémoire partagée | tenue | aller-retour HP↔HE 3,7 µs en moyenne (min 3,5, max 4,0), 1 000 échanges, 0 erreur, 0 délai ; zone partagée 492 160 o en SRAM0 | MESURÉ | `artifacts/mesures/20261216-042648-bi-coeur.json` ; TAB §bi-coeur (04:26) ; AGENTS « Bi-cœur » |
| REQ-033 | boîte ≥ 24×24 px | partielle | rappel des animaux de 24–48 px : 62,9 % (61/97) en 512, 50,5 % (49/97) en 416, même sous-jeu 150 ; en 320, « une fois sur deux » | PC | PISTES §4 ; N:2026-12-16-resolution-416-512.md ; AGENTS |
| REQ-034 | ≤ 150 mW | **non mesurée** | aucun instrument de mesure du courant (décision humaine 2026-12-16) ; méthode prête | – | N:2026-12-16-mesure-energie.md ; PLAN J4 |

### 1.2 Autres exigences de CLAUDE.md §6

| REQ | Statut | Valeur / remarque | Étiq. | Source |
|---|---|---|---|---|
| REQ-004 SRAM ≤ 8 Mo | tenue | arène détecteur 1 840 800 o (scène vide, 512) ; zone partagée 492 160 o ; image caméra 1280×720 RGB565 = 1,76 Mio (PISTES §23) ; total non relevé en un seul chiffre | MESURÉ / POSÉ (total) | TAB §resolution-detecteur ; AGENTS ; PISTES §23 |
| REQ-005 MRAM ≤ 4,5 Mo | tenue | HP 2 028 800 o + HE 837 776 o = 2 866 576 o (somme calculée) ; `dual_mem_check.py` OK | MESURÉ | AGENTS « fond12 » |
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
| REQ-028 binaire par commande unique | non mesurée | non vérifiée dans les sources lues | – | – |
| REQ-029 programmation par SETOOLS / PRG USB | tenue | flash par `carte.py flasher` ; environ 75 s par flash (SDK) | MESURÉ | AGENTS « Flash » |
| REQ-030 AGPL v3 | non vérifiée | dépend de la licence d'Ultralytics ; voir §5 | – | CLAUDE.md §2 |
| REQ-031 50 à 100 000 lux, REQ-032 −10 à +40 °C | non mesurées | aucun banc de lumière ni de température ; J4 non fait | – | PLAN J4 |
| REQ-035 reprise NPU < 2 s, REQ-036 init caméra < 3 s | non mesurées | aucune mesure retrouvée | – | – |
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
| 512 | 104 ms [MESURÉ] (Vela 101,2) | 1 840 800 o [MESURÉ] | 5,4 img/s, tour 182 ms [MESURÉ] | flottant GPU 83,21 % ; int8 non mesuré sur 1006 ; sous-jeu 150 int8 : 62,5 % [PC] | 62,9 % (61/97, sous-jeu 150) [PC] ; flottant 66,67 % (Missouri 1006) [PC] | sous-jeu 150 : 10/49 [PC] | TAB §resolution-detecteur ; TAB §resolution-pieges-flottant-sq512 |

Verdict 384 : « n'apporte rien », la quantification perd 5 points sur les pièges (79,4 → 74,5 %) [PC] (N:2026-12-09-resolution-dix-especes-miroir-vote.md).
Coût du 512 contre le 416 : cadence −39 % (8,8 → 5,4 img/s, MESURÉ, source PISTES §4), gain +12,4 pts sur 24–48 px [PC, sous-jeu 150].
Rejeu carte, 48 images, 512 + terrain03 : 48/48 détections identiques, 43/43 espèces identiques, rappel 0,8958, chaîne 0,8333 [MESURÉ] (TAB §resolution-detecteur, 10:52).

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

`hp_stalls` et `hp_dropped` valent 0 sur toutes les lignes pipelinées. Rejeu carte 48 images, `fond12` : 58/58 décisions de rejet identiques à TOSA, 54/58 codes identiques (4 écarts de recadrage), 2 boîtes rejetées des deux côtés (TAB §bicoeur-512-fond12, 17:58).
Rejeu des 586 images sur la carte (T7, image T8) : rappel 91,47 %, chaîne 77,82 %, espèce 85,07 %, 0 écart (TAB §bi-coeur, 07:45).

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
| 28 / 640 carré | flottant : +5,1 pts sur 24–48 px (70,1 contre 65,0 %), int8 TOSA +4,1 pts (67,01 contre 62,89 %) ; Vela 195,2 ms, arène 3 456 Kio > SRAM1 (2,5 Mio) ; 640×384 : flottant 60,9 % contre 66,3 % (512 carré), 94,96 ms. **Pas de verdict écrit dans la fiche ; non mesuré sur carte** | PC | TAB §det640-tosa-int8-150, §det640-export-vela, §det640x384-* ; PISTES §28 |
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
4. **Rappel 512 int8 sur Missouri 1006 non mesuré** ; seuls le flottant GPU (83,21 %) et le sous-jeu 150 (62,5 %) existent.
5. **Images vides signalées = majorants** (annotation incomplète) ; 23,7 % en 416 ; audit à la main non fait (piste 24).
6. **Fonds alpins réels non mesurés** pour le rejet ; seuil réglé sur 10 fausses détections ; WSU = faune américaine, 94 cervidés et 29 vides signalés seulement dans la mesure `fond12` ; forte variance entre sites (perte de 19 % à −16 avec `fond11`).
7. **Nuit / IR** : 201 images de nuit, aucune espèce alpine de nuit ; 64,2 % de top-1 ; heuristique « niveaux de gris » confond IR et noir et blanc diurne ; jeu équilibré de ≥ 100 images IR de 24–48 px manquant (PISTES §31).
8. **Les espèces affichées sont celles de l'image N−1** (pipelining).
9. **Détecteur non réentraîné** (consigne) ; classifieur sur 10 espèces des Alpes + « fond » seulement.
10. **Bi-cœur en 640** non tenu en SRAM1 (arène 3 456 Kio) ; SRAM6–9 : débit NPU non mesuré.
11. **e2e sans animal non défini** : `e2e_us` garde la dernière valeur écrite ; ne pas la lire comme une mesure de scène vide (AGENTS).

## 7. Incohérences relevées entre sources

1. **Chaîne 416 : 79,9 % contre 77,82 %** sur le même banc de 586 images (TAB §reference-chaine contre §banc-600-classifieur) : classifieurs et réglages différents (miroir + vote contre régénéré sans vote). Ne pas les présenter comme une régression.
2. **« Animal retrouvé » 416** : 92,3 % (référence 09/12), 91,47 % (16/12) ; 512 : 90,1 % et 88,91 % ; le critère a changé (`iou ≥ 0,5` ajouté, « jour » 89,6 % contre 91,2 %). Harmoniser le critère avant publication.
3. **Rappel 24–48 px du 512 en flottant** : 66,67 % (TAB §resolution-pieges-flottant-sq512, Missouri 1006, tailles ramenées à 416), 64,95 % (§det640-flottant-1006, même jeu annoncé), 65 % (§res-flottant-gpu-640-1024, sous-jeu 150), 66,3 % (§det640x384-flottant-1006, 997 images communes) : causes (jeu, ventilation, seuil) non explicitées.
4. **Top-1 10 espèces de référence** : 83,8 % (AGENTS, PLAN, « g0 ») contre 81,53 % (élève régénéré du 2026-12-16, TAB §classifieur) ; `terrain03` 84,59 % est comparé à 83,8 % dans PISTES §16 alors que la ligne régénérée vaut 81,53 % : modèles distincts, à nommer explicitement.
5. **Cadence 416 pipelinée** : 8,8 img/s (T8, nouveau classifieur HE 46,5 ms) contre 7,8–8,3 img/s (HP seul) ; le gain du bi-cœur en 416 est faible (+6 à +13 %, calculé) et ne vaut que pour la scène vide.
6. **`e2e_us` avec 5 animaux** : 331 ms (max, `terrain03` et `fond12`) et 333 ms (`fond11`) ; classification HE 87,9 / 88,05 / 88,1 ms : écarts dans le bruit, mais trois valeurs pour la même configuration dans AGENTS, TAB et PISTES.
7. **Unité de la ligne T6** (TAB §bi-coeur 04:53) : colonnes `crop_us_he_par_image` = 15669 et `classify_us_he_par_image` = 21760 (µs, soit 15,7 et 21,8 ms) alors qu'une ancienne lecture les donnait en « ms par animal » ; la latence estimée 97 ms est une somme de trois mesures, non mesurée de bout en bout.
8. **Missouri : 1 196 images sur disque contre 1 006 évaluées** (PISTES §24 contre AGENTS) ; 685 animaux et 329 vides sont cités avec 1 006 images ; 1 014 serait la somme naïve : l'effectif exact des deux sous-ensembles est à préciser (997 images communes en 640×384).
9. **Tableau de tête de PISTES.md en retard** : pistes 4, 12, 19, 20, 27, 29, 30 affichées ⚪ ou 🟡 alors que leurs fiches portent un verdict (adopté ou abandon) ; piste 28 sans verdict malgré les mesures ; piste 10 « T8 en cours » alors que T8 est mesuré.
10. **AGENTS « les mesures Alif sur carte valent environ 2 × Vela »** contre nos mesures : 43 ms pour 52,2 ms estimés (320), 104 ms pour 101,2 ms (512) : l'estimation est à ±3 % à 512 et pessimiste à 320 ; la phrase générale est contredite par nos deux mesures.
11. **Nuit** : 64,2 % de top-1 (201 images de nuit, classifieur seul) contre 60,0 % d'animaux retrouvés de nuit (ct150, chaîne, 95 animaux) contre 97,5 % (banc, 40 images IR surtout des blaireaux) : trois mesures de natures différentes, à ne pas mélanger.
12. **Budget SRAM** : CLAUDE.md « ≤ 8 Mo » et 4,5 Mo de MRAM contre AGENTS « 13,5 Mo SRAM, 5,5 Mo MRAM » vus de la puce, dont 8 Mo/4,5 Mo visibles par un cœur avec le SDK ; la correspondance REQ-101 à 105 n'est pas écrite dans les sources lues.
13. **Références de commit** : plusieurs lignes du TABLEAU portent un `*` (arbre modifié) ; les chiffres cités ne sont donc pas tous rejouables au commit indiqué.
