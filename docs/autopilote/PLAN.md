# Plan de l'autopilote

> **Code gelé le 2026-12-20 (référence v6.7).** Seuls le rapport et la documentation évoluent ; voir [docs/LIVRAISON.md](../LIVRAISON.md).

Ouvert le 2026-12-15. Tenu par le cerveau ; chaque jalon coché porte la mesure qui le prouve.

## Objectif

Gagner le défi MountAIn : la chaîne détection → classification la plus juste et la plus convaincante sur la carte,
**sur les deux cœurs** comme le demande l'architecture (REQ-024/025/026), robuste sur le terrain, avec des chiffres
mesurés et rejouables pour le rapport et la vidéo.

Point de départ (configuration du 2026-12-09, mesurée par l'équipe sur la carte, HP seul) :

| | Valeur | Étiquette |
|---|---|---|
| Détecteur MDv6-YOLOv10-c 416 × 416 | 59,0 ms, arène 1 217 184 o | MESURÉ |
| Cadence de la chaîne | 7,8 à 8,3 img/s | MESURÉ |
| Classifieur 10 espèces, 128 × 128, miroir | 7,1 ms par animal (deux inférences) | MESURÉ |
| Chaîne complète, 586 images iNat | 79,9 % | MESURÉ (rejeu J-Link) |
| Pièges photo Missouri, animaux retrouvés | 79,6 % | PC (int8, 416) |
| Pièges photo, animaux de 24 à 48 px retrouvés | ≈ 50 % | PC (mesuré en 320, à refaire en 416) |
| Pièges photo, images vides signalées | 23,7 % | PC |

**Référence carte actuelle (2026-12-19, v6.3, MESURÉ)** : tour 109,65 ms (9,06 img/s), détecteur 105 ms, `hp_stalls`/`hp_dropped` = 0 ; HP `0183bb0d…` + HE `4c812b8d…` (`artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/`). Rejeu 48 : 58 boîtes, espèces et logits identiques à `rejeu_fond12_c61.json`. **REQ-035 tenue** : 10/10 resets du HE seul repris en 0,43 / 0,485 / 0,64 s (min / moy / max), contre 1,23 à 4,31 s sur la v6.1. Classification HE 82,70 ms (v6.2, conversion Helium). Ne plus utiliser le HE `a30ece31…` (v6.1, fautif).

Points faibles à attaquer, par valeur : **petits animaux** (24–48 px), **un seul cœur** utilisé, **aucune mesure
terrain** (vraie caméra, nuit, énergie), **faux positifs** sur images vides.

## Jalons

### J0 — Socle Windows reproduit (agent 01)

- [ ] Modèles régénérés sur ce poste (détecteurs 416/320, jeu iNat alpes10, pièges photo, professeur, élève
      distillé) — `C:/Dev/AIDGE/_setup/regenerer_modeles.sh`, journal `_setup/regen.log`.
- [ ] Exports NPU de la configuration de référence (`sdk_eval_detector.py … --cls-range 16 --silu-table
      --rescale-maxpool`, `sdk_export_classifier.py --clipping KL`), chiffres PC identiques à ceux du 2026-12-09
      à ±0,5 point.
- [ ] Firmware `cpp/pipeline_runner` compilé sous Windows (GCC 13.3), flashé par `carte.py flasher`, rejoué par
      `replay_chain.py` : mêmes résultats que la référence TOSA, image par image.
- [ ] Une commande unique « banc carte » (build + flash + rejeu + enregistrement dans `artifacts/mesures/`),
      utilisable par tous les agents (REQ-028).
- [x] Banc 600 images (2026-12-16, `scripts/bench/banc_carte.py`, 586 images : 14 écartées hors champ par la
      référence). Carte = TOSA sur 586/586 en (b) (classifieur terrain03 KL40 : chaîne 81,40 % en TOSA et sur la
      carte, 0 image aux octets différents). (a) (classifieur 10 espèces KL, référence) : chaîne 77,82 % en TOSA et
      sur la carte, 586/586 identique (MESURÉ, `artifacts/mesures/20261216-104042-banc-600-classifieur.json`).
      Remarque : l'ensemble de 586 images n'est pas les 600 du critère ; mesures PC dans `artifacts/mesures/`.
- [x] Référence TOSA 512 + terrain03 sur les 586 images (PC, 2026-12-16, `artifacts/banc/exp-512-terrain03-f2dcb8f1/chain.json`,
      mesure `artifacts/mesures/20261216-131339-banc-600-tosa-terrain512.json`) : chaîne 80,38 %, animal retrouvé 90,1 %,
      espèce juste si retrouvé 89,2 %. Contre 416 + terrain03 (chaîne 81,40 %, animal retrouvé 91,5 %, espèce juste 89,0 %) :
      **−1,0 point** de chaîne, animal retrouvé −1,4 point ; le 512 coûte 5,4 img/s contre 8,8 img/s sur la carte (bi-cœur).
      Comparaison image par image (`scripts/bench/comparer_chaines.py`, détail `artifacts/banc/comparaison-416-512-terrain03.json`) :
      46 images discordantes, 20 gagnées / 26 perdues par le 512, écart non significatif (test des signes p ≈ 0,4).
      Le banc ne contient aucune boîte < 48 px : il ne mesure pas le gain visé sur les petits animaux
      (+12,4 pts sur 24–48 px, sous-jeu de 150 pièges photographiques).
      **512 maintenu par défaut ; léger déficit à surveiller sur les ≥ 192 px (net −4).**

Bloquant humain : installer SEGGER J-Link, brancher la carte sur PRG USB (J2), lancer une fois `tools-config` de
SETOOLS avec la carte.

### J1 — Les deux cœurs (agent 02)

- [ ] Détecteur sur HP, classifieur sur HE (U55-128), boîtes échangées par mémoire partagée (REQ-024/025/026).
      REQ-026 : échange par drapeaux en mémoire partagée, pas par MHU.
      T6 mesurée sur carte (2026-12-16, séquentielle : 48 images identiques au HP seul) ; T7 : 586 images rejouées (MESURÉ, 2026-12-16) : animal retrouvé 91,5 %, chaîne 77,8 %, 48 images communes identiques au rejeu 48 ; comparaison à la référence TOSA 600 en attente (agent 01).
- [x] Découpage MRAM/SRAM des deux images, TOC à deux entrées, flash en une commande (`dual_mem_check.py`,
      `carte.py flasher --hp … --he …@0x80300000`, 2026-12-16).
- [x] Mesure : cadence, latence de bout en bout, résultats identiques au HP seul sur le rejeu. T8 416 : 8,8 img/s
      (HP seul 7,8–8,3), rejeu identique sur 48 images. Config finale 512 + terrain03 (2026-12-16, MESURÉ, `lire_dual.py`) :
      0 animal 183 ms/tour, 5,39 img/s, `e2e_us` non défini sans animal ; 5 animaux (selftest) e2e 320 ms en moyenne,
      331 ms au plus, 4,58 img/s, `hp_stalls` 0, espèces identiques à la référence TOSA. REQ-003 tenue.
- [x] Pipelining : le HP détecte l'image n+1 pendant que le HE classe l'image n (T8, double tampon, `hp_stalls` = 0).
- [x] **Nouvelle référence carte v3 (2026-12-19, MESURÉ, branche `exp/redim-camera`)** : redimensionnement caméra
      séparable Helium, `artifacts/firmware/bicoeur-512-fond12-v3-redim-2026-12-19/`. Redimensionnement 45,5 → 32,85 ms,
      capture 49 → 34 ms, tour 183 → 169,6 ms (5,82 img/s), `hp_stalls`/`hp_dropped` 0. Identique à l'octet à l'ancien
      code ; rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé). Remplace la v2 comme défaut.
- [x] **Nouvelle référence carte v4 (2026-12-19, MESURÉ, branche `exp/helium-pretraitement`)** : prétraitement Helium + image RGB 512 en DTCM, `artifacts/firmware/bicoeur-512-fond12-v4-helium-2026-12-19/`. Tour 164,1 ms (prétraitement 3 ms, NPU 104 ms, affichage 17 ms, capture 34 ms, reste ~4 ms), **6,05 img/s**, `hp_stalls`/`hp_dropped` = 0. Identique à l'octet à la voie C sur la carte (0 octet différent sur 786 432 o pour 5 trames, 3 réelles et 2 injectées) ; rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé). Remplace la v3 comme défaut.
- [x] **Nouvelle référence carte v5 (2026-12-19, MESURÉ, branche `exp/affichage-sous-npu`, commit `8d0119e`)** : affichage N-1 dessiné pendant l'attente du NPU, `artifacts/firmware/bicoeur-512-fond12-v5-affichage-npu-2026-12-19/`. Tour 164,1 → **145,5 ms (6,78 img/s)**, détecteur 104 ms inchangé, `hp_stalls`/`hp_dropped` = 0 (`artifacts/mesures/20261219-075632-bi-coeur.json`). Rejeu 48 : 58/58 décisions et espèces, codes 54/58 (inchangé). Remplace la v4 comme défaut.
- [x] **Nouvelle référence carte v6 (2026-12-19, MESURÉ, branche `exp/double-tampon`)** : double tampon RGB, image N+1 capturée et redimensionnée pendant le NPU de N, `artifacts/firmware/bicoeur-512-fond12-v6-double-tampon-2026-12-19/`. Tour 145,5 → **109,9 ms (9,1 img/s)**, `npu_ms` 105, `hp_stalls`/`hp_dropped` = 0 (`artifacts/mesures/20261219-100855-bi-coeur.json`, `…-105911-bi-coeur.json`). Rejeu 48 : 58/58 décisions et espèces, codes 54/58. Gain : −35,6 ms.
- [x] **v6.1 robustesse (2026-12-19, MESURÉ, branche `exp/robustesse-he` c8748904, adoptée cycle 95)** : v6 + correctifs R6/R2. Tour 109,6 ms. R6 : 10/10 resets HP seul sans faute. R2 : reprise HE en 1,23 à 4,31 s (5 cas sur 6 > 2 s) → **REQ-035 non tenue** (corrigée par la v6.3). Archive `artifacts/firmware/bicoeur-512-fond12-v6.1-robustesse-2026-12-19/`, `dual_mem_check.py` OK. **Correction (cycles 99–102) : le HE `a30ece31…` est fautif (build non reproductible : 7 espèces sur 58 différentes, logits écartés ; le « 58/58 » annoncé était faux) — ne plus l'utiliser.** Référence juste : **v6.1b** = HP v6.1 `8b5d0e8e…` + HE v6 `fd378a57…` (`artifacts/firmware/bicoeur-512-fond12-v6.1b-2026-12-19/`), rejeu identique à c61.
- [x] **v6.2 HE Helium (2026-12-19, MESURÉ, cycle 106, intégration `422866d5`)** : conversion Helium de l'imagette droite côté HE adoptée (piste 49), miroir MVE exclu (fige le HE dans `ethosu_wait`, `DUAL_HE_MIRROR_MVE=OFF`). Classification HE 86,65 → 82,70 ms, `e2e_us` 273,7 ms (302 au plus, 5 animaux), tour 109,0 ms. Rejeu 48 : 58 boîtes, espèces et logits identiques à c61. Archive `…-v6.2-he-helium-2026-12-19/`.
- [x] **v6.3 reprise HE (2026-12-19, MESURÉ, cycle 111, branche `exp/reprise-he`) ; remplacée par la v6.4** : correctif R2 côté HE (`he_resume.hpp`, `npu_calm.hpp`). **REQ-035 tenue** : 10/10 reprises du HE en 0,64 s au plus (0,43 / 0,485 / 0,64), `hp_boot` constant. Tour 109,65 ms (9,06 img/s), rejeu 48 identique. Archive `…-v6.3-reprise-he-2026-12-19/`.
- [ ] **Annexe « Rapide », étape 1 (MESURÉ, `notes/2026-12-19-annexe-rapide.md`)** : tour 416 = 79,8 ms, 320 = 79,4 ms, 512 = 109 ms. **Plafond caméra ≈ 79,5 ms**, alors que le capteur est programmé à 33,3 ms par trame : 320 et 416 sont tous deux bornés par la caméra. **416 retenu comme « rapide et utile ».** **Étape 1 livrée sur v6.3 (MESURÉ, cycle 115)** : HP `ba832e4f…` + HE `4c812b8d…`, archive `artifacts/firmware/rapide-416-v6.3-2026-12-19/`. Scène vide : tour 79,75 ms (12,45 img/s), stalls/drops 0 ; selftest 4 animaux : tour 94,8 ms (10,5 img/s), `e2e_us` 187,7 ms (216 au plus), HE 66,6 ms. Rejeu 48 : 58 boîtes, rappel 0,8958, chaîne 0,7917, identique au rejeu v6.1b ; deux comparaisons, deux références : contre `artifacts/res/ref_tosa_fond12_m8_416_miroir_c126.json` (avec miroir) 58/58 décisions, espèces et codes ; contre la référence reclassée par `comparer_rejet_tosa.py --classifier exports/npu/fond12-2026-12-16-he --marge -8` (`comparer_rapide416_v63.json`) 58/58 décisions et espèces mais codes 52/58 (écarts de recadrage de 4 à 12 codes) ; l'ancienne `_c104` était sans miroir. Plafond ≈ 79,5 ms (416 comme 320) : il vient de l'enchaînement capture/redimensionnement, non du capteur. **Option A (capteur VGA, `exp/camera-vga`) suspendue** : 79,2 ms, trames noires.
- [x] **Seuil de détection : on garde 0,25, 0,15 écarté (PC, `notes/2026-12-19-seuil-et-rejet.md`, rejet fond12 à marge −8)** : Missouri 433 contre 434/685 animaux, 24–48 px 40 contre 41/97, images vides signalées 28 contre 38/329 ; rejeu 48 chaîne 0,8125 contre 0,8333, aucune espèce juste perdue. 0,15 gagne 1 animal pour 10 fausses alertes de plus.
- [x] **Annexe « Qualité » : 640 suspendu (PC, cycles 117–119, `notes/2026-12-19-annexe-qualite.md`)**. **Cause** : l'int8 comprime les scores de classe de la tête stride 32, étage après étage ; rapport des maxima int8/flottant 0,96 → 0,74 → 0,64 en 640, sans compression en 512. Aucun tenseur fautif unique, PSA non étayé ; variantes d'export MAX/KL/AA/calibration 128 sans gain (rejeu 48 de 33 à 40/48, contre 43/48 en flottant). **Après rejet fond12 à marge −8** (section E2) : le 640 à 0,25 / 0,15 / 0,10 retrouve 438 / 447 / 452 animaux sur 685, 40 / 42 / 43 sur 97 entre 24 et 48 px, signale 20 / 27 / 34 vides sur 329, chaîne au rejeu 48 de 0,7292 / 0,7708 / 0,7917 ; le 512 à 0,25 donne 433, 40, 28 et 0,8125. Écarts dans le bruit, pour environ 95 ms de NPU de plus (POSÉ). **E3 ensuite lancé et clos au cycle 148** (voir plus bas). Pistes restantes, non essayées : écrêtage par nœud sur `classes.2.1.0` et `classes.2.1.1`, calibration élargie limitée à la branche stride 32. Branche `exp/qualite-640` (362a59ff), non fusionnée.
- [ ] Suite du chemin chaud HP (audit `notes/2026-12-19-audit-boucle-hp.md`, gains [POSÉ], pistes 33 à 36 + nouvelles 39-43) : ~~affichage sous le NPU~~ (piste 39, **adoptée, v5**) ; ~~double tampon RGB~~ (piste 40, **adoptée, v6**) ; ~~recadrage des imagettes (piste 35, **adoptée, v6.5**)~~, affichage Helium (piste 34, ~−13 ms), ~~recadrage N sous NPU N+1 (piste 41, **adopté, v6.6**)~~, ~~hachage hors chemin nominal (piste 42, **adopté, v6.5**)~~, trame fraîche (piste 43), capture continue (piste 36, rétrogradée ~1 ms). Vela 5.2 (piste 37 bis, **écartée**). Vela A3/A6 (piste 37, abandonnées).
- [x] **Annexe « Qualité », E3 clos (MESURÉ, cycle 148, `exp/640-v67`, annexe Qualité)** : sur v6.7, 512 → 640, scène vide tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms ; selftest 5 animaux tour 118,05 → 286,6 ms, `e2e_us` 230,7/262,3 → 481,3/500,2 ms ; rejeu 48 rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292 (la carte égale la référence TOSA 640 : la perte vient de l'int8 en 640, pas du firmware) ; aucune trame noire, `hp_stalls`/`hp_dropped` 0. Gain seulement sur les petits animaux, sur PC (E1 : +3 animaux de 24–48 px, −14 images vides signalées). **Verdict : faisable, mesuré, non adopté ; le 512 reste le défaut.**
- [ ] Ordre suivant (cycle 125) : v5, v6, v6.2, v6.3, v6.4, v6.5, v6.6 et v6.7 **adoptées** (P1b mise de côté, miroir MVE exclu, option A capteur VGA suspendue, E3/640 clos au cycle 148, annexe Qualité close). Reste : (1) J4 terrain et livrables : le scénario de la vidéo est écrit (`docs/video/SCENARIO.md`, 8 plans, environ 150 s ; selftest 512 de la v6.3 archivé dans `artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/selftest/` pour le plan 6), le tournage reste à faire par l'humain ; lecture console REQ-023 (code présent, cavaliers J15 = geste humain) ; prochaine candidate : mesurer la v6.7 en « Rapide 416 » (même HE, donc même gain attendu au selftest, coût faible). Piste 34 (affichage Helium) déclassée au cycle 137 : 0 gain en 512. Énergie : décision humaine du 2026-12-20, le mode piège photographique n'est pas implémenté et l'énergie est retirée du rapport final (REQ-034 « non mesurée », estimation POSÉ dans `notes/2026-12-20-estimation-energie.md` : 115–265 mW système en continu à 9 img/s, facteur 2) ; (2) piste 51 suspendue avec le 640. Les 118 ms du détecteur sur le selftest sont expliqués (voir ci-dessous). La configuration est figée vers le 2026-12-24 ; rapport et vidéo le 2026-12-31.
- [x] Robustesse (piste 38, REQ-035) : **REQ-035 tenue sur la v6.3** (MESURÉ, cycle 111) : 10/10 resets du HE seul repris en 0,43 / 0,485 / 0,64 s ; R6 : 10/10 reprises du HP après reset seul (v6.1). **Défaut → Démarrage après 2 s fait côté HP : v6.4 (MESURÉ, cycle 125)** : sur erreur, le HP attend 2 s puis se réinitialise (SYSRESETREQ) ; 5/5 fautes d'inférence injectées donnent un HP repris en 2,24 à 2,28 s et une première classification HE 5,35 à 5,42 s après l'injection ; tour 109,65 ms inchangé, rejeu 48 identique. Images `artifacts/firmware/bicoeur-512-fond12-v6.4-defaut-hp-2026-12-20/` (HP `44321f62…` + HE `4c812b8d…`) : **v6.4 = référence de la carte**, intégrée (commit 2ae67f4c ; `DUAL_HP_DEFAUT=ON` par défaut, `=OFF` redonne le HP v6.3 ; builds contrôlés : HP `44321f62…`, `=OFF` `0183bb0d…`, HE `4c812b8d…`). Réserve : seule la faute d'inférence a été injectée (pas l'erreur caméra).
- [x] **v6.5 recadrage à tables (2026-12-20, MESURÉ, cycle 130, branche `exp/recadrage-helium` ce4b96f9, pistes 35 et 42)** : recadrage scalaire à tables `crop_fast.cpp`, sans Helium ; hachage FNV-1a désactivé par défaut (`-DDUAL_PATCH_HASH=ON` pour le remettre). Selftest 5 animaux v6.4 → v6.5 : tour 150,6 → 141,7 ms, `hp_crop_us` 23,8 → 14,4 ms, HE 82,8 → 84,8 ms (le retrait du hachage n'apporte rien au HE), `e2e_us` 272,9 → 264,3 ms ; scène vide 109,97 ms (inchangé). 0 octet d'écart (5 805 recadrages hôte, 10 imagettes carte), rejeu 48 identique. Gain réel −9,4 ms contre −17 posé. Archive `artifacts/firmware/bicoeur-512-fond12-v6.5-recadrage-helium-2026-12-20/` : **v6.5 = référence de la carte** ; la v6.4 reste archivée.
- [x] **v6.6 recadrage sous le NPU (2026-12-20, MESURÉ, cycle 133, branche `exp/recadrage-sous-npu`, piste 41)** : recadrage et `box.publish` de l'image N-1 dans le crochet NPU de l'image N (`-DDUAL_CROP_SOUS_NPU=ON` par défaut). Selftest 5 animaux v6.5 → v6.6 : tour 142,5 → 131,8 ms, `e2e_us` 264,5 → 258,1 ms, HE 84,8 → 84,2 ms, stalls et drops 0 ; scène vide 109,97 → 109,65 ms. Rejeu 48 identique, 0 octet d'écart sur 10 imagettes. Gain réel −10,7 ms pour ≤ 14 espérés. Repli non testé par injection. **v6.6 = référence de la carte** ; la v6.5 reste archivée.
- [x] **v6.7 arène du HE en SRAM0 (2026-12-20, MESURÉ, cycle 136, piste 52)** : le ralentissement du NPU au selftest venait de l'arène du HE, dans la même SRAM1 que celle du détecteur (`notes/2026-12-20-contention-npu-v66.md` ; détecteur 121,5 ms HE en marche, 105 ms HE arrêté), pas du travail du HP. `-DDUAL_HE_ARENA_SRAM0=ON` (arène HE en SRAM0 à 0x023B8400) : selftest 5 animaux v6.6 → v6.7 tour 131,03 → 118,05 ms, détecteur 121,47 → 108,5 ms, HE 84,2 ms inchangé, `e2e_us` 257,3 → 230,7 ms ; scène vide 109,65 ms inchangée ; rejeu 48 identique. **v6.7 = référence de la carte** (fusion en cours). Piste 34 déclassée : le travail HP sous le NPU (69 ms) ne déborde pas en 512 ; le « ≤ ~12 ms » du cycle 134 était faux.
- [x] **Détecteur 118 ms au selftest contre 105 ms à vide : expliqué** (`notes/2026-12-20-detecteur-selftest-118ms.md`). `npu_ms` englobe ce que fait le M55 du HP sous le NPU. Selftest 512 : travail en séquence 106,85 ms ; affichage seul sous le NPU (v5) 110,56 ms ; capture et affichage sous le NPU (v6.3) 117,25 ms. Hypothèse [POSÉ] : contention mémoire avec le NPU du HE qui classe en même temps. Le gain du double tampon reste net (selftest v6.3 : tour 153,97 ms, `e2e_us` 278 ms, 302 au plus).

- [x] **Clôture des pistes ouvertes, sans la carte (2026-12-31, SIMULÉ / PC, `notes/2026-12-31-cloture-pistes.md`)** : les deux images dans
      Renode (`scripts/dev/simuler_bicoeur.py`) ; R1 et caméra muette reproduits et corrigés par deux options OFF ; repli de la piste 41 testé ;
      trame fraîche (43) simulée, non adoptée ; Vela 5.3 (45) abandonnée. Reste : valider les deux options sur la carte.

### J2 — Petits animaux (agent 03)

- [ ] Référence 416 refaite sur les animaux de 24 à 48 px (pièges photo).
- [ ] Entrée non carrée 16:9 (moins de calcul perdu en bandes), puis montée en résolution permise par l'arène
      (480, 512…) et par SRAM6–9 (`cpp/extended_sram`).
- [ ] Tuiles / seconde passe sur zones (piste 9), seuil de confiance (0,25 contre 0,30).
- [ ] Verdict chiffré par piste dans PISTES.md.

### J3 — Classifieur et robustesse (agent 04)

- [ ] Top-1 int8 ≥ 85 % sur alpes10 (aujourd'hui 83,8 % ; `terrain03` 84,6 % sur le test, PC), sans perdre de vitesse sur le HE.
- [ ] Robustesse nuit / infrarouge et flou : jeu d'essai sous licence libre, augmentation, mesure. (`terrain03` adopté :
      nuit 64,2 % contre 54,2 % pour l'élève, PC, 201 images ; jeu à élargir, licences LILA BC non vérifiées.)
- [x] Rejet « inconnu » : classe `fond11` + marge −16, adopté par défaut sur la carte (piste 30, cycle 47 ; 58/58 boîtes identiques à TOSA, surcoût nul). Réserves : seuil réglé sur 10 fausses détections ; fonds alpins réels pas mesurés ; masquage LCD pas vu à l'écran.
- [ ] Images sombres (piste 32, PC, branche `exp/filtre-sombre` fusionnée) : **filtre écarté** (détecteur : 64,2 % nuit sans filtre, aucun filtre ne fait mieux ; imagette : égalisation +7,0 pts nuit mais rejet fond 16→12/18, faux rejets 22,9→10,4 %, jour inchangé ; 18 boîtes seulement, banc Missouri non élargissable). La suite est l'augmentation à l'entraînement (piste 31, `exp/augment-nuit` en cours).

- [x] **Marge de rejet −8 conservée (PC, `notes/2026-12-19-rejet-et-taille.md`)** : dans le domaine (iNat, taille simulée), le rejet reste faible quelle que soit la taille : 2,2 % en natif, 4,9 % à 32 px, top-1 des non rejetées 86–89 %. Sur Missouri, la perte de 63 à 40/97 entre 24 et 48 px vient surtout du domaine et des espèces inconnues : 24 % des espèces inconnues rejetées, contre 14 % des connues.

### J4 — Terrain (agent 05)

- [ ] Banc caméra réel (images projetées sur écran devant la caméra, ou scènes réelles) : rappel et faux positifs.
- [ ] Mode caméra (résolution, cadrage) adapté à l'entrée du détecteur (REQ-107).
- [x] Énergie (REQ-034) : **abandonnée, décision humaine du 2026-12-20** (retirée du rapport, « non mesurée »). Ancien énoncé : : mesure ou estimation sourcée, modes de veille. Non mesurée — décision humaine du 2026-12-16 (aucun instrument) ; méthode prête dans `notes/2026-12-16-mesure-energie.md`.
- [x] Affichage LCD (REQ-021/022) et statistiques locales, prêts pour la vidéo.
      Boîtes et noms d'espèces affichés au-dessus de chaque animal, avec le décalage d'un tour prévu (espèces de l'image N-1) :
      **validé à l'œil par l'humain le 2026-12-16, images HP `1c834a50` / HE `fab86c6b`** (détecteur 512 + classifieur terrain03).
      REQ-023 déjà dans le code (`cpp/detector_runner/main.cpp` l. 411-417 : temps HE, rtt, e2e, stalls sur la console) ; la lecture demande les cavaliers J15 (geste humain).

### En continu — Veille (agent 06)

- Nouvelles pistes chiffrables, relecture des verdicts, rapport des écarts entre mesures, idées des articles et
  des dépôts Alif / Aidge.
