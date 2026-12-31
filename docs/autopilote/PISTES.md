# Pistes d'amélioration

Numéros 1 à 11 : ceux du document du groupe (repris de la session macOS du 2026-12, dont le banc Docker sans carte
est abandonné). À partir de 12 : pistes ouvertes depuis, la carte étant disponible. L'agent 06 en ajoute au fil du
projet ; le cerveau tranche.

**Étiquettes** : MESURÉ (carte, firmware identifié) · PC (ce poste : TOSA, flottant, Vela) · SIMULÉ (Renode, sans
NPU) · POSÉ (hypothèse) · SOURCÉ (document). Une affirmation chiffrée sans commande rejouable n'a pas sa place ici.

**Format d'une fiche** : *Question* · *Référence à battre* · *Essai* · *Mesure de décision* · *Résultat* ·
*Verdict* · *Agent / branche*.

**États** : 🟢 ✅ adoptée ou répondue · 🔴 ⛔ abandonnée · 🟠 suspendue, demande la carte ou la caméra · ⚫ close sans suite.

**Clôture du 2026-12-31** : plus aucune piste n'est « à faire » ou « en cours ». Les verdicts ajoutés ce jour-là viennent du PC et du
simulateur, sans la carte : [notes/2026-12-31-cloture-pistes.md](../../notes/2026-12-31-cloture-pistes.md).

| # | Piste | État | Agent | Branche |
|---|---|---|---|---|
| 1 | Budget de calcul | 🟢 base mesurée | 01 | – |
| 2 | Chaîne complète | 🟢 HP seul (586 images), puis bi-cœur jusqu'à la v6.7 (rejeu 48 identique, MESURÉ) | 01 | – |
| 3 | Approche IA du classifieur | 🟢 `fond12` adopté (top-1 int8 83,7 %, 85,0 % avec miroir, PC) | 04 | `exp/classifieur-*` |
| 4 | Résolution d'entrée | 🟢 512 carré adopté par défaut du bi-cœur (le 416 reste sélectionnable) ; référence carte v3 (redim. Helium, tour 169,6 ms, MESURÉ) | 03 | `exp/resolution-*` |
| 5 | Analyse approfondie après détection | 🟢 par la classe « fond » (piste 30) ; 🔴 seconde passe (piste 29) | 03 / 04 | – |
| 6 | Statistiques locales | ⚫ non faite : aucune exigence ne la demande | 05 | – |
| 7 | Affichage | 🟢 boîtes, espèces et temps à l'écran ; sous le NPU depuis la v5, sans coût sur le tour en 512 (piste 39) | 05 | – |
| 8 | Disque externe | ⚫ non faite : aucune exigence ne la demande | 05 | – |
| 9 | Analyse récursive / tuiles | 🔴 abandonnée (mesurée en piste 27) | 03 | `exp/tuiles` |
| 10 | HP + HE, deux modèles | 🟢 adoptée (T6 séquentiel, T8 pipelinée mesurées sur carte) | 02 | `exp/bi-coeur` |
| 11 | Plusieurs animaux par image | 🟢 5 détections : tour 118,05 ms, bout en bout 230,7 ms (262,3 au plus), MESURÉ v6.7 | 02 / 03 | – |
| 12 | Entrée non carrée 16:9 | 🔴 non retenue (pas de gain en flottant) | 03 | `exp/entree-16x9` |
| 13 | SRAM6–9 pour l'arène | 🔴 abandonnée (SRAM8 8,8× plus lente pour le NPU, MESURÉ, E0) | 03 | – |
| 14 | Seuil de confiance 0,25 / 0,30 | 🟢 0,25 gardé (0,30 : −2 points sur 24–48 px en 416, PC ; 0,15 : piste 50) | 03 | – |
| 15 | Mode caméra adapté | 🟠 suspendue avec la piste 47 (demande la caméra et une scène éclairée) | 05 | `exp/camera-vga` |
| 16 | Images de nuit / infrarouge | 🟢 `terrain03` adopté (nuit 64,2 %) | 04 | `exp/nuit-ir` |
| 17 | Banc caméra réel | 🟠 non fait (demande la carte et la caméra) : limite à dire | 05 | – |
| 18 | Énergie | ⛔ abandonnée (décision humaine du 2026-12-20) | 05 | `exp/energie` |
| 19 | Pipelining HP / HE | 🟢 adoptée (T8 double tampon mesurée sur carte) | 02 | `exp/pipeline-bi-coeur` |
| 20 | Rejet « espèce inconnue » | ⚫ non retenue : 17 % des inconnus rejetés seulement (PC), pas dans le firmware ; limite à dire | 04 | `exp/rejet-inconnu` |
| 21 | Vote temporel et suivi des boîtes | 🟢 vote (HP seul, `cpp/pipeline_runner`) ; ⚫ ni vote ni suivi dans le bi-cœur : limite à dire | 04 | – |
| 22 | Budget mémoire et protocole bi-cœur chiffrés | 🟢 adoptée (T6 et T8 mesurés, plan validé) | 02 | `exp/bi-coeur-memoire` |
| 23 | Zoom adaptatif sur le plein cadre caméra (SAHI déclenché) | 🔴 abandonnée (essayée en piste 29) | 03 | `exp/deux-passes` |
| 24 | Faux positifs : audit de l'annotation, classe « fond », calibration du domaine | 🟢 classe « fond » (piste 30) ; ⚫ audit à la main non fait : limite à dire | 03 / 04 | – |
| 25 | Nuit / IR : jeu d'essai du détecteur et du classifieur | 🟢 jour et nuit séparés et mesurés (pistes 31 et 32, PC) | 04 | `exp/nuit-ir` |
| 26 | Dossier de démonstration : scénario, tableau avant/après | 🟢 `docs/video/SCENARIO.md`, mode démo, `docs/HISTORIQUE.md` | 05 | – |
| 27 | Tuiles 2×512 sur image 16:9 (SAHI-like) | 🔴 abandon | 03 | `exp/tuiles` |
| 28 | 640 carré avec arène en SRAM6–9 | ⚫ clos (E3 mesuré au cycle 148 : faisable, non adopté, le 512 reste le défaut ; tour 260,6 ms, rappel rejeu 0,8125 contre 0,8958) | 03 | `exp/640-v67`, `exp/qualite-640`, `exp/det640`, `exp/det640-carte` |
| 29 | Deux passes : plein champ 512 + zoom natif sur zones douteuses | 🔴 abandon | 03 | `exp/deux-passes` |
| 30 | Seuil 0,15 + classe « fond » au classifieur (sans tuile) | 🟢 adoptée sur carte (fond12, marge −8) | 03 / 04 | `exp/seuil-fond` |
| 31 | Nuit/IR : perte mesurée de la chaîne 512 + terrain03, leviers restants | 🟢 mesurée (PC) ; ⚫ leviers restants non essayés : limite à dire | 04 / 03 | `exp/nuit-ir` |
| 32 | Filtre / égalisation des images sombres : détecteur écarté (64,2 % nuit sans filtre, aucun ne fait mieux) ; imagette écartée (égalisation +7,0 pts nuit mais rejet fond 16→12/18, faux rejets 22,9→10,4 %, jour inchangé ; 18 boîtes seulement, banc Missouri non élargissable) | 🔴 détecteur ; 🔴 imagette | 04 | `exp/filtre-sombre` (fusionnée) |
| 33 | Prétraitement Helium + image RGB 512 en DTCM | 🟢 Helium adopté (v4 : 9 → 3 ms, MESURÉ) ; 🔴 RGB en DTCM (aucun gain) | 02 | `exp/helium-pretraitement` |
| 34 | Affichage LCD en Helium | ⚫ déclassée (cycle 137 : aucun gain en 512, le travail HP sous le NPU, 69 ms, ne déborde pas ; ne servirait qu'en Rapide 416) | 02 | `exp/affichage-helium` (non commencée) |
| 35 | Recadrage des imagettes précalculé + Helium | ✅ adoptée (v6.5, cycle 130) | 02 | `exp/recadrage-helium` |
| 36 | Capture en mode continu | ⚫ close : le HAL la refuse, ~1 ms à gagner [POSÉ] | 02 / 05 | – |
| 37 | Vela : A3 (poids en SRAM, gain 0,11 ms) et A6 (Concat 0,2 %) abandonnées ; levier réel : 60 Rescale 22,8 ms (22,5 %) et 2 MatMul PSA 35,5 ms (35,1 %) | 🔴 A3/A6 ; 🔴 Rescale (piste 44, 0 ms sur la carte) ; ⚫ PSA (demande un réentraînement) | 03 | fusionnée (commit `69320cf`) |
| 38 | Robustesse : reprise après erreur caméra ou inférence (REQ-035) | ✅ adoptée (v6.4 : R6 ✅, R2 ✅ 0,64 s au plus, Défaut → Démarrage ✅ 2,24 à 2,28 s) ; R1 et caméra muette : reproduits et corrigés au simulateur, options OFF à valider sur la carte | 02 | `exp/reprise-defaut` / `exp/robustesse-he` |
| 39 | Affichage sous le NPU (audit boucle HP, piste 1) | ✅ adoptée (référence v5) | 01 | fusionnée (commit `8d0119e`) |
| 40 | Double tampon RGB + redimensionnement N+1 sous le NPU N (audit, piste 2) | ✅ adoptée (v6) | 02 | `exp/double-tampon` (fusionnée) |
| 41 | Recadrage des imagettes N sous le NPU N+1 (audit, piste 3) | ✅ adoptée (v6.6, cycle 133) ; repli testé au simulateur | 02 | `exp/recadrage-sous-npu` |
| 42 | Hachage des imagettes hors du chemin nominal (audit, piste 4) | ✅ adoptée (v6.5, cycle 130) | 02 | `exp/recadrage-helium` |
| 43 | Trame fraîche (latence, pas tour) (audit, piste 5) | 🟠 simulée, non adoptée : l'ordre de la fiche ralentit le tour ; un autre ordre donne −77 ms d'âge d'image, à mesurer sur la carte | 02 | – |
| 44 | Passe Aidge Rescale P1/P1b (prospection 3) | 🔴 mise de côté (gain PC seulement) | 03 | `exp/passe-rescale` |
| 45 | Essai Vela 5.3 (prospection 3) | 🔴 abandonnée (PC : 98 % des commandes du NPU identiques, `Rescale` 60 → 60) | 03 | – |
| 46 | Étalonnage estimateur Vela 5.1 sur 320/416/512 (prospection 3) | 🟢 faite : total à moins de 3 % de la carte, mais pas le gain par famille | 03 | – |
| 47 | 4 registres AE/AWB manquants pour capteur réduit / VGA (prospection 3) | 🟠 suspendue (plafond hors capteur ; option A VGA : 79,2 ms, scène noire même en 720p, non jugée sur l'image) | 02 | `exp/camera-vga` |
| 48 | Vela 5.2 (prospection 3) | 🔴 écartée (gain d'estimateur seulement) | 02 | `exp/vela52` |
| 49 | Prétraitement Helium côté HE (P3 : `rgb888_mirror_to_codes_mve`, option `DUAL_HE_FAST_PREPROCESS`, gain visé −9 à −10 ms sur `classify_us`) | ✅ adoptée (v6.2 : conversion Helium, −3,95 ms ; miroir MVE exclu) | 02 | `exp/he-helium` |
| 50 | Seuil de détection 0,15 en production (avec rejet fond12, marge −8) | 🔴 écartée (0,25 gardé : +1 animal pour +10 fausses alertes) | 03 | – |
| 51 | Écrêtage par nœud de la tête stride 32 (640) | ⚫ close avec le 640 | 03 | – |
| 52 | Arène du HE en SRAM0 (contention SRAM1 avec le détecteur) | ✅ adoptée (v6.7, cycle 136) | 02 | `-DDUAL_HE_ARENA_SRAM0=ON` |

---

## 1. Budget de calcul

*Question.* Combien coûte chaque étape sur la carte, et où va le temps ?
*Référence.* 2026-12-09 : détecteur 416 = 59,0 ms (MESURÉ), recadrage 4,7 ms et classifieur 7,1 ms par animal,
7,8–8,3 img/s. Voir `artifacts/mesures/TABLEAU.md` (`reference-chaine`).
*Essai.* Refaire sur ce poste (J0) puis tenir ce budget à jour à chaque adoption.
*Agent.* 01.

## 2. Chaîne complète

*Question.* La chaîne entière, rejouée par J-Link, rend-elle exactement la référence TOSA ?
*Référence.* 586 images iNat : 79,9 % (MESURÉ, 2026-12-09), identique à la référence image par image.
*Essai.* J0 : même mesure sur ce poste, firmware compilé sous Windows.
*Mesure de décision.* Identité image par image ; écart ≤ 0,5 point sinon enquête.
*Agent.* 01.

*Clôture (2026-12-31).* Refait sur ce poste : carte = TOSA sur 586/586 images (HP seul, `terrain03`), puis rejeu de 48 images identique
à chaque version jusqu'à la v6.7 (MESURÉ, AGENTS.md).

## 3. Approche IA du classifieur

*Question.* Peut-on gagner en top-1 int8 sans ralentir (HE : U55-128 à 160 MHz) ?
*Référence.* `alpes10_mobilenetv2_050_128_ema_mix_kd_g0` : 83,8 % en int8 (PC).
*Essais.* Largeur 0,75 ; 160 × 160 ; plus de données (iNat, licences libres vérifiées) ; distillation plus longue ;
QAT si la PTQ d'Aidge le permet ; augmentation « piège photo » (flou, bruit, noir et blanc).
*Mesure de décision.* Top-1 int8 sur le même test + temps HE (Vela puis carte).
*Agent.* 04.

*Clôture (2026-12-31).* Réponse : `terrain03` puis `fond12` (piste 30), top-1 int8 83,7 %, 85,0 % avec le miroir du firmware (PC).
Largeur 0,75 : pas de poids pré-entraînés, entraînement en échec. Imagette 160 : +3,5 points sur iNat, −5,5 la nuit (PC). QAT : aucun essai noté.

## 4. Résolution d'entrée

*Question.* Quel gain sur les petits animaux à 480 ou 512, et à quel coût ?
*Référence.* Pièges photo : 79,6 % retrouvés en 416, 75,6 % en 320 (PC) ; arène 416 = 1,22 Mo.
*Essai.* Export 480 / 512 / 16:9 (piste 12), arène dans SRAM0+1 ou SRAM6–9 (piste 13), rappel par taille d'animal
(`scripts/detector/eval_camera_traps.py`).
*Mesure de décision.* Rappel 24–48 px et global ; img/s sur la carte ≥ 1 (REQ-006).
*Agent.* 03.
*Verdict (2026-12-16, PC, définitif sur PC).* 512 carré adopté comme candidate : int8 TOSA sur les 150 images du
sous-jeu, rappel 24–48 px 62,9 % contre 50,5 % en 416 (+12,4 points), images vides signalées 10/49 pour les deux.
Vela 101 ms contre 59 ms, arène 1 797 Kio, MRAM 1 645 Kio.
*Carte (2026-12-16, MESURÉ, bi-cœur 512 + terrain03, scène vide).* Tour 182 ms (capture 49, prétraitement 9, détecteur 104, décodage 0,5, affichage 17), **5,4 img/s** contre 8,8 en T8 416 (tour 112 ms) ; arène 1 840 800 o (Vela 1 840 128) ; `hp_stalls` 0, `hp_dropped` 0. Rejeu de 48 images : 0 différence avec la référence TOSA 512. Coût : −39 % de cadence pour +12,4 points en 24–48 px (PC) ; REQ-003 et REQ-006 tenus.
*Décision (orchestrateur, 2026-12-16).* **512 carré adopté par défaut du bi-cœur** (fusion de `exp/detecteur-512`) ; le 416 reste accessible par `-DDUAL_DETECTOR=416`. Images : `artifacts/firmware/bicoeur-final-512-terrain03-2026-12-16/`. Reste : `e2e_us` avec animaux.
*Banc 586 images (PC, 2026-12-16, `scripts/bench/comparer_chaines.py`).* 512 contre 416 + terrain03 : 46 images discordantes,
20 gagnées / 26 perdues, écart non significatif (test des signes p ≈ 0,4) ; aucune boîte < 48 px dans le banc, le gain 24–48 px n'y est pas mesuré.
Léger déficit à surveiller sur les ≥ 192 px (net −4) ; 512 maintenu par défaut.
Détails : [notes/2026-12-16-resolution-416-512.md](../../notes/2026-12-16-resolution-416-512.md).

## 5. Analyse approfondie après détection

*Question.* Une boîte douteuse (score entre 0,15 et 0,35) relancée en recadrage agrandi confirme-t-elle ou
infirme-t-elle l'animal ?
*Essai.* Seconde passe du détecteur sur la zone, ou classifieur avec une classe « fond ».
*Mesure de décision.* Faux positifs sur images vides (référence 23,7 %, PC) sans perte de rappel.
*Agent.* 03 / 04.

*Clôture (2026-12-31).* Les deux essais ont été faits sous d'autres numéros : seconde passe du détecteur abandonnée (piste 29),
classe « fond » du classifieur adoptée (piste 30, images vides signalées 52 → 17 sur 229, PC).

## 6. Statistiques locales

*Question.* Quelles statistiques utiles garder sur la caméra (passages par espèce, heures) sans coûter de mémoire ?
*Essai.* Compteurs en SRAM, affichés sur le LCD.
*Agent.* 05.

*Clôture (2026-12-31).* Non faite. Aucune exigence ne la demande ; idée à garder pour les caméras de MountainEdge.

## 7. Affichage

*Question.* L'affichage (REQ-021/022) est-il lisible pour la vidéo, et que coûte-t-il (6 à 9 ms mesurés) ?
*Agent.* 05.

*Clôture (2026-12-31).* Boîtes, espèces, scores et temps sont à l'écran (REQ-021 à 023). Le dessin (18 à 19,5 ms en 512) se fait sous
le NPU depuis la v5 : il ne rallonge plus le tour (MESURÉ, piste 39).

## 8. Disque externe

*Question.* Enregistrer les imagettes classées (carte SD) ? Faible priorité : pas d'exigence, coût matériel.
*Agent.* 05.

*Clôture (2026-12-31).* Non faite : pas d'exigence.

## 9. Analyse récursive / tuiles

*Question.* Découper l'image caméra en tuiles chevauchantes à la résolution du détecteur retrouve-t-il les petits
animaux mieux qu'une image réduite ?
*Essai.* 2 × 1 tuiles 16:9 (ou 3 × 2) + fusion NMS des boîtes ; coût = n × détecteur.
*Mesure de décision.* Rappel 24–48 px, img/s.
*Agent.* 03.

*Clôture (2026-12-31).* Mesurée en piste 27 : abandonnée.

## 10. HP + HE, deux modèles

*Question.* Détecteur sur HP, classifieur sur HE, boîtes par mémoire partagée : cadence et latence ?
*Référence.* HP seul : 7,8–8,3 img/s.
*Essai.* Deux images MRAM (adresses distinctes, TOC à deux entrées : `carte.py flasher --hp … --he …@0x…`), SRAM
découpée, synchronisation MHU (exemples `dual_core_mhu_hp/he` d'E7 Twin et d'Alif), arène classifieur côté HE.
*Mesure de décision.* Résultats identiques au HP seul sur le rejeu ; img/s ; latence par image.
*Résultat (MESURÉ, 2026-12-16, branche `orch/02`).* T6 : chaîne séquentielle HP + HE sur la carte, 48 images
rejouées, résultats identiques à la référence HP seul. Par image : détecteur 59,0 ms ; HE : recadrage 15 669 µs et
classification 21 760 µs, par image (et non « ms par animal »). Latence de bout en bout **calculée** ≈ 97 ms (somme), **non mesurée**.
T8 (pipelining) mesuré : voir fiche 19.
*Verdict (2026-12-16, MESURÉ) : **adoptée**.* La chaîne bi-cœur séquentielle tient sur la carte (REQ-024/025/026 remplies),
résultats identiques au HP seul sur 48 images rejeuées, 58 boîtes. Arène détecteur 416 = 1 217 184 o (SRAM1 HP) ; arène classifieur ≈ 265 Kio (SRAM1 HE). Zone partagée 492 160 o dans SRAM0 (`0x02340000`–`0x023B8280`). MRAM : HP `0x80008000` 1,98 Mio, HE `0x80300000` 0,84 Mio.
*Agent.* 02.

## 11. Plusieurs animaux par image

*Question.* Le coût par animal (recadrage + classifieur) reste-t-il acceptable à 5 animaux ? Classement séquentiel
ou par lot ?
*Agent.* 02 / 03.

*Clôture (2026-12-31, MESURÉ, v6.7).* Oui, en séquentiel sur le HE : 5 animaux, tour 118,05 ms (109,65 en scène vide), HE 84,2 ms,
bout en bout 230,7 ms en moyenne et 262,3 au plus (REQ-003 ≤ 1 000 ms).

## 12. Entrée non carrée 16:9

*Question.* La caméra est en 16:9 : une entrée 512 × 288 (ou 640 × 352) évite de calculer des bandes vides.
Combien de rappel pour le même coût ?
*Essai.* Export ONNX non carré du détecteur (vérifier les ancres et le décodeur C++ / Python), Vela, puis carte.
*Agent.* 03.
*Verdict (2026-12-16, PC).* Pas de gain sur le jeu flottant des pièges photo : 512×288 retrouve 47,7 % des animaux de
24–48 px, contre 50,5 % pour le 416 carré (`artifacts/mesures/`, étiquette PC). Non retenue en int8 ; le 16:9 reste à mesurer si le besoin
revient. Détails : [notes/2026-12-16-resolution-416-512.md](../../notes/2026-12-16-resolution-416-512.md).

## 13. SRAM6–9 pour l'arène

*Question.* Placer l'arène (ou l'image) dans SRAM6–9 libère SRAM0/1 pour monter en résolution ; quel coût en
vitesse (blocs à 160 MHz, 7 à 9 fois plus lents en écriture CPU) ?
*Agent.* 03.

*Clôture (2026-12-31).* Abandonnée : essai E0 de l'annexe Qualité (MESURÉ), arène en SRAM0 aussi rapide qu'en SRAM1, SRAM8 8,8 fois plus
lente. Les SRAM6–9 restent utilisables pour des données lues rarement.

## 14. Seuil de confiance

*Question.* 0,25 (POSÉ) ou 0,30 : quel compromis rappel / faux positifs sur les pièges photo ?
*Agent.* 03.

*Clôture (2026-12-31).* 0,25 gardé : à 0,30 le rappel sur 24–48 px passe de 50,5 à 48,5 % en 416 (PC,
`notes/2026-12-16-resolution-416-512.md`) ; 0,15 écarté en piste 50.

## 15. Mode caméra adapté

*Question.* Configurer le MT9M114 pour une sortie proche de l'entrée du détecteur (CLAUDE.md §2) gagne-t-il en
temps de capture et de prétraitement ?
*Agent.* 05.

*Clôture (2026-12-31).* Suspendue : l'essai VGA (piste 47) n'a rien fait gagner sur le tour et la scène était noire. Reste le gain de
mémoire (1,3 Mo de SRAM0). Demande la caméra et une scène éclairée.

## 16. Images de nuit / infrarouge

*Question.* Les pièges photo de nuit sont en niveaux de gris IR : le classifieur entraîné sur iNat en couleur
tient-il ? Jeux libres (LILA BC : licences à vérifier une par une).
*Verdict (2026-12-16, PC, int8, élève g0 contre `terrain03`).* **Adopté : `terrain03`** (élève distillé + augmentation
terrain `--terrain 0.3`). Test alpes10 : 84,6 % (g0 : 83,8 %). Nuit / IR (201 images) : 64,2 % contre 54,2 % (+10
points). Jour iNat (6 espèces) : 83,1 % contre 81,5 %. **Abandonné : `terrain05`** (83,6 % sur le test, 63,2 % de
nuit). Source : `notes/2026-12-16-classifieur-regenere-et-augmentation-terrain.md` ; mesures
`artifacts/mesures/` (`classifieur-terrain03`, `classifieur-nuit-jour-*-terrain03`). Reste : jeu de nuit à ~200 images
(taille à élargir, piste 25).
*Agent.* 04.

## 17. Banc caméra réel

*Question.* Rappel et espèces sur de vraies prises de vue (écran devant la caméra, figurines, scènes extérieures),
pas seulement en rejeu J-Link.
*Agent.* 05.

*Clôture (2026-12-31).* Non fait : aucune précision n'a été mesurée à travers la vraie caméra, toutes viennent d'images de test (PC ou
rejeu). C'est la première limite à dire au jury.

## 18. Énergie

**Abandonnée (décision humaine du 2026-12-20)** : mode piège photographique non implémenté, énergie retirée du rapport final (REQ-034 « non mesurée »). Toute piste de veille / basse consommation est abandonnée. Estimation POSÉ conservée : `notes/2026-12-20-estimation-energie.md`.

*Question.* Consommation moyenne (REQ-034, ≤ 150 mW POSÉ) : mesurable avec le matériel disponible ? Sinon,
estimation sourcée (fiches Alif) et modes de veille entre deux images.
*Agent.* 05.

## 19. Pipelining HP / HE

*Question.* HP détecte l'image n+1 pendant que HE classe l'image n : cadence = max(détecteur, classifieur) ?
*Référence.* T6 séquentiel : scène vide 183 ms (5,4 img/s en 512, 8,8 img/s en 416 T8), 5 animaux 216 ms (4,6 img/s).
*Essai.* Double tampon : HP écrit l'image N+1 pendant que HE classe l'image N, mailbox `released_seq` / `done_seq`,
MHU pour réveiller sans scrutation active.
*Mesure de décision.* img/s scène vide et avec 0/1/5 animaux ; latence `e2e_us` ; `hp_stalls` = 0 (HE ne bloque pas
HP) ; résultats identiques au séquentiel sur le rejeu (48 images, 58 boîtes).
*Résultat (MESURÉ, 2026-12-16, `artifacts/mesures/20261216-055818-bi-coeur.json`).* T8 double tampon en 416 :
scène vide 112 ms (8,8 img/s) vs 118 ms séquentiel (HP seul 416) ; `hp_stalls` = 0, `hp_dropped` = 0. `e2e_us` 117 ms
moyenne, 131 ms max sur 3 images avec animaux (REQ-003 ≤ 1 000 ms tenue). Classification HE 46,5 ms (`rtt_us`) ;
recadrage HP 4,7 ms (`hp_crop_us`). Rejeu 48 images : 0 différence avec la référence TOSA 416 (rappel 0,8958, chaîne
0,8125). Le pipelining ajoute un tour de latence à l'affichage de l'espèce (réponse du HE lue à l'image suivante).
Configuration par défaut depuis cycle 53 : détecteur 512 + classifieur `fond12` (HE), où T8 n'est plus utilisé
(tour 182 ms, 5,4 img/s). T8 416 reste sélectionnable par `-DDUAL_DETECTOR=416 -DDUAL_CLASSIFIER=ancien`.
*Verdict (2026-12-16, MESURÉ) : **adoptée**.* Le pipelining double tampon fonctionne sur la carte, cadence préservée
(HE < détecteur), zéro stall, résultats identiques. En 416 : gain +10 % cadence (8,8 vs 7,8–8,3 img/s) pour 0
coût de précision. En 512 (défaut) : le détecteur 104 ms domine, le pipelining n'apporte pas de gain de cadence
visible sur scène vide (5,4 img/s inchangée) mais évite les stalls si HE > 104 ms.
*Agent.* 02.

## 20. Rejet « espèce inconnue »

*Question.* Un animal hors des 10 espèces ne doit pas recevoir un nom au hasard : seuil sur la marge ou classe
« autre » ; taux de faux noms sur des espèces hors liste.
*Référence.* Classifieur `terrain03` (10 espèces) : top-1 int8 84,6 % (brut), 85,5 % (miroir). Jeu inconnus : 630
imagettes Missouri (cerf, sanglier, écureuil, renard, lièvre, chevreuil) hors alpes10, licence CDLA-Permissive-1.0.
*Essai.* Seuil sur la marge miroir (top-1 − top-2 sur codes moyennés int8) ; calcul sans flottant.
*Mesure de décision.* AUROC connu/inconnu ; taux de rejet des inconnus à top-1 connu ≥ 83,5 % (≤ 2 pts de perte).
*Résultat (PC, 2026-12-16, `notes/2026-12-16-classifieur-regenere-et-augmentation-terrain.md` § Cycle 12,
`artifacts/rejet_inconnus/terrain03-kl40.json`).* AUROC 0,811 (marge miroir). Seuil **marge ≥ 6 codes** : rejette
17,3 % des inconnus (17,3 % jour) pour 4,4 % de connus rejetés, top-1 connu retenu 83,8 % (−1,7 pt vs base sans
rejet). Miroir améliore de +0,9 pt le top-1 connu et l'AUROC. Sans miroir : marge ≥ 5 codes, 13,5 % rejet,
top-1 82,9 %. Biais : seuil choisi sur le même test qui sert à le mesurer (pas de calibration séparée).
*Verdict (PC) : **reportée — non mesurée sur carte**.* La règle marge ≥ 6 codes est un porte de rejet
provisoire, mais : (1) seulement 1 inconnu sur 6 rejeté ; (2) non intégrée au firmware ; (3) jeu d'inconnus sans
humains ni véhicules (cas terrain fréquent) ; (4) pas de jeu de calibration distinct. Une vraie classe « fond »
(piste 30) est plus prometteuse pour les faux positifs du détecteur ; le rejet d'espèces inconnues reste à
valider avec un jeu plus large et une calibration séparée.
*Agent.* 04.

## 21. Vote temporel et suivi des boîtes

*Référence.* Vote adopté (`-DPIPELINE_VOTE=ON -DVOTE_MIN_MARGIN=8`) : 72,2 % → 75,5 % d'espèces justes (PC).
*Question.* Suivre les boîtes d'une image à l'autre (IoU) pour voter par animal et non par image ?
*Agent.* 04.

*Clôture (2026-12-31).* Le vote n'est que dans `cpp/pipeline_runner` (HP seul) ; le firmware à deux cœurs affiche l'espèce de chaque image.
Le suivi des boîtes n'a pas été commencé.

## 22. Budget mémoire et protocole bi-cœur chiffrés

*Précise la piste 10, sans la remplacer.*
*Question.* Quel découpage de SRAM0 (4 Mio), SRAM1 (2,5 Mio) et quel protocole MHU + boîtes en mémoire partagée
tiennent à deux cœurs, et la cadence dépend-elle du HE ?
*Référence à battre.* HP seul : 7,8–8,3 img/s ; par animal 4,7 ms recadrage + 7,1 ms classifieur (MESURÉ, TABLEAU
`reference-chaine`). Arène détecteur 416 = 1 217 184 o ; arène classifieur ≈ 0,25 Mio (AGENTS.md, Vela).
*Essai.* (1) Plan écrit avant tout code : zone image, arène HP, arène HE, mailbox (5 boîtes × quelques octets +
compteur de séquence), adresses MRAM des deux images. (2) Estimation du classifieur sur HE : AGENTS.md donne un
rapport HE/HP de 3 à 4 pour un même modèle, soit environ 20–30 ms par animal à 7,1 ms sur HP [POSÉ, à mesurer :
Vela HE donne 6,1 ms NPU pour MobileNetV2-0.5 en 128, avant recadrage et miroir], donc 5 animaux ≈ 100–150 ms sur HE.
(3) Recadrage sur HP (il lit l'image) ou HE (il lit la SRAM partagée, plus lent, cf. SRAM6–9 7 à 9 fois plus lents
en écriture) : à mesurer. (4) Sources, vérifiées par recherche le 2026-12-16 (résumés des pages, dépôts non ouverts) : sur
https://github.com/alifsemi, `alif_ensemble-vscode-multicore` est un projet multicœur « Hello » : le HE lit les
commandes de la console et les transmet au HP par MHU, avec deux paires de MHU (SESS requises). `ensemble_SDK`
donne le tableau des exemples HE / HP ; `alif_LowPowerDemo_StopMode` fait réveiller HP par HE via MHU. Ces exemples
échangent des commandes courtes, pas une zone de boîtes : rien ne prouve encore la mémoire partagée de la piste 22.
Le dépôt `dual_core_mhu` cité avant n'a pas été trouvé : nom retiré [POSÉ, à vérifier dans l'organisation]. Doc
Alif ASRM0002 (mémoire partagée, §2.5 selon un extrait) : à lire, https://alifsemi.com/download/ASRM0002.
*Résultat (MESURÉ, 2026-12-16, branche `orch/02`).* T6 : chaîne séquentielle HP + HE sur la carte, 48 images
rejouées, résultats identiques à la référence HP seul. Par image : détecteur 59,0 ms ; HE : recadrage 15 669 µs et
classification 21 760 µs, par image (et non « ms par animal »). Latence de bout en bout **calculée** ≈ 97 ms (somme), **non mesurée**.
T8 (pipelining) **mesuré** : double tampon en 416, scène vide 112 ms (8,8 img/s), `hp_stalls` = 0, `e2e_us` 117 ms
moyenne sur images avec animaux, rejeu 48 images identique à la référence (cf. fiche 19). Configuration par défaut
depuis cycle 53 : détecteur 512 × 512 (HP) + classifieur `fond12` (HE, 10 espèces + « fond », export MAX), rejet
du fond à marge −8.
*Mesure de décision.* img/s bout en bout et latence par image avec 0, 1 et 5 animaux ; résultats identiques au HP
seul sur le rejeu (586 images). Gain espéré : cadence ≥ HP seul si HE ≤ 59 ms par image ; sinon limiter les
animaux classés par image au budget HE [POSÉ].
*Coût.* Moyen à élevé (deux builds, MRAM, TOC) ; la carte est unique et verrouillée.
*Valeur concours.* Maximale : REQ-024/025/026 sont des exigences, une chaîne mono-cœur ne les remplit pas.
*Agent.* 02.

## 23. Zoom adaptatif sur le plein cadre caméra

*Précise les pistes 5 et 9 : elles ne disent pas d'où vient la résolution.*
*Question.* Le détecteur voit aujourd'hui l'image réduite (1280 × 720 vers 416 : facteur 3,1, soit un animal de
24 px à 416 qui en fait ≈ 74 px à la source). Un recadrage 416 × 416 pris dans le cadre natif, déclenché seulement
là où le passage réduit est douteux, retrouve-t-il les petits animaux sans payer n tuiles à chaque image ?
*Référence à battre.* 24–48 px retrouvés : ≈ 50 % (PC, mesuré en 320 ; à refaire en 416, jalon J2) ; détecteur
416 = 59 ms.
*Essai.* Passe 1 sur l'image réduite ; si une boîte a un score entre 0,15 et 0,25 (piste 5) ou si l'image
précédente avait une détection, passe 2 sur le recadrage natif autour de cette zone, fusion NMS. Hors PC : 2 × 1
tuiles fixes comme borne haute (2 × 59 ms ≈ 118 ms, ≈ 5 img/s [POSÉ]). Contrainte : la caméra doit fournir le plein
cadre (piste 15) et la SRAM contenir l'image (1280 × 720 RGB565 = 1,76 Mio).
*Source.* F. C. Akyon, S. O. Altinuc, A. Temizel, « Slicing Aided Hyper Inference and Fine-tuning for Small Object
Detection », https://arxiv.org/abs/2202.06934 (vérifié le 2026-12-16 sur le résumé). Gains publiés, en AP, sur VisDrone
et xView (images aériennes), détecteurs FCOS, VFNet, TOOD : inférence seule +6,8, +5,1 et +5,3 ; avec fine-tuning
par tranches, cumul +12,7, +13,4 et +14,5. Le résumé écrit « % » sans dire points ou relatif : lire le texte
intégral avant de citer. Ordre de grandeur sur d'autres jeux et modèles, pas notre résultat (le « +5 à +7 » de la
fiche précédente ne vaut que pour l'inférence seule). Code : https://github.com/obss/sahi.
*Mesure de décision.* Rappel 24–48 px et global sur Missouri (PC), images vides signalées (ne doivent pas
augmenter), puis img/s moyen sur la carte ≥ 1 (REQ-006) et si possible ≥ 5.
*Coût.* Moyen (prétraitement, fusion, mémoire) ; pas d'entraînement.
*Valeur concours.* Haute : c'est le point faible n° 1 du plan.
*Agent.* 03.

*Clôture (2026-12-31).* Essayée sous le nom « deux passes » (piste 29) : +1,0 à +2,1 points sur 24–48 px pour un critère de +3.
Abandonnée.

## 24. Faux positifs : audit de l'annotation, classe « fond », calibration du domaine

*Précise les pistes 5 et 14.*
*Question.* Les 23,7 % d'images vides signalées sont-ils de vraies fausses alarmes ? AGENTS.md les dit
« majorants : l'annotation oublie des animaux ». Que peut-on retirer sans perdre de rappel ?
*Référence à battre.* 23,7 % de 329 images vides, rappel 79,6 % (PC, int8, 416, seuil 0,25). Courbe du 2026-12-09 :
0,30 donne 19,8 %, 0,35 donne 16,7 % ; flottant 29,2 % contre int8 23,7 % : le flottant fait pire, donc la
quantification n'est pas seule en cause (note 2026-12-09, tableau de résolution).
*Essai.* (1) Audit à la main des boîtes signalées sur les 329 images (ou un échantillon de 100) : combien sont de
vrais animaux ? Sans cela, tout gain chiffré sur ce nombre est fragile. (2) Classifieur à classe « fond »
entraînée sur les faux positifs du détecteur (négatifs difficiles) : coût HE nul de plus. (3) Rejet sur taille ou
rapport d'aspect aberrants. (4) Étalonnage de la quantification avec images du domaine (pièges photo, nuit) : le
SDK règle l'échelle sur une seule image (AGENTS.md) ; `sdk_eval_detector.py` en prend plusieurs, vérifier la
diversité.
*Mesure de décision.* Faux positifs vérifiés à la main (pas le majorant), rappel inchangé (± 0,5 point), même jeu.
Gain espéré : sous 15 % mesuré à rappel égal [POSÉ] ; borne basse sûre = seuil 0,30 (−3,9 points, +perte de
rappel à lire dans la note).
*Coût.* Faible (audit) à moyen (classe fond : entraînement, agent 04).
*Valeur concours.* Haute pour la vidéo : une fausse alarme sur scène vide se voit tout de suite.
*Agent.* 03 (audit, seuil), 04 (classe fond).

*Clôture (2026-12-31).* La classe « fond » a été entraînée et adoptée (piste 30). L'audit à la main des images « vides » n'a pas été
fait : les taux de fausses alertes restent des majorants, à présenter comme tels.

## 25. Nuit / IR : jeu d'essai du détecteur et du classifieur

*Précise la piste 16, qui ne parle que du classifieur.*
*Question.* Détecteur et classifieur tiennent-ils sur images nocturnes infrarouges en gris ? Le classifieur est
connu fragile : « 72 % d'espèces justes » sur ces images contre ≈ 86 % ailleurs (note 2026-12-09, ligne 146), à
relire pour la définition exacte du jeu.
*Référence à battre.* Missouri : rappel et espèces séparés jour / nuit (aujourd'hui mélangés) : à produire,
PC puis carte.
*Essai.* (1) Séparer le jeu existant en jour / nuit (critère : saturation de l'image ≈ 0) et rapporter les deux
rappels du détecteur, sans entraîner. (2) Augmentation du classifieur : conversion en gris aléatoire, bruit, flou
(piste 3). (3) Vérifier ce que la caméra MT9M114 donne vraiment la nuit : filtre IR coupant ou non, éclairage
IR : sans cela, le jeu d'essai peut ne pas ressembler à la caméra [POSÉ]. Jeux LILA BC : licence à vérifier un par
un.
*Mesure de décision.* Rappel et top-1 par condition, int8 ; jeu nuit ≥ 100 images annotées pour éviter une
mesure fragile.
*Coût.* Faible pour (1), moyen pour (2).
*Valeur concours.* Moyenne à haute : REQ-031 (50 à 100 000 lux) et le terrain réel.
*Agent.* 04.

*Clôture (2026-12-31).* Point (1) fait en pistes 31 et 32 (PC) ; point (2) fait (`terrain03`, piste 16) ; point (3) impossible sans
la caméra de nuit.

## 26. Dossier de démonstration : scénario et tableau avant/après

*Précise la piste 17.*
*Question.* Qu'est-ce qui convainc le jury en vidéo et en soutenance (14 janvier 2027) ?
*Référence à battre.* État actuel : 7,8–8,3 img/s, 79,9 % de chaîne sur iNat, jamais une démonstration devant la
vraie caméra (aucune détection vue par la caméra le 2026-12-08, scène vide).
*Essai.* (1) Banc : images de tests projetées sur un écran devant la caméra (animaux de tailles diverses, scène
vide, nuit), même scénario rejoué à chaque version. (2) Sur le LCD : nom, score, temps par étape, cœur utilisé
(HP / HE). (3) Un tableau unique « avant/après » généré depuis `artifacts/mesures/`, chaque ligne avec sa
commande rejouable. (4) Plan B filmé à l'avance si la carte tombe. Rappel : REQ-023 impose les temps sur la
console série.
*Mesure de décision.* Scénario de 3 minutes sans intervention, rappel ≥ 70 % sur le banc (REQ-017), cadence
affichée, énergie estimée (piste 18).
*Coût.* Faible à moyen ; dépend du banc (agent 05) et du bi-cœur (22).
*Valeur concours.* Haute pour la note, nulle sinon : à caler sur le calendrier (livrables 2026-12-31).
*Agent.* 05.
*Clôture (2026-12-31).* `docs/video/SCENARIO.md`, mode démo (`notes/2026-12-20-mode-demo.md`) et tableau des versions
(`docs/HISTORIQUE.md` §3).

---

## 27. Tuiles 2×512 sur image 16:9 (SAHI-like)

*Question.* Découper l'image caméra 1280 × 720 en 2 tuiles chevauchantes de 512 × 512 (décalage horizontal de 256 px, chevauchement 256 px), lancer le détecteur 512 sur chacune, puis fusionner les boîtes par NMS : combien de rappels gagnés sur 24–48 px pour quel coût en latence ?

*Référence à battre.* Détecteur 512 carré unique : 62,9 % de rappel 24–48 px (PC, int8 TOSA, 150 images pièges photo, seuil 0,25) ; 104 ms NPU (MESURÉ, carte HP) ; 5,4 img/s en bi-cœur complet.

*Essai.* Export du détecteur 512 existant ; prétraitement : deux recadrages 512 (gauche 0–512, droite 512–1024 avec chevauchement) depuis le cadre natif 1280×720 RGB565 (1,76 Mio). 2 × 104 ms = 208 ms NPU ; + recadrages CPU (≈ 10 ms d'après AGENTS.md, SRAM1 1421 Mo/s écriture). Total estimé NPU + CPU : 220–240 ms ; cadence ≈ 4–4,5 img/s. Arène inchangée (1 840 800 o, réutilisée séquentiellement). MRAM inchangée.

*Source.* SAHI (Akyon et al., arXiv:2202.06934, vérifié 2026-12-16) : sur VisDrone et xView (aérien), inférence seule +5,1 à +6,8 AP ; +12,7 à +14,5 AP avec fine-tuning. Pas de réentraînement ici : gain attendu inférence seule. Ordre de grandeur comparable sur d'autres jeux/modèles, pas notre résultat.

*Mémoire.* Arène 1,84 Mo dans SRAM1 (OK, < 2,5 Mo). Image caméra 1,76 Mo dans SRAM0 (OK, < 4 Mo). Pas de SRAM étendue nécessaire.

*Latence estimée.* 220–240 ms (NPU ×2 + recadrages) → cadence 4,2–4,5 img/s (REQ-006 ≥ 1 tenue, REQ-003 ≤ 1000 ms tenue).

*Gain attendu.* +5 à +7 points de rappel 24–48 px (PC, inférence seule SAHI) : 62,9 % → ~68–70 %. Globale estimée +3 à +4 points.

*Risque.* Chevauchement imparfait : animal coupé à la jointure → boîte fragmentée → perte. NMS sur boîtes de deux inférences : seuil IoU 0,45 (REQ-011) peut ne pas fusionner si les boîtes sont très différentes. Fausses alarmes : 2× passages → potentiellement 2× FP sur bandes vides.

*Mesure qui tranche.* Rappel 24–48 px et global sur 150 images pièges photo (PC, int8 TOSA) + img/s sur carte (bi-cœur, scène vide). Si rappel < 65 % ou img/s < 3 → abandon.

*Coût.* Faible (pas de réentraînement, modèle existant, prétraitement seul). Code : ~150 lignes C++ recadrage + NMS fusion.

*Valeur concours.* Haute : attaque le point faible n° 1 (petits animaux) sans réentraînement.

*Agent / branche.* 03 / `exp/tuiles`.

*Résultat (PC, TOSA int8, `scripts/detector/eval_tuiles.py`, 2026-12-16, `par_seuil_ref416`, seuil 0,25).* Les images du jeu font 2048×1536 ou 1920×1080 : le carré central de la passe 1 couvre déjà toute la hauteur, donc deux tuiles côte à côte n'augmentent pas la résolution (même échelle, seule la largeur latérale en plus, hors des références) et n'ont pas été mesurées. Le seul moyen d'augmenter la résolution est de découper le carré central : grille 2×2, recouvrement 12 %, zoom ≈ 1,8 (variante G4 = 4 passes, G4P = G4 + vue entière = 5 passes). **Mesuré sur 50 images seulement** (1 sur 3 du sous-jeu de 150 ; 36 boîtes 24–48 px) : la machine, partagée, ne donnait que ~6 images par tranche de 8 min. Référence 512 seul sur les mêmes 50 images (lignes de `ct150-sq512.json`).

| | passes | NPU | rappel global | 24–48 px | vides signalées | animaux en trop / image |
|---|---|---|---|---|---|---|
| 512 seul | 1 | 104 ms | 59,0 % | 58,3 % (21/36) | 3/12 | 0,11 |
| G4 | 4 | 416 ms | 56,4 % | 58,3 % (21/36) | 2/12 | 0,29 |
| G4P | 5 | 520 ms | 61,5 % | 61,1 % (22/36) | 4/12 | 0,37 |

*Verdict : abandon.* Critère (+5 points sur 24–48 px) non atteint : 0 point (G4) et +2,8 points soit une boîte (G4P), pour 4 à 5 fois le coût NPU (≈ 2 img/s), et nettement plus de fausses alarmes (en trop ×3). Confirme la piste 29 : les petits animaux manqués ne le sont pas faute de pixels seulement. Effectif trop faible pour conclure finement (±1 boîte = ±2,8 points) ; le sens est néanmoins clair. Non essayé : 1×3 (même échelle que la passe 1, pas de gain de résolution). Sorties : `artifacts/res/ct150-tuiles-s50-{G4,G4P}.json`.

---

## 28. 640 carré avec arène en SRAM6–9

*Question.* Monter le détecteur à 640 × 640 (facteur 2,0 vs 1280 → animal 24 px à 640 = 48 px natif) en plaçant l'arène d'activation dans SRAM6–9 (5,25 Mio, cadencée 160 MHz, 7 à 9× plus lente en écriture CPU que SRAM1) : la latence NPU reste-t-elle acceptable ?

*Référence à battre.* 512 : 104 ms NPU (carte), arène 1 840 800 o, rappel 24–48 px 62,9 % (PC). Vela 512 = 101,2 ms, arène 1,84 Mio.

*Essai.* Export détecteur 640 (ONNX existant ou généré depuis YOLOv10n ReLU sans PSA, même famille). Vela sur 640 (YOLOv10n ReLU sans PSA, tableau AGENTS.md) : 63,3 ms NPU estimé, pic SRAM 2,54 Mio. 2,54 Mio > 2,5 Mio (SRAM1) → **arène ne tient pas en SRAM1**. Il faut la placer en SRAM6–9 (SRAM8 = 2 Mio seul insuffisant, SRAM6B+7+8 = 3,5 Mio contigus possible). Débit NPU vers SRAM6–9 : inconnu (mesure `cpp/sram_probe` = CPU seulement). Alif AWPR0003 modélise la mémoire modem à 0,200 × horloge + 53 cycles latency vs SRAM 0,889 × horloge + 5 cycles : facteur ~4–5 plus lent côté NPU aussi [POSÉ].

*Mémoire.* Arène 2,54 Mio → SRAM6B (1 Mio) + SRAM7 (0,5 Mio) + SRAM8 (2 Mio) contigus = 3,5 Mio disponibles (script `extended_sram.ld` le permet). Poids 1,65 Mio dans MRAM (OK). Image caméra 1,76 Mio dans SRAM0 (OK).

*Latence estimée.* Si NPU ralenti ×4–5 : 63 ms → 250–315 ms NPU seul. + capture/prétraitement/affichage ≈ 60 ms → tour 310–375 ms. Cadence 2,7–3,2 img/s (REQ-006 tenue, REQ-003 tenue).

*Gain attendu.* Rappel 24–48 px estimé +8 à +12 points vs 512 (extrapolation 320→416 +4,1 pts, 416→512 +12,4 pts : rendement décroissant mais 640 voit 48 px natif pour un animal de 24 px à 512). Cible : 70–75 % rappel 24–48 px.

*Risque.* **NPU ralenti par SRAM lente non mesuré** : le facteur ×4–5 est une hypothèse Alif, pas un chiffre carte. Si NPU ×2 seulement : tour ~170 ms, 5,9 img/s (très bon). Si ×8 : tour > 500 ms, < 2 img/s (limite). Consommation SRAM6–9 (REQ-034 ≤ 150 mW) : coût statique à mesurer. Arène discontinue (3 blocs) : Vela doit accepter une arène non contiguë (TFLM `arena_buffer` unique) → risque bloquant.

*Mesure qui tranche.* Temps NPU sur carte avec arène en SRAM8 (2 Mio contigus, mesurable seul) vs SRAM1. Si NPU > 200 ms → abandon. Vérifier contiguïté arène Vela avant d'investir.

*Coût.* Moyen (script lien, `extended_sram`, export 640). Pas de réentraînement.

*Valeur concours.* Haute si NPU < 200 ms (70 %+ rappel petits animaux, 2+ img/s). Moyenne sinon.

*Agent / branche.* 03 / `exp/640-v67` (E3 sur la carte), `exp/qualite-640` (E1 à E2, PC), `exp/det640`, `exp/det640-carte`.

*Résultat flottant (PC, GPU, 2026-12-16, 150 images, seuil 0,25, ventilation `par_seuil_ref416`, `artifacts/res/ct150-flot-gpu{512,640}.json`).* Le 640 gagne **+5,1 points sur 24–48 px** sur le 512 en flottant (70,1 % contre 65,0 %, soit 68 contre 63 boîtes sur 97) et +4,8 points de rappel global, avec moins de vides signalées (8/49 contre 10/49). Le flottant surestime le rappel de 1 à 2 points par rapport à l'int8 : le gain int8 attendu est donc plutôt de +3 à +4 points, à confirmer en TOSA int8 (non mesuré). Coût NPU du 640 sur le MDv6 : non mesuré sur carte. Au-delà, le 768 n'apporte rien sur 24–48 px (67,0 %, vides 12/49) ; le 1024 monte le rappel global à 74,0 % mais signale 18 vides sur 49.

*Verdicts E0 et E1 (annexe « Qualité », `notes/2026-12-19-annexe-qualite.md`).*
- **E0** : arène en SRAM0 aussi rapide qu'en SRAM1 ; SRAM8 **8,8× plus lente**.
- **E1 (PC, int8, 1 006 images Missouri, 640 contre 512) : passe.** Seuil 0,25 : animaux 549 → 550 sur 685 ; 24–48 px 63 → 66 sur 97 ; images vides signalées 81 → 67 sur 329. Seuil 0,15 : 561 → 570 ; 64 → 69 ; 112 → 91. Gain global faible (+1 animal à 0,25), gain 24–48 px de +3 boîtes sur 97 (+3 à +5 points) et moins de fausses alertes ; fragile (97 boîtes, écarts d'une à cinq boîtes).
- **E1 passée, gain effacé par le rejet du fond à l'étape E2** (438 contre 433 animaux sur 685, 40 contre 40 en 24–48 px, chaîne au rejeu 48 de 0,73 contre 0,81, cf. ci-dessous). **Piste suspendue (PC, cycles 117–119, annexe Qualité, `exp/qualite-640` 362a59ff non fusionnée).** L'int8 comprime les scores de la tête stride 32 (maxima int8/flottant 0,96 → 0,74 → 0,64 en 640). Après rejet fond12 (−8), 640 à 0,25 : 438 animaux/685, 40/97 entre 24 et 48 px, chaîne 0,7292 au rejeu 48, contre 433, 40 et 0,8125 pour le 512 : écarts dans le bruit pour ≈ 95 ms de NPU de plus (POSÉ).
- **E3 clos (MESURÉ, cycle 148, `exp/640-v67`, annexe Qualité)** : sur v6.7, 512 → 640, scène vide tour 109,65 → 260,6 ms (3,8 img/s), détecteur 105 → 208 ms ; selftest 5 animaux tour 118,05 → 286,6 ms, `e2e_us` 230,7/262,3 → 481,3/500,2 ms ; rejeu 48 rappel 0,8958 → 0,8125, chaîne 0,8125 → 0,7292 (la carte égale la référence TOSA 640 : la perte vient de l'int8 en 640, pas du firmware) ; aucune trame noire, `hp_stalls`/`hp_dropped` 0. Gain seulement sur les petits animaux, sur PC (E1 : +3 animaux de 24–48 px, −14 images vides signalées). **Verdict : faisable, mesuré, non adopté ; le 512 reste le défaut.**

---

## 29. Deux passes : plein champ 512 + zoom natif sur zones douteuses

*Question.* Passe 1 : détecteur 512 sur l'image réduite (coût 104 ms). Si aucune boîte > 0,25 OU si au moins une boîte a un score entre 0,15 et 0,25 (zone douteuse), passe 2 : recadrer 512 × 512 dans le cadre natif 1280×720 autour de cette zone (facteur 2,5 ×, animal 24 px à 512 = 60 px natif), relancer le même détecteur 512, fusionner par NMS. Coût payé **seulement sur les images douteuses**.

*Référence à battre.* 512 unique : 104 ms, 62,9 % rappel 24–48 px. Images douteuses estimées : 20–30 % (seuil 0,15–0,25 peu fréquent sur pièges photo, à mesurer).

*Essai.* Même export 512. Passe 2 : recadrage CPU natif 512 (SRAM0, 1,76 Mio dispo) → NPU 104 ms. Image vide (0 détection) : pas de passe 2. Image claire (> 0,25) : pas de passe 2. Image douteuse : 1 passe 2.

*Mémoire.* Arène 1,84 Mo SRAM1 (réutilisée). Image complète 1,76 Mo SRAM0. Recadrage 512 × 512 RGB565 = 0,5 Mio dans SRAM0 ou SRAM1.

*Latence estimée.*
- Scène vide / claire (70–80 %) : 104 ms (inchangé) → 9,6 img/s théorique, 5,4 img/s bi-cœur réel (inchangé).
- Image douteuse (20–30 %) : 2 × 104 = 208 ms NPU + recadrage → 220–240 ms → 4,2–4,5 img/s sur ces images.
- **Moyenne pondérée** (25 % douteuses) : 0,75 × 104 + 0,25 × 220 = 133 ms NPU → ~7,5 img/s théoriques, ~4,3 img/s bi-cœur (REQ-006 et REQ-003 tenues).

*Gain attendu.* Rappel 24–48 px sur images douteuses : zoom natif voit l'animal à 60 px vs 24 px → gain local estimé +15 à +20 points (SAHI zoom déclenché). Global : +3 à +5 points (0,25 × 15–20) → 66–68 % rappel 24–48 px. Fausses alarmes : passe 2 seulement si score 0,15–0,25 → n'ajoute pas de FP sur images vides pures.

*Risque.* Détection de la zone douteuse : boîte 0,15–0,25 mal localisée → recadrage décalé → animal raté. Solution : élargir le recadrage (ex. 768 × 768 natif → 307 × 307 à 512, arène 1,05 Mio, toujours OK) ou prendre plusieurs recadrages chevauchants (coût ×2–3). Coordination HP/HE : passe 2 ajoute de la latence avant classification → `e2e_us` variable.

*Mesure qui tranche.* Rappel 24–48 px par classe d'image (vide, claire, douteuse) sur 150 images pièges photo (PC) + img/s moyen sur carte bi-cœur (scène mixte). Si gain global < +3 pts ou img/s < 4 → abandon.

*Coût.* Faible (logique conditionnelle, modèle unique, pas de SRAM étendue).

*Valeur concours.* Très haute : gain ciblé sur les cas difficiles, coût payé seulement quand nécessaire, cadence préservée sur le gros des images.

*Agent / branche.* 03 / `exp/deux-passes`.

*Résultat (PC, TOSA int8, 150 images, `par_seuil_ref416`, seuil 0,25 ; 2026-12-16, `scripts/detector/eval_deux_passes.py`, sorties `artifacts/res/ct150-2passes-{A,B,C}.json`).* Passe 2 = fenêtre native 512 (768 → 512 au bord ou si grande boîte) centrée sur la détection douteuse la mieux notée, fusion NMS 0,45, 5 au plus.

| | rappel global | 24–48 px | vides signalées | passes 2 | NPU moyen |
|---|---|---|---|---|---|
| 512 seul (référence) | 62,5 % | 62,9 % (61/97) | 10/49 | 0 % | 104 ms |
| A : bas 0,15 ou boîte < 48 px | 63,5 % | 63,9 % (62/97) | 10/49 | 11,3 % | 115,8 ms |
| B : bas 0,15 seul | 63,5 % | 63,9 % | 10/49 | 11,3 % | 115,8 ms |
| C : bas 0,10 ou boîte < 48 px | 64,4 % | 65,0 % (63/97) | 10/49 | 17,3 % | 122,0 ms |

*Verdict : abandon.* Le critère (+3 points sur 24–48 px, ≤ +2 vides) n'est pas atteint : +1,0 (A/B) et +2,1 points (C), soit 1 à 2 animaux de plus sur 97 ; vides inchangées. Cause : les animaux manqués n'ont le plus souvent aucune détection, même faible, qui déclencherait un zoom (la règle ne rattrape que les 11–17 % d'images douteuses). La règle « petite boîte » n'ajoute rien (A = B). Seule piste restante : zoom systématique (tuiles), à coût NPU ×2 ou plus, hors budget cadence. Effectif faible (97 boîtes) : ±1 boîte = ±1 point.

---

## 30. Seuil 0,15 + classe « fond » au classifieur (sans tuile)

*Question.* Abaisser le seuil de confiance du détecteur de 0,25 à 0,15 (REQ-010) pour capter plus de petites boîtes, puis envoyer **toutes** les boîtes 0,15–0,25 au classifieur HE avec une 11ᵉ classe « fond » (entraînée sur les faux positifs du détecteur). Le classifieur rejette le fond : pas de nom affiché, pas de FP visible. Coût HE seulement sur les boîtes basses.

*Référence à battre.* Seuil 0,25 : rappel 24–48 px 62,9 % (512, PC), FP images vides 10/49 = 20,4 %. Seuil 0,30 (note 2026-12-16) : rappel 24–48 px 48,5 % (-14,4 pts), FP 19,8 %. Flottant à 0,25 : FP 29,2 % (pire qu'int8).

*Essai.* Export détecteur inchangé. Classifieur : réentraîner MobileNetV2-0.5 128 11 classes (10 espèces + fond) avec dataset iNat + échantillons de FP du détecteur (négatifs difficiles). Export HE inchangé (arène ~0,25 Mio). Temps classifieur par imagette : 7,1 ms × 2 (miroir) = 14,2 ms (mesuré). Si 2 boîtes 0,15–0,25 par image → +28 ms HE.

*Mémoire.* Arène classifieur ~0,25 Mio dans SRAM1 HE (OK, budget 0,5 Mio). Poids +1 classe : ~0,7 Mo MRAM (inchangé, < 1 Mo). Pas de SRAM étendue.

*Latence estimée.* HP : 104 ms (inchangé). HE : 7,1 ms × 2 par animal (miroir). Si 3 animaux détectés (dont 1–2 en 0,15–0,25) : +14 à +28 ms HE. Bi-cœur pipeliné : HE en parallèle, `hp_stalls` = 0 si HE < détecteur (104 ms). 5 animaux = 71 ms HE < 104 ms → **cadence inchangée** (5,4 img/s). Latence `e2e_us` +14–28 ms par boîte basse.

*Gain attendu.* Rappel 24–48 px : seuil 0,15 vs 0,25. Note 2026-12-16 : 0,30 perd 2 pts vs 0,25 en 416 (48,5 % vs 50,5 %). Extrapolation inverse : 0,15 gagne ~2–4 pts sur 24–48 px. + classe fond retire les FP visibles (le classifieur dit « fond » → pas d'affichage). Cible : rappel 65–67 %, FP affichés < 10 % images vides.

*Risque.* Classe « fond » doit être bien séparée : si classifieur confond fond/espèce → faux noms (pire que FP). Entraînement : faut-il des milliers de FP ? (Piste 24 : audit FP → échantillons). Temps HE : si 5 boîtes 0,15–0,25 → 71 ms HE, encore < 104 ms HP → OK. Mais si HE ralentit (autre modèle) → goulot.

*Mesure qui tranche.* Top-1 11 classes int8 sur test alpes10 + matrice de confusion fond/espèces (PC) + rappel 24–48 px et FP affichés sur 150 images pièges photo (PC, int8 TOSA, seuil détecteur 0,15) + img/s bi-cœur carte.

*Verdict rejet par seuil (cycle 33, PC, `scripts/classifier/eval_rejet.py`, `artifacts/res/rejet-terrain03-512.json`).* Sur la chaîne TOSA 512 + terrain03 (banc 586 : 80,38 %, 528 animaux retrouvés ; sous-jeu 150 : 10 fausses détections sur 10 des 49 images vides), un seuil sur la confiance du classifieur (miroir inclus) **ne sépare pas le fond des animaux** : proba max ≥ 0,30 rejette 2/10 fausses détections pour 2,5 % d'animaux perdus (chaîne −0,51 pt, 8/49 images vides signalées) ; ≥ 0,36 : 4/10 pour −2,05 pts ; ≥ 0,5 : 5/10 pour −7,5 pts. La marge top-1/top-2 est pire (≥ 2 codes : 1/10, −1,19 pt ; ≥ 5 : 2/10, −1,88 pt). Seuil à au plus −1 pt : **proba max 0,30** (20 % du fond rejeté), insuffisant. Une vraie classe « fond » (réentraînement avec négatifs difficiles) semble nécessaire. Limites : 10 fausses détections seulement (intervalle très large), animal retrouvé identifié par espèce = `chaine`, détections en trop des images avec animal non comptées.

*État d'avancement, étape 2 (cycle 38, PC, flottant, `scripts/classifier/recolter_fond2.py`, `eval_fond11.py`, `artifacts/res/fond11-terrain03-flottant.json`).* Négatifs « détecteur » récoltés (`data/datasets/fond_negatifs_2026-12-16_v2/`, seuil 0,05, IoU < 0,1 et < 60 % dans une boîte annotée, dédoublonnage, exclusion des séquences de test) : seulement **79** (196 avant dédoublonnage ; 23 sur images vides, 56 sur images avec animal) contre 200 visés : les séquences hors test sont trop peu nombreuses (474 images). Avec les 300 fonds iNat : 379 négatifs (513 en entraînement, les négatifs du détecteur répétés ×4). Entraînement `alpes10_mobilenetv2_050_128_ema_mix_kd_terrain03_fond11_g0` (recette terrain03 à l'identique, 60 époques, 515 s ; poids de classe « fond » équilibré comme les espèces, formule du script, ≈ moyenne des espèces ; distillation sur les 10 logits d'espèces seulement, sans les échantillons fond). Résultats : top-1 des 10 espèces **84,8 %** contre 85,4 % pour terrain03 (ONNX flottant, −0,6 pt ; 85,8 % en torch) ; **1,1 %** des imagettes de vrais animaux classées fond ; rappel fond sur son test 77 % (35 imagettes). Fausses détections du sous-jeu 150 rejetées : **3/10** (avec ou sans miroir), loin du critère 6/10. **Critère de l'étape 3 non atteint** (top-1 tenu, rejet non) : pas d'export int8. Pistes : plus de négatifs de détecteur (relâcher l'exclusion par séquence = fuite, ou autre source de pièges photo vides), poids de fond plus fort, seuil de décision sur la proba fond ; l'échantillon de 10 fausses détections reste très petit (±15 pts).

*Étape 2 bis (cycle 39, PC, flottant, sans entraînement, `scripts/classifier/eval_fond11_seuil.py`, `artifacts/res/fond11-seuil-pfond.json`).* Rejet si P(fond) ≥ t, softmax de la moyenne des logits imagette + miroir, modèle `…terrain03_fond11_g0`. Test : 1 862 imagettes de vrais animaux ; 10 fausses détections du sous-jeu 150 ; top-1 = argmax sur les 10 espèces, parmi les non rejetés. Référence terrain03 (ONNX flottant) : 85,4 %, 0 rejet.

| t | fausses détections rejetées /10 | vrais animaux rejetés | top-1 10 espèces, non rejetés |
|---|---|---|---|
| 0,05 | 9 | 17,1 % (318) | 89,8 % |
| 0,10 | 8 | 3,8 % (70) | 87,2 % |
| 0,15 | 7 | 2,4 % (45) | 86,9 % |
| 0,20 | 5 | 1,6 % (29) | 86,5 % |
| 0,30 | 4 | 1,1 % (21) | 86,4 % |
| 0,40 | 3 | 0,75 % (14) | 86,2 % |
| 0,50 | 3 | 0,4 % (7) | 86,2 % |

Lecture : le seuil bas rejette bien plus que l'arg max (3/10). **t = 0,15 : 7/10 rejetées pour 2,4 % des animaux perdus** (critère de l'étape 3 : ≥ 6/10, tenu) ; t = 0,10 : 8/10 pour 3,8 %. Le top-1 des non rejetés monte parce que les imagettes rejetées sont les plus difficiles (ce n'est pas un gain du modèle) ; le coût réel est la part d'animaux perdus, à compter dans le rappel de la chaîne (non mesuré ici : il faut rejouer le banc 586 avec ce seuil). Mise en garde : seulement 10 fausses détections, et ces mêmes 10 ont servi à choisir le seuil (intervalle de ±15 points) ; un seuil de 0,15 en int8 demande de vérifier P(fond) sur la carte (softmax absent du firmware : seuil sur l'écart de logits, à calibrer). Les valeurs de P(fond) des 10 fausses détections sont dans le JSON.

*Inventaire des données pour plus de négatifs (cycle 39, rien téléchargé).*
- Déjà sur le poste, `data/datasets/camera_traps/missouri/` (461 Mo, CDLA-Permissive-1.0, 1 196 images dont **329 vides** de 69 séquences). Test réservé : sous-jeu 150 (49 vides) et ses 54 séquences ; hors de ces séquences il reste 474 images dont **100 vides** (42 séquences), déjà récoltées par `recolter_fond2.py` (23 négatifs vides après dédoublonnage). Il n'y a donc **aucune image vide inutilisée** à entraîner. Les 229 vides des séquences du test ne servent qu'à un futur jeu de test de fausses détections (à ne pas mélanger à l'entraînement). `alpes_nuit_jour/` et `inconnus/` ne contiennent que des images avec animaux (liste `sources.csv`, pas d'images vides) ; le second (630 imagettes d'espèces hors liste) peut servir de négatifs « inconnus » mais c'est un autre problème que le fond. `inat/faune/` (314 Mo) est déjà exploité (300 fonds aléatoires).
- À télécharger (tout [POSÉ], d'après mes connaissances de LILA BC, à vérifier sur lila.science avant de télécharger) : (1) **Idaho Camera Traps** (IDFG, Idaho, forêt tempérée de montagne) : licence CDLA-Permissive-1.0 [POSÉ] ; ~1,5 million d'images, une grande part vides (de l'ordre de 50–70 % [POSÉ]) ; chaque image a son URL dans le fichier de métadonnées (quelques dizaines de Mo), donc téléchargement par échantillon : 2 000 vides en réduit ≈ 1 à 3 Go [POSÉ]. (2) **Caltech Camera Traps** (sud-ouest des États-Unis, arbustes/forêt claire) : CDLA-Permissive-1.0 [POSÉ] ; 243 100 images dont environ 70 % vides [POSÉ], version réduite d'environ 6 Go en archive complète, ou échantillon par URL. Recommandation : Idaho, 1 500 à 2 000 images vides choisies sur ≥ 100 séquences/emplacements différents (le dédoublonnage par séquence est ce qui a manqué avec Missouri), ≈ 2 Go [POSÉ] ; garder 20 % des emplacements pour un jeu de test de fausses détections distinct, avec passage du détecteur 512 à 0,05 pour obtenir les faux positifs.

*Étape 3a (cycle 40, PC, int8 TOSA, `exports/npu/exp-rejet-inconnus-2026-12-16-fond11-he/`, `artifacts/res/fond11-int8-marge.json`, mesure `20261216-142044-rejet-fond.json`).* Export `fond11` pour le HE, recette terrain03 (`--clipping KL`, 40 images par espèce) : **MRAM 683,2 Kio** (terrain03 : 680,0), SRAM 258 Kio, **Vela HE 6,11 ms**, tout sur le NPU. Top-1 int8 sur les 1 862 imagettes de test (11 classes, une imagette prédite « fond » compte fausse, sans miroir) : **84,59 %**, exactement comme terrain03 int8 (84,59 %) ; flottant 84,8 % contre 85,4 %. **Piège** : avec 20 imagettes « fond » ajoutées à la calibration, KL rend une sortie saturée (échelle 0,010 contre 0,046 ; top-1 int8 **68,7 %**) : export gardé sous `…-klavecfond-sature`. Variantes : KL sans imagettes « fond » (400 images, échelle 0,0375) 84,59 % **= export retenu** ; MAX avec fond (420 images) 84,05 %. Critère à bord : `marge = code(fond) − max(codes des 10 espèces) ≥ m`, codes = demi-somme `(a+b)>>1` avec le miroir (aucun flottant). Résultats (10 fausses détections du sous-jeu 150 ; 1 862 vrais animaux) :

| m | fausses détections rejetées /10 | vrais animaux perdus |
|---|---|---|
| −24 | 9 | 3,1 % |
| −20 | 8 | 2,5 % |
| **−16** | **7** | **2,2 %** |
| −12 | 7 | 1,9 % |
| −8 | 7 | 1,8 % |
| −4 | 6 | 1,7 % |
| 0 | 5 | 1,5 % |

**m retenu = −16** (plus proche du point flottant t = 0,15 : 7/10 pour 2,4 %) ; le palier 7/10 va de −16 à −6, mais −20 passe à 8/10 : le bord de palier est fragile. Mêmes réserves : 10 fausses détections seules, utilisées aussi pour choisir ; rappel de la chaîne non rejoué (banc 586 avec ce critère) ; rien sur la carte (le firmware ne lit pas encore ce critère). Autre export testé sans imagettes fond : la calibration par KL est sensible à la présence du fond, à refaire si le jeu de négatifs change.

*Étape 3b (cycle 41, PC, TOSA int8, détecteur 512 + `fond11`, miroir, rejet si `code(fond) − max(codes espèces) ≥ m`, `scripts/classifier/eval_chaine_rejet.py` et `eval_vides_rejet.py`, `artifacts/res/chaine-fond11-rejet.json`, `artifacts/res/vides229-fond11-rejet.json`).*

Banc 586 (boîtes du banc `exp-512-terrain03-f2dcb8f1`, détecteur non relancé ; contrôle : en reclassant avec terrain03, les codes du banc s'écartent d'au plus 6 codes sur 30 images, effet de l'arrondi des boîtes stockées) :

| | chaîne | animal retrouvé | espèce juste si retrouvé | vrais animaux rejetés (images) | boîtes sans animal annoté (125) rejetées |
|---|---|---|---|---|---|
| terrain03 (banc) | 80,38 % | 90,1 % | 89,2 % | – | – |
| fond11, sans rejet | 80,72 % (+0,34) | 90,1 % | 89,6 % | – | – |
| **fond11, m = −16** | **80,38 %** (0,00 vs terrain03 ; −0,34 vs sans rejet) | 89,25 % | 90,1 % | 5 | 5 |
| m = −24 / −20 / −12 / −8 | 80,38 / 80,38 / 80,38 / 80,55 % | 88,9 / 89,1 / 89,4 / 89,9 % | – | 7 / 6 / 4 / 1 | 8 / 5 / 4 / 4 |

Sur le banc, seules 5 des 125 boîtes sans animal annoté sont rejetées : ce sont surtout des animaux non annotés ou des morceaux d'animal, pas du fond (jeu iNat sans scène vide) ; le banc ne mesure donc que le coût du rejet (−0,85 point d'animaux retrouvés, compensé par un meilleur nom).

229 images vides Missouri des séquences du sous-jeu 150 (détecteur TOSA 512 relancé sur ces images, seuil 0,25, `artifacts/res/vides229-fond11-brut.json`). Les 49 images du sous-jeu ont servi à choisir m : on donne donc aussi les 180 autres, indépendantes (ni récolte de négatifs, ni réglage) :

| | images signalées « animal », sans rejet | avec rejet m = −16 | boîtes rejetées | variation |
|---|---|---|---|---|
| 229 vides | 56 (24,5 %) | **11** (4,8 %) | 45 / 56 | **−80 %** |
| **180 indépendantes** | 46 (25,6 %) | **8** (4,4 %) | 38 / 46 | **−83 %** |

Autres m sur les 229 : −24 → 8 ; −20 → 10 ; −12 → 14 ; −8 → 15 images signalées.

**Verdict : ADOPTÉ sur PC** (critères : chaîne ≥ −0,5 point, tenu : 0,00 vs terrain03 ; images vides signalées ≤ −40 %, tenu largement : −80 % et −83 % sur le jeu indépendant). Réserves : la majorité des séquences vides vient de peu de scènes (Missouri, forêt tropicale ; le rejet apprend en partie ces scènes), donc le gain sur de vrais fonds alpins reste à mesurer ; ce sont des images vides *annotées*, les signalées sont des majorants ; le firmware doit encore lire le critère (marge en codes) et le classifieur 11 classes n'est pas sur la carte (étape 3c : image HE, mesure carte).

*Coût.* Moyen (réentraînement classifieur, agent 04, données FP à collecter). Pas de réentraînement détecteur.

*Valeur concours.* Haute : attaque FP visibles (vidéo) et rappel petits animaux, sans coût HP, cadence préservée par pipelining.

*Agent / branche.* 03 (seuil) / 04 (classe fond) / `exp/seuil-fond`.

### 30 bis. Sources publiques d'images vides en milieu montagnard / forestier tempéré (veille 2026-12-16)

Lu sur les pages lila.science le 2026-12-16 ; rien n'a été téléchargé, rien n'est mesuré.

| Source | Licence (page officielle) | « empty » | Sous-ensemble | Ressemblance Alpes |
|---|---|---|---|---|
| **WSU Lynx** (Washington nord, 637 sites, 1,2 M images) | CDLA-permissive 1.0 | 215 659 séquences sur 280 485 (étiquette par séquence) | oui : bucket public `gs://public-datasets-lila/wsu-lynx` (AWS, Azure aussi), fichiers individuels | **la meilleure** : forêt boréale/montagne, cerf mulet, wapiti, élan ; sentiers à 60 cm ; neige |
| NACTI (5 sites US, 3,7 M images) | CDLA-permissive 1.0 | ~12 % (page) | oui : `gs://public-datasets-lila/nacti-unzipped` | moyenne : cerfs, sangliers, bovins ; sites non nommés |
| Caltech Camera Traps (SO des États-Unis, 243 k) | CDLA-permissive 1.0 | ~70 % ; boîtes COCO | oui : `gs://public-datasets-lila/caltech-unzipped/cct_images` ; CCT20 = 6 Go à 1024 px | faible : désert, chaparral |
| Idaho Camera Traps (1,5 M, 70,5 % vides) | **pas de licence standard** : « may not be sold … may be used for scientific publications », citer l'IDFG | séquence | oui : `gs://public-datasets-lila/idaho-camera-traps/public` | très bonne (montagne) mais licence floue |
| BETA-FOR Bavière (Zenodo 14766426) | CC-BY-NC-SA 4.0, **sous embargo jusqu'au 2028-02-11** | non vérifiable | non | bonne, mais inutilisable |

Aucun jeu suisse, autrichien ni alpin avec « empty » et licence compatible n'est sur LILA (recherche du 2026-12-16 ; MammAlps est de la vidéo, non vérifié). Idaho : l'interdiction de vente et la citation obligatoire ne sont pas équivalentes à CC BY 4.0 ; à faire trancher par l'humain avant de s'en servir, ne serait-ce que pour un rapport qui cite des chiffres (aucune image n'y serait republiée).

*Recommandation chiffrée.* **WSU Lynx** : **600 séquences vides** (une image par séquence, pour ne pas compter 3 fois la même scène ; ~2× les 49 vides actuelles ×12) + **300 séquences avec animal** (cerf mulet, wapiti, élan en priorité), soit ~900 images, quelques centaines de Mo à quelques Go. Prendre les 600 vides sur **au moins 150 sites différents** (4 par site au plus) et les mêler jour/IR. Méthode : télécharger le JSON de métadonnées (lien de la page `https://lila.science/datasets/wsu-lynx/`), tirer la liste au hasard avec graine fixe, puis `gsutil -m cp -I gs://…` ou HTTP sur `https://storage.googleapis.com/public-datasets-lila/wsu-lynx/<chemin>` (chemins à lire dans le JSON ; non vérifiés ici). Limite : les étiquettes « empty » sont par séquence, donc un contrôle visuel de ~100 vides est à prévoir (fausses vides). Décision : FP affichés avant/après seuil 0,15 + classe « fond » sur ces 600 vides, avec intervalle de confiance (à n = 600, ±3 pts).

*Verdict WSU Lynx (cycle 48, PC : détecteur flottant 512 GPU, seuil 0,25, `fond11` int8 miroir ; 600 vides, 300 cerfs/élans ; `eval_wsu_rejet.py`).*
- Vides signalées « animal » : 67/600 (11,2 %) sans rejet → **41 (6,8 %) à m = −16** (−39 %, contre −80 % sur Missouri) ; m = −32 : 28 ; −24 : 35 ; −8 : 46 ; 0 : 50.
- **Coût : 41 des 215 images où un animal est détecté le perdent à m = −16 (19 %)**, contre 2,2 % sur le banc alpin ; m = 0 : 22 (10 %) ; m = −32 : 60 (28 %). Cerf mulet 25/148, élan 9/24 (espèce hors liste).
- **−16 ne tient pas sur ces fonds** : gain moitié moindre, perte ×9. Pas d'adoption au firmware sans réentraînement avec des fonds forestiers (WSU vides, hors mesure) ; si un seuil, m ≈ 0 (−25 % de FP, −10 % d'animaux).
- Réserves : étiquettes par séquence sans boîtes (« perdu » = image où toutes les boîtes animal sont rejetées, FP inclus) ; ~2–3 % de vides résiduels (planche `_captures/wsu-vides.png`) ; espèces américaines, pas alpines.


*Verdict fond12 (cycle 50, PC ; négatifs WSU des sites d'entraînement, partage par site 60/40, évaluation sur 250 vides + 132 cervidés de sites tenus à l'écart, détecteur flottant 512).*
- Export MAX `exports/npu/fond12-2026-12-16-he/` (MRAM 683,3 Kio, Vela HE 6,11 ms) : top-1 int8 83,7 % (85,0 % avec miroir, celui du firmware) ; KL : 84,1 % / 85,3 %.
- **m = −8 retenu** (MAX, miroir) : vides WSU 29 → 6 (−79 %), Missouri 229 : 52 → 17 (−67 %), cervidés perdus 6/94 (6 %), banc 7/528 (1,3 %). `fond11` au même m : WSU 29 → 23 (−21 %). m = −16 échoue de peu (cervidés 10/94 = 10,6 %) ; KL passe à m = 0 (6, 19, 6/94, 6/528).
- Réserves : n petit (94 cervidés, 29 vides signalés), « perdu » = toutes boîtes rejetées (FP inclus), cervidés américains ; `fond11` ne perd que 9/94 à −16 sur ces sites (19 % sur les 900 : forte variance entre sites). Non mesuré sur carte ; le firmware ne lit pas encore la marge.
- *Cycle 53 (PC, banc 586, détecteur 512 TOSA + `fond12` MAX, miroir, m = −8)* : chaîne **80,72 %** (terrain03 80,38 % ; `fond11` m = −16 80,38 %), animal retrouvé 88,91 % (90,1 %), espèce juste 90,79 % (89,2 %), 7 images de vrai animal rejetées, 2 boîtes sans animal rejetées sur 125. Critère ≥ 79,9 % **tenu** (+0,34 point). `artifacts/res/banc-rejet-fond12-2026-12-16-he.json`.

---

*Verdict (cycle 47, carte) : **adoptée, carte**.* `fond11` sur le HE, règle `c = (a+b)>>1`, rejet si `c[fond] − max(c[espèces]) ≥ −16`, est le classifieur par défaut du bi-cœur 512 (HP `eaddcff7…`, HE `52c0d8e1…`). Rejeu 48 images : décisions de rejet et espèces identiques à la référence TOSA sur 58/58 boîtes (1 rejetée). Surcoût nul à la précision de la mesure : scène vide 182,7 ms contre 183 ms (5,4 img/s) ; 5 animaux : tour 216,3 ms, `e2e_us` 325 / 333 ms, classification HE 88,1 ms ; `hp_stalls` et `hp_dropped` à 0 (MESURÉ). MRAM : HP 2 028 800 o, HE 837 632 o. Réserves : seuil réglé sur 10 fausses détections ; fonds alpins réels non mesurés ; masquage LCD non vu à l'écran.

## 31. Nuit/IR : combien la chaîne y perd (J3, mesuré sur PC le 2026-12-16)

*Méthode.* `scripts/bench/ventiler_nuit.py` : image « nuit/IR » si ≥ 97 % des pixels (1 sur 4) ont R, G, B à ±3 près
(niveaux de gris) ; sinon « jour ». Chiffres **PC** (int8 TOSA 512 + `terrain03`, seuil 0,25), pas de carte.
Contrôle visuel (`_captures/nuit-ir.png`, `_captures/banc-nuit.png`) : l'heuristique repère bien les images IR, mais
elle classe aussi des images **de jour prises en noir et blanc** par les pièges Missouri (horodatage 6 h, 11 h) :
« nuit/IR » veut dire « niveaux de gris », pas « de nuit ».

| Jeu | Classe | Images | Animal retrouvé | Chaîne complète | Rappel 24–48 px | Vides signalées |
|---|---|---|---|---|---|---|
| Banc 586 (iNaturalist) | jour | 546 | 89,6 % (489) | 80,0 % (437) | – | – |
| Banc 586 | nuit/IR | 40 | 97,5 % (39) | 85,0 % (34) | – | – |
| ct150 (Missouri) | jour | 29 (9 avec animal, 20 vides) | 88,9 % (8/9 boîtes) | – | 66,7 % (2/3) | 25,0 % (5/20) |
| ct150 | nuit/IR | 121 (92 avec animal, 29 vides) | 60,0 % (57/95 boîtes) | – | 52,2 % (24/46) | 17,2 % (5/29) |

*Lecture.*
- **Banc : aucune perte visible, et c'est trompeur.** Les 40 images IR sont presque toutes des blaireaux (26),
  proches (côté médian 255 px contre 242 de jour) et bien éclairés par le flash IR : le banc ne dit rien des petits
  animaux de nuit. 40 images : intervalle de confiance de ±10 points environ.
- **ct150 : l'écart est dans les petits animaux et la distance** : 60 % de boîtes retrouvées de nuit (toutes tailles)
  contre 89 % de jour, mais le jour ne compte que 9 images avec animal (8/9, 2/3 sur 24–48 px) : écart non
  significatif. Les 24–48 px de nuit (24/46 = 52 %) sont à peine sous le global du jeu (53,1 %, 26/49) : **la chute
  vient de la taille, pas de l'IR en soi** (les 24–48 px de jour sont 3 boîtes).
- Images vides signalées : 17 % de nuit, 25 % de jour (5/29 et 5/20) : pas de dégradation de nuit.
- Fragilité : ct150 est surtout nocturne (81 %) ; la comparaison jour/nuit n'y est pas équilibrée.

*Leviers (gain POSÉ, rien de mesuré).*
1. **Niveaux de gris à l'entraînement du classifieur** (agent 04) : `RandomGrayscale(p≈0,3)` plus bruit/contraste
   faibles. Coût : un entraînement (~1 h GPU), aucun coût carte. Gain [POSÉ] : +3 à +6 points d'espèce juste sur images
   IR. Mesure : top-1 int8 sur `alpes_nuit_jour` (jeu nuit 201 animaux, mais 6 espèces dont 4 absentes de jour) et sur
   le test jour, sans perte jour > 1 point. Piste 16 a déjà donné 54,2 → 64,2 % de nuit avec `terrain03` ; ce levier
   vise l'écart restant.
2. **Calibration int8 avec images IR** (agents 03/04) : ajouter ~20 % d'IR aux 10 images de calibration du détecteur
   et à celles du classifieur (`data/calibration/`). Coût : un export (minutes), aucun coût carte. Gain [POSÉ] :
   quelques points de rappel 24–48 px de nuit, la quantification du détecteur étant déjà sensible (cf. AGENTS.md :
   corrélation 0,56–0,86 sur les classes). Mesure : rappel ct150 nuit, avant/après, même seuil.
3. **Jeu de mesure nuit équilibré** (agent 01) : au moins 100 images IR avec animal 24–48 px, jour et nuit appariés,
   pour que le prochain verdict ait un intervalle de confiance exploitable. Sans coût de calcul ; condition des deux
   autres leviers.

*Jeux IR libres déjà présents.* `data/datasets/camera_traps/alpes_nuit_jour/` (sous-jeux jour/nuit alpes10 tirés de
Missouri Camera Traps, CDLA-Permissive-1.0 : 201 animaux de nuit, 45 de jour, espèces nuit : cerf 68, sanglier 43,
écureuil 38, renard 25, lièvre 14, chevreuil 13) ; `data/datasets/camera_traps/missouri/` (pièges, 32,7 % de vides) ;
`data/datasets/fond_negatifs_2026-12-16/missouri_vide` (fonds Missouri, part d’IR non comptée). Absents : chamois, bouquetin, marmotte de nuit.

*Suite (2026-12-19).* Le filtre d'images sombres est en piste 32 (détecteur écarté ; imagette +7,0 points de nuit, PC, à confirmer).

*Clôture (2026-12-31).* Mesure faite ; les trois leviers n'ont pas été essayés avant le gel. À dire comme une limite : la nuit est le
point faible du classifieur.

*Valeur concours.* Moyenne à haute : démonstration de robustesse (REQ-031 est côté lumière) sans coût de cadence.

*Agent / branche.* 04 (classifieur) / 03 (calibration) / 01 (jeu de mesure) ; `exp/nuit-ir`.

---

## 32. Filtre / égalisation des images sombres (veille 2026-12-19, lié aux pistes 16, 25, 31)

*Question.* Un filtre (gamma, égalisation d'histogramme, CLAHE) avant la chaîne ou sur l'imagette redresse-t-il les
images de nuit, sans coût sensible sur la carte ?
*Référence à battre.* Chaîne 512 + `terrain03` : rappel de nuit 64,2 % sans filtre (PC, 201 images, piste 16).
*Essai.* Branche `exp/filtre-sombre` (fusionnée ; `notes/2026-12-19-filtre-images-sombres.md`, `src/mountain/filtre_sombre.py`,
options `--filtre`/`--declencheur` de `scripts/detector/eval_camera_traps.py`).
*Résultat (PC, int8 TOSA, `fond12` MAX, miroir, m = −8, 201 imagettes nuit + 45 jour, 24 séquences nuit).*

**Détecteur (512², déclencheur « gris » = 121 images nuit, 0 jour) : écarté.**
Aucun filtre ne dépasse la référence sans filtre (flottant : 64,2 % rappel nuit) ; int8 : étirement +2 boîtes 24–48 px
et −2 vides signalées, dans le bruit (±14 pts sur 46 boîtes). Coût ~7 ms/image (POSÉ) non justifié.

**Imagette du classifieur `fond12` (si image grise) : écartée.**

| Nuit / IR | aucun | égalisation | étirement |
|---|---|---|---|
| top-1, 201 imagettes, 24 séquences (IC95 bootstrap par séquence) | 59,2 % [44,3 ; 75,0] | 66,2 % [53,1 ; 79,6] | 64,7 % [50,4 ; 79,8] |
| vrais animaux rejetés à tort, m = −8 | 22,9 % | 10,4 % | 13,4 % |
| fausses détections rejetées, m = −8 (18 boîtes) | 16/18 | 12/18 | 14/18 |

Par espèce (nuit, aucun → égalisation) : cerf 39,7 → 47,1 (68) ; chevreuil 92,3 → 92,3 (13) ; écureuil 55,3 → 68,4 (38) ;
lièvre 21,4 → 50,0 (14) ; renard 68,0 → 80,0 (25) ; sanglier 90,7 → 83,7 (43). Jour (45 imagettes) : inchangé (71,1 %).

*Réserves :* 18 boîtes de fond seulement (intervalle très large) ; banc Missouri non élargissable (ces 201 imagettes de nuit
sont la totalité pour les 6 espèces communes) ; le gain +7,0 pts d'égalisation est dans l'IC95 du « sans filtre »
(séquences corrélées) ; il vient surtout du lièvre (14) et de l'écureuil. L'égalisation fait passer 4 fonds pour
animaux de plus (rejet 16→12/18) et l'étirement 2/18, bien au-delà du −1 pt toléré. L'augmentation d'entraînement
(piste 31) est préférée.

*Mesure de décision.* Espèce juste de nuit avant/après sur un banc IR élargi, rejet du fond inclus, sans perte de jour
> 1 point ; puis coût HE/HP de l'égalisation (ms, carte) : à mesurer.
*Lien.* Complète la piste 31 (leviers : augmentation niveaux de gris et calibration IR).
*Verdict.* Détecteur 🔴 ; imagette 🔴 (rejet fond dégradé, banc non élargissable, gain dans l'IC95).
*Agent / branche.* 04 ; `exp/filtre-sombre` (fusionnée). Suite prévue : augmentation à l'entraînement (piste 31, `exp/augment-nuit`), sans résultat dans le dépôt au 2026-12-31.

## 33. Prétraitement Helium + image RGB 512 en DTCM (audit 2026-12-19, points 1 et 2)

*Question.* Le prétraitement (LUT scalaire, 9 ms) et les accès à `rgb_image` (SRAM0 *write-through*) peuvent-ils
passer en Helium et en DTCM ?
*Référence à battre.* v3 : tour 169,6 ms, `preprocess_ms` 9 ms avant correction (MESURÉ, v2).
*Gain visé [POSÉ].* Point 1 : −7 ms (9 → ~2) ; point 2 : −3 à −6 ms seul ; 786 Ko de SRAM0 libérés (DTCM : ~896 Ko
libres, marge restante 110 Ko).
*Essai.* Fonction Helium dans `cpp/` appelée à la place de celle du SDK ; fragment de lien plaçant le tampon en DTCM.
*Mesure de décision.* Test hôte exhaustif sur les 256 valeurs ; rejeu 48 identique à l'octet (58/58) ; `preprocess_ms`
et `loop_ms` par `lire_dual.py`.
*État.* Adoptée en v4 (MESURÉ, cycle 80) : prétraitement 9 → 3 ms, tour 169,6 → 164,1 ms, identique à l'octet. Image RGB en DTCM : aucun
gain, `DUAL_RGB_DTCM` OFF. *Agent / branche.* 02 ; `exp/helium-pretraitement`. Source : `notes/2026-12-19-audit-chemin-hp.md`.

## 34. Affichage LCD en Helium (audit, point 3)

*Question.* Le blit scalaire (26 cycles/pixel, 17 ms mesurés) tient-il en ~3-4 ms en Helium ?
*Référence à battre.* `draw_ms` 17 ms (MESURÉ, v2).
*Gain visé [POSÉ].* −13 à −14 ms par tour. *Coût.* F à M ; garder `LCD_MIRROR` et `LCD_ROTATE_180`.
> **Déclassée (cycle 137)** : la note du cycle 134 (« ≤ ~12 ms récupérables au selftest ») était fausse. Le diagnostic `notes/2026-12-20-contention-npu-v66.md` montre que le ralentissement du NPU au selftest venait de l'arène du HE (même SRAM1 que celle du détecteur, piste 52), pas du travail du M55-HP sous le NPU. En 512, ce travail (69 ms) ne déborde pas du NPU : gain 0 en tour. Ne servirait qu'en « Rapide 416 » (NPU ~70 ms contre 68,7 ms de travail), gain au plus de l'ordre de la ms [POSÉ].

*Mesure de décision.* `draw_ms` sur 40 lectures ; contrôle visuel (aucune incidence sur détections et espèces).
*Agent / branche.* 02 ; `exp/affichage-helium`.

## 35. Recadrage des imagettes précalculé + Helium (audit, point 4)

> **Verdict (cycle 130) : adoptée en v6.5** (`exp/recadrage-helium` ce4b96f9) : recadrage scalaire à tables `crop_fast.cpp`, sans Helium. `hp_crop_us` 23,8 → 14,4 ms, tour selftest 150,6 → 141,7 ms ; gain réel −9,4 ms contre −17 [POSÉ]. 0 octet d'écart (5 805 recadrages hôte, 10 imagettes carte), rejeu 48 identique.

*Question.* Une table des positions x par imagette, puis Helium, réduit-il le recadrage (division par pixel,
117 cycles/pixel, 4,8 ms par imagette) ?
*Référence à battre.* Recadrage HP 23,9 ms pour 5 animaux (MESURÉ, v1 terrain03) ; tour 216 ms, `e2e` 320 ms.
*Gain visé [POSÉ].* −3,5 ms par animal, ~−17 ms avec 5 animaux (tour → ~199 ms, `e2e` → ~303 ms).
*Mesure de décision.* Parité C++ ↔ Python (`make check-crop`, `verifier.py`) ; rejeu 48 : `patch_hash` identiques ;
`hp_crop_us`.
*Agent / branche.* 02 ; `exp/recadrage-helium`.

## 36. Capture en mode continu (prospection A1, 2026-12-19)

*Question.* Sortir le redémarrage mono-image de la capture fait-il gagner ?
*Correction de la consigne.* Le gain annoncé (~−40 ms) est périmé : depuis le redimensionnement Helium la capture
(34 ms) ≈ redimensionnement (32,85 ms), l'attente de trame est déjà cachée derrière le détecteur. Analyse du HAL
(`notes/2026-12-19-prospection-chaine.md`, Q2) : `hal_camera_configure()` refuse `HAL_CAMERA_MODE_CONTINUOUS` ; la
vidéo multi-tampons n'est pas établie sur l'E7. Gain [POSÉ] ≈ **1 ms** → rétrogradée. Le levier restant est de lire
moins (sortie 512×288 du capteur, S1, ≈ −28 ms [POSÉ], et audit point 8 : −45 ms seul).
*Mesure de décision.* Aucune avant S1. *Agent / branche.* 02 / 05 ; `exp/capture-continue`.

*Clôture (2026-12-31).* Close : refusée par le HAL, environ 1 ms à gagner, et la capture est cachée sous le NPU depuis la v6.

## 37. Vela : poids en SRAM (A3) et Concat des C2f (A6)

*Question.* A3 : copier les poids du détecteur en SRAM supprime-t-il des lectures MRAM de l'U55 ? A6 : peut-on
éviter les MemoryCopy des Concat (≈ 25 % du temps NPU sur YOLOv10n sans SiLU) ?
*Référence à battre.* Détecteur 512 : 104 ms (MESURÉ) pour 101,2 ms estimés par Vela 5.1.0 (poids en MRAM).
*Essai.* Vela 5.1.0 sur `exports/npu/exp-resolution-2026-12-16-sq512/model.tosa` (commit `69320cf`, note
`notes/2026-12-19-vela-placement.md`). Pas de branche `exp/vela-a3-a6` : travail fusionné directement.

| | temps estimé | pic SRAM | poids |
|---|---|---|---|
| A3 : poids en MRAM (défaut) | 101,24 ms | 1 796,95 Kio | 1 644,84 Kio (MRAM) |
| A3 : poids en SRAM (`RTSS_HP_SRAM_Only`) | 101,13 ms | 1 792,00 Kio | 1 644,80 Kio |
| A6 : Concat / MemoryCopy | 0,16 ms (0,2 %) | – | – |

*Résultat.* **A3 abandonnée** : gain 0,11 ms (< 5 ms, seuil d'adoption) ; le détecteur est limité par le calcul NPU
(28,5 M cycles NPU sur 40,5 M), pas par la lecture des poids (954 k cycles MRAM, recouverts).
**A6 abandonnée** : Concat n'apparaît pas comme opérateur NPU ; le seul MemoryCopy (Slice) coûte 0,16 ms (0,2 %),
loin des 10 % du seuil.

*Constat qui en découle.* Les **60 Rescale** coûtent **22,8 ms (22,5 %)** et les **2 MatMul du PSA** coûtent
**35,5 ms (35,1 %)** des 101,24 ms estimés par Vela 5.1.0. Le diagnostic des Rescale (alignement des échelles
autour des Concat/Add) est en cours chez l'agent 03.

*Verdict.* A3 🔴 ; A6 🔴. Suite : la passe `Rescale` n'a rien donné sur la carte (piste 44), et alléger le PSA demanderait de réentraîner
le détecteur, ce que CLAUDE.md §10 exclut.
*Agent / branche.* 03 ; fusionné dans `orch/03` (commit `69320cf`), note `notes/2026-12-19-vela-placement.md`.

## 38. Robustesse : reprise après erreur (REQ-035)

*Question.* Le HP se relève-t-il d'une erreur caméra ou d'inférence, comme CLAUDE.md §5 (Défaut → Démarrage après
2 s) ?
*Constat (lu dans le code, audit 2026-12-19).* Après une erreur du CPI, `hal_camera_get_captured_frame` laisse
`HAL_CAMERA_STATUS_ERROR`, `hal_camera_start` refuse de repartir (`HAL/hal_camera_alif.c:180`), `main.cpp:230` fait
`return 1` : **le HP s'arrête définitivement sur une seule erreur de trame** ; une inférence en échec
(`main.cpp:256`) l'arrête aussi. REQ-035 reste « non mesurée ».
*Essai.* Réinitialiser la caméra ou faire un reset logiciel après N échecs ; provoquer l'erreur (débordement FIFO).
*Mesure de décision.* Reprise < 2 s, `hp_stalls`/`hp_dropped` et HE resynchronisé (`boot_id`).
*Valeur concours.* Haute pour la robustesse terrain, aucun coût de cadence. *Agent / branche.* 02 ; `exp/reprise-defaut`.

*Verdicts (MESURÉ, 2026-12-19).*
- **v6.1 (cycles 93–102)** : R6 ✅ (10/10 resets du HP seul sans faute). R2 ❌ : reprise du HE en 1,23 à 4,31 s (cycle 102 : 3,14 s au 1er reset, aucune au 2e en 15 s), REQ-035 non tenue. Le HE `a30ece31…` de la v6.1 est **fautif (build non reproductible : 7 espèces sur 58 différentes), à ne plus utiliser** ; référence juste **v6.1b** = HP v6.1 `8b5d0e8e…` + HE v6 `fd378a57…`.
- **v6.3 (cycle 111, `exp/reprise-he`)** : correctif R2 côté HE (`he_resume.hpp`, `npu_calm.hpp`, `DUAL_HE_NPU_CALM=ON`, repères `he_boot`, `he_boot_ms`, `he_stale`). **10/10 resets du HE seul repris en 0,43 / 0,485 / 0,64 s (min / moy / max)** (`artifacts/res/r2_reset_he_c108.json`) ; rejeu 48 identique ; tour 109,65 ms. **REQ-035 tenue.** HP `0183bb0d…`, HE `4c812b8d…`.
- **v6.4 (cycle 125, MESURÉ)** : sur erreur, le HP attend 2 s puis se réinitialise (SYSRESETREQ). 5/5 fautes d'inférence injectées : HP repris en 2,24 à 2,28 s, première classification HE 5,35 à 5,42 s après l'injection ; tour 109,65 ms inchangé, rejeu 48 identique. Images `artifacts/firmware/bicoeur-512-fond12-v6.4-defaut-hp-2026-12-20/` (HP `44321f62…` + HE `4c812b8d…`), nouvelle référence de la carte.
- *État.* ✅ Adoptée (v6.4). Réserve : seule la faute d'inférence a été injectée ; l'erreur caméra n'a pas été provoquée.
- **Suite (2026-12-31, SIMULÉ, `scripts/dev/simuler_bicoeur.py`)** :
  - **Caméra muette** : la v6.7 attend sans limite (0 tour, 0 faute), REQ-035 non tenue dans ce cas. `-DDUAL_CAMERA_DELAI_MS=500`
    donne l'état Défaut (code 8), le reset après 2 s, puis le retour des espèces.
  - **R1 de l'audit** : reproduit 10 fois sur 10 quand le HP redémarre pendant que le HE classe, 0 sur 10 avec `-DDUAL_HE_RESYNC=ON`.
    N'arrive pas par l'état Défaut, qui attend 2 s.
  - Les deux options sont OFF : image v6.7 inchangée à l'octet. À valider sur la carte (protocole :
    `notes/2026-12-31-cloture-pistes.md` §5).

---

## 39. Affichage sous le NPU (audit boucle HP, piste 1)

*Question.* Le M55 peut-il exécuter l'affichage (conversion RGB888→RGB565, dessin boîtes/espèces, statistiques, console) pendant que le NPU calcule, au lieu de dormir 104 ms dans `ethosu_semaphore_take()` ?

*Référence à battre.* v4 : tour 163,4 ms (prétraitement 3 ms, NPU 104 ms, affichage 17 ms, reste ~4 ms) ; le M55 dort pendant tout le NPU (MESURÉ, audit `notes/2026-12-19-audit-boucle-hp.md`, point 1).

*Gain visé [POSÉ].* **−17 à −19 ms** sur le tour (→ ~145 ms, ~6,9 img/s), sans changer un pixel. `npu_ms` doit rester à 104 ms inchangé (sinon contention bus CPU/NPU).

*Coût.* F (≤ 1 jour, ~40 lignes), aucune mémoire supplémentaire.

*Risque.* Contention bus : NPU accède à SRAM1 et MRAM, blit écrit en SRAM0. Espèces affichées avec un tour de retard de plus quand le HE n'a pas répondu au début du tour.

*Mesure qui valide (carte).* `lire_dual.py` : `loop_ms` ≤ 147, **`npu_ms` = 104 inchangé**, `hp_stalls`/`hp_dropped` = 0 ; rejeu 48 images : 58/58 décisions et espèces identiques à la référence TOSA.

*Mécanisme.* `ethosu_semaphore_take()` est `weak` dans le pilote (`DRV/ethosu_driver.c:234-250`). Une définition forte dans `cpp/pipeline_dual/` la remplace à l'édition de liens. Elle est appelée **après** le lancement du NPU (`ethosu_wait`, `:560`). Drapeau armé juste avant `invoke()`, puis dans le crochet : `draw_frame()`, `draw_stats()`, console, puis boucle `__WFE()` d'origine. Un seul tampon RGB suffit car `rgb_image` n'est pas modifié pendant le NPU.

*Verdict (2026-12-19, MESURÉ — adoptée comme référence v5).* Tour 164,1 → **145,5 ms (6,78 img/s)**, détecteur 104 ms inchangé, `hp_stalls`/`hp_dropped` = 0 (`artifacts/mesures/20261219-075632-bi-coeur.json`) ; rejeu 48 images : 58/58 décisions et espèces identiques à la référence TOSA, codes 54/58 (inchangé). Image HP `1bf2f0af9493a16f…` 2 028 928 o, HE v2 inchangé ; archive `artifacts/firmware/bicoeur-512-fond12-v5-affichage-npu-2026-12-19/`, commit `8d0119e` (carte laissée dessus ; `-DDUAL_DRAW_UNDER_NPU=OFF` redonne la v4).

*État.* Adoptée. *Agent / branche.* 01 ; `exp/affichage-sous-npu` (fusionnée).

---

## 40. Double tampon RGB + redimensionnement N+1 sous le NPU N (audit, piste 2)

*Question.* Peut-on faire le redimensionnement de l'image N+1 (32,85 ms Helium) pendant que le NPU traite l'image N, avec un double tampon RGB (un en DTCM, un en SRAM0) ?

*Référence à battre.* v4 : tour 163,4 ms ; redimensionnement 32,85 ms fait avant le NPU, dans le chemin nominal.

*Gain visé [POSÉ].* **−33 ms** de plus (→ ~112 ms, ~8,9 img/s). Base : v4 à 163,4 ms, scène vide.

*Coût.* M (2-3 jours). Travail CPU sous le NPU : 50 ms sur 104 ms, marge large.

*Risque.* Tampons de vitesses différentes (DTCM vs SRAM0 *write-through*, quelques ms d'écart [POSÉ]) ; `verif_redim.py` et le point d'arrêt du rejeu (R0 = tampon courant, `main.cpp:248`) à adapter ; contention bus.

*Mesure qui valide (carte).* `loop_ms` ≤ 115, `npu_ms` = 104 inchangé ; `verif_redim.py` : 0 octet d'écart ; rejeu 48 : 58/58 décisions, codes 54/58 ; 0 stall sur 5 animaux (selftest).

*Mécanisme.* Dans le crochet (après l'affichage de la piste 1) : `camera_wait()` vers le tampon de l'image suivante (`hal_camera_set_buffer()` alterne DTCM / SRAM0), puis `camera_start()`. Le tampon courant reste intact pour le recadrage après le NPU. Fragment de liens comme `cpp/pipeline_dual/dual_shared.ld`.

*Verdict (2026-12-19, MESURÉ — adoptée comme référence v6).* Tour 145,5 → **109,9 ms (9,1 img/s)**, `npu_ms` 105 inchangé, `hp_stalls`/`hp_dropped` = 0 (`artifacts/mesures/20261219-100855-bi-coeur.json`, `…-105911-bi-coeur.json`) ; rejeu 48 : 58/58 décisions et espèces, codes 54/58. Image HP `b5795aae368d8274…` 2 029 632 o, HE v2 inchangé ; archive `artifacts/firmware/bicoeur-512-fond12-v6-double-tampon-2026-12-19/`. Gain mesuré : **−35,6 ms** sur le tour.

*État.* Adoptée. *Agent / branche.* 02 ; `exp/double-tampon` (fusionnée).

---

## 40. Double tampon RGB + redimensionnement N+1 sous le NPU N (audit, piste 2) — **v6.1 robustesse**

*Verdict (2026-12-19, MESURÉ).* v6 plus correctifs R6 et R2 (`dual_hp_boot.cpp`, `he_watch.hpp`, `dual_hp_publish.cpp`). Tour 109,6 ms ; R6 : 10/10 resets du HP seul sans faute ; R2 : première classification 1,23 à 4,31 s après reset du HE (5 cas sur 6 > 2 s) → **REQ-035 non tenue** ; rejeu 48 : 58/58 décisions et espèces, codes 54/58. Archive `artifacts/firmware/bicoeur-512-fond12-v6.1-robustesse-2026-12-19/`, branche `exp/robustesse-he` c8748904 (fusionnée au cycle 95).

---

## 41. Recadrage des imagettes N sous le NPU N+1 (audit, piste 3)

> **Verdict (cycle 133) : adoptée en v6.6** (`exp/recadrage-sous-npu`, `-DDUAL_CROP_SOUS_NPU=ON` par défaut) : recadrage et `box.publish` de l'image N-1 faits dans le crochet NPU de l'image N. MESURÉ, selftest 5 animaux v6.5 → v6.6 : tour 142,5 → 131,8 ms, `e2e_us` 264,5 → 258,1 ms, HE 84,8 → 84,2 ms, stalls et drops 0 ; scène vide 109,97 → 109,65 ms ; rejeu 48 identique, 0 octet d'écart sur 10 imagettes. Gain réel −10,7 ms pour ≤ 14 ms espérés (le HE démarre plus tard). Réserve : repli non testé par injection. **Levée le 2026-12-31 (SIMULÉ)** : 19 inférences sans crochet sur 59 tours, 77 espèces justes, aucune fausse ni absente.

*Question.* Le recadrage des imagettes (23,9 ms pour 5 animaux, MESURÉ v2) peut-il passer sous le NPU de l'image suivante ?

*Référence à battre.* 5 animaux (v2) : recadrage HP 23,9 ms, HE 88 ms, tour 216 ms, `e2e` 320 ms.

*Gain visé [POSÉ].* **−24 ms avec 5 animaux** (tour ~134 → ~112 ms) ; 0 sur scène vide.

*Coût.* M, après la piste 2 (double tampon requis).

*Risque.* `e2e_us` +3 ms (le recadrage part après le prétraitement suivant) ; ordre des tampons à ne pas inverser.

*Mesure qui valide (carte).* selftest 5 animaux : `loop_ms`, `e2e_us` ≤ 335, `hp_crop_us`, espèces identiques à la référence TOSA.

*Mécanisme.* Scinder `dual_publish` : file et décision après le décodage ; recadrage + `box.publish` en tête du crochet suivant, avant que le redimensionnement ne réécrive ce tampon (ordre : recadrage, affichage, redimensionnement = 74 ms sur 104).

*État.* Adoptée (v6.6). *Agent.* 02.

---

## 42. Hachage des imagettes hors du chemin nominal (audit, piste 4)

> **Verdict (cycle 130) : adoptée en v6.5** : FNV-1a désactivé par défaut (`-DDUAL_PATCH_HASH=ON` pour le remettre). Côté HE, aucun gain (82,8 → 84,8 ms) ; `e2e_us` 272,9 → 264,3 ms sur l'ensemble de la v6.5.

*Question.* Le FNV-1a octet par octet sur chaque imagette (côté HP puis côté HE, 5 imagettes de 49 152 o, ~2,5 ms HP + ~6-8 ms HE avec 5 animaux) est-il nécessaire en nominal ?

*Référence à battre.* v4 : `dual_hp_publish.cpp:34-38`, `:139-140` ; `main_he.cpp:106`.

*Gain visé [POSÉ].* **−2,5 ms HP et −6 à −8 ms HE avec 5 animaux** (`e2e_us` −9 ms) ; 0 sur scène vide.

*Coût.* F.

*Risque.* Perte du contrôle d'intégrité HP → HE en nominal (aucune erreur relevée à ce jour).

*Mesure qui valide (carte).* selftest 5 animaux : `hp_crop_us` 23,9 → ~21 ms, HE 88 → ~81 ms.

*Mécanisme.* FNV-1a gardé pour le rejeu et les essais (`g_dual_drain`, option), ou remplacé par une somme Helium.

*État.* Adoptée (v6.5). *Agent.* 02.

---

## 43. Trame fraîche (latence, pas tour) (audit, piste 5)

*Question.* Peut-on réduire l'âge de la trame traitée (100-133 ms [POSÉ] au démarrage du NPU) en lançant la capture juste avant `invoke()` et en redimensionnant dans le même crochet ?

*Référence à battre.* v4 : trame lancée ~130 ms avant le NPU, finie depuis longtemps (33-66 ms à 30 img/s [POSÉ]).

*Gain visé [POSÉ].* Tour 0 ; **âge de la trame 100-133 → 41-74 ms**.

*Coût.* F après la piste 2.

*Risque.* Marge de 5 ms : un dépassement allonge le tour d'autant ; durée réelle d'une capture instantanée non mesurée.

*Mesure qui valide (carte).* Mesurer d'abord `camera_start` → `image_received` (compteur lu par J-Link) ; puis `loop_ms` inchangé.

*Mécanisme.* Dans le crochet de la piste 2 : lancer la capture juste avant `invoke()` et redimensionner cette trame dans le même crochet (fin au pire à 66 + 33 = 99 ms sur 104).

*Verdict (2026-12-31, SIMULÉ, `scripts/bench/simuler_tour_hp.py`).* **Non adoptée.** Le modèle, calé sur cinq mesures de la carte à 0,2 ms près,
donne une trame de caméra toutes les 39,8 ms, et non 33,3.
- L'ordre décrit ici (recadrer, lancer, attendre, redimensionner, afficher) déborde du NPU à chaque tour : 109,7 → 119,4 ms.
- Lancer la caméra d'abord, puis recadrer et afficher pendant qu'elle travaille, garde 109,7 ms et rajeunit l'image de 136 à 59 ms. Il ne
  reste que 2 ms de marge au pire cas en scène vide : la période de la caméra est à mesurer avant d'écrire du code.
- Le gain (77 ms) est petit devant REQ-003 : 230,7 ms MESURÉS pour 1 000 permis.

*État.* Simulée ; à reprendre avec la carte. *Agent.* 02.

---

## 37 bis. Vela 5.2 (PC, lecture code agent 03)

*Question.* Vela 5.2 change-t-il l'estimation du détecteur 512 (101,24 ms avec Vela 5.1.0) et le format du flux est-il compatible avec notre pilote ?

*Référence à battre.* Vela 5.1.0 : 101,24 ms (NPU 100 %, 60 Rescale 22,8 ms / 22,5 %, 2 MatMul PSA 35,5 ms / 35,1 %). Poids MRAM par défaut.

*Gain visé [POSÉ].* **Estimation PC 71,42 ms** contre 101,24 ms (−29,8 ms, −29 %).

*Constat agent 03 (lecture code).* Le format du flux Vela 5.2 est compatible avec le pilote Ethos-U existant (même interface `ethosu_invoke`).

*Mesure qui valide (carte).* Export détecteur 512 avec Vela 5.2, flash sur HP, mesure `npu_ms` par `lire_dual.py` ou `probe_npu.py`. Rejeu 48 : 58/58 décisions et espèces identiques.

*État.* Mesurée sur la carte : écartée (fiche suivante). *Agent / branche.* 02 ; `exp/vela52`.

---

## 37 bis. Vela 5.2 (PC, lecture code agent 03) — **Écarté**

*Verdict (2026-12-19, MESURÉ).* Sur la carte, le détecteur 512 compilé par Vela 5.2 reste à 104 ms, comme avec 5.1 (`artifacts/mesures/20261219-052744-detecteur-vela52.json`, rejeu 58/58). Le gain « 101 → 71 ms » annoncé venait de l'estimateur de Vela, pas du flux de commandes (mêmes opérateurs, même flux quasi identique, `notes/2026-12-19-prospection-3.md` § 1). Piste écartée. Vela 5.3.0 ne fait pas mieux (piste 45) : rester en 5.1.0.

---

## 44. Passe Aidge Rescale P1/P1b (prospection 3)

*Question.* La chaîne de Rescale autour des Concat du détecteur (60 Rescale, 22,8 ms / 22,5 % d'après Vela 5.1) peut-elle être réduite en alignant les échelles des producteurs de Concat (L1 : entrées du Concat ; L2 : sortie du Concat), conformément à la règle publiée de LiteRT/ExecuTorch (une seule échelle pour toutes les entrées et la sortie d'un Concat) ?

*Référence à battre.* Détecteur 512 : 104 ms MESURÉ (carte), 101,24 ms Vela 5.1 (60 Rescale = 22,8 ms, 2 MatMul PSA = 35,5 ms).

*Gain visé [POSÉ].* **−14 ms** (L1 + L2 sur 60 Rescale) ; jusqu'à **−19 ms** si l'échelle unique est imposée au groupe A (producteurs de `layers_1`).

*Coût.* 1,5 jour (alignement L1+L2 dans le script d'export Aidge), +1 jour pour le groupe A.

*Risque.* Sorties non identiques à la référence TOSA actuelle : nouvelle référence TOSA et rappel Missouri 1006 à refaire. La fusion des Rescale a été corrigée 6 fois dans Vela 5.3.0 (débordement, QuantizedScale, bornes d'écrêtage).

*Mesure de décision.* Export détecteur 512 modifié, Vela 5.1 : nombre de Rescale et cycles estimés ; flasher sur HP, `npu_ms` par `lire_dual.py` ; rejeu 48 images : 58/58 décisions et espèces identiques à l'ancienne référence TOSA.

*Agent / branche.* 03 ; `exp/passe-rescale` (la prospection la nommait « L1+L2 » ; réalisée sous les noms P1 et P1b).

*Source.* `notes/2026-12-19-prospection-3.md` § 2 (MatMul et Rescale), § 4 tableau pistes 2 et 5.

*État.* **Mise de côté**. Vela 5.1 : 101,24 ms → estimation PC après P1+P1b : **86,92 ms** (−14,3 ms ; P1 seul 87,74 ms, gain de P1b 0,82 ms ; `TABLEAU.md`, `exp/passe-rescale@03ecdbe`). Sur la carte, branche `exp/passe-rescale` (mesure `@14979cc`, v6 ; tête de branche `da76099`) : `npu_ms` **106** contre 105 pour la référence — **aucun gain mesuré**. Diagnostic sans carte : modèle embarqué correct, configuration Vela identique (`ethos-u55-256`, `Shared_Sram`). Hypothèse restante : sur le NPU réel, une passe TABLE coûte autant qu'une passe RESCALE. Le profilage PMU n'a pas été fait (coût jugé trop élevé avant le gel).

---

## 45. Essai Vela 5.3 (prospection 3)

*Question.* Vela 5.3.0 (PyPI, 2026-11-30) améliore-t-elle l'estimation et le flux du détecteur 512 ?

*Référence à battre.* Vela 5.1.0 : 101,24 ms, flux 42 883 mots. Vela 5.2.0 : estimation 71,42 ms (gain d'estimateur seulement, flux quasi identique), régressions de fusion corrigées en 5.3.0.

*Gain visé [POSÉ].* **−1,5 ms sûr** sur `layers_0` (pas horizontal 2 replié dans la profondeur) ; **0 à −8 ms** si les Rescale consécutifs fusionnent (passe `232bdd69`).

*Coût.* 0,5 jour (compilation TOSA 512 avec 5.3.0, comptage Rescale et passes, sans regarder les ms).

*Risque.* Sorties à revérifier (3 Clamp explicites, écrêtage int32 modifié) ; pilote non vérifié pour la 5.3 (générateur de flux U55 modifié). Tout changement de Vela exige le rejeu 48 contre la référence TOSA.

*Mesure de décision.* Compiler le TOSA 512 avec Vela 5.3.0, compter les Rescale et les passes ; si le nombre de Rescale baisse, flasher et rejouer les 48 images.

*Agent / branche.* 03 ; –.

*Source.* `notes/2026-12-19-prospection-3.md` § 1 (Vela 5.2 estimateur), § 52-60 (Vela 5.3), § 4 tableau pistes 4 et 5.

*Verdict (2026-12-31, PC, `scripts/npu/comparer_vela.py`).* **Abandonnée, sans flash.** Vela 5.3.0 estime 71,43 ms au lieu de 101,24, mais
2 648 de ses 2 689 commandes du NPU sont identiques à celles de la 5.1.0, et le nombre de `Rescale` ne baisse pas (60 → 60). Les
2 046 commandes de *pooling* sont toutes identiques alors que leur temps estimé est divisé par deux : c'est surtout le modèle de coût
qui a changé. Même constat en 416 (1 943 sur 1 989 ; 59,36 → 43,12 ms estimés).

---

## 46. Étalonnage estimateur Vela 5.1 sur 320/416/512 (prospection 3)

*Question.* Quel est l'erreur de l'estimateur Vela 5.1 sur les trois résolutions déjà mesurées sur la carte, pour fixer le coût réel des Rescale et du PSA ?

*Référence à battre.* Mesures carte (MESURÉ) : 320 → 31,2 ms (avec `--silu-table --rescale-maxpool`) ; 416 → 59,0 ms ; 512 → 104 ms. Estimations Vela 5.1 correspondantes à relever.

*Gain visé [POSÉ].* Aucun gain direct : **fixe la valeur des pistes 2 et 3** (Rescale et PSA).

*Coût.* 1 à 2 h sur PC (trois exports existants, Vela 5.1.0 en `--verbose-performance`).

*Risque.* Aucun.

*Mesure de décision.* Tableau : résolution, ms carte, ms Vela 5.1, écart % ; la version dont l'erreur reste constante sur les trois points donne le coût réel des Rescale et du MatMul PSA (qui varie en N² : 100, 169, 256 jetons).

*Agent / branche.* 03 ; –.

*Source.* `notes/2026-12-19-prospection-3.md` § 1 (lignes 38-41), § 4 tableau piste 5.

*Verdict (PC, `notes/2026-12-19-etalonnage-vela.md`).* **Faite.** Carte / Vela 5.1.0 : 1,00 en 320, 0,995 en 416, 1,027 en 512. Le total est
donc fiable à 3 % près. Le gain par famille d'opérateurs ne l'est pas : la note prévoyait que les −14 ms estimés sur les `Rescale` se
retrouveraient, la carte a mesuré 0 (piste 44). Règle : aucun gain annoncé d'après Vela seul. Valable pour la 5.1.0 seulement, les 5.2 et
5.3 sous-estiment d'environ 30 % (piste 45).

---

## 47. 4 registres AE/AWB manquants pour capteur réduit (prospection 3)

*Question.* La sortie 512×288 (ou 512×512) du MT9M114 demande-t-elle les 4 registres de fenêtres de statistiques AE et AWB (absents de la spécification de l'agent 09) pour que l'exposition et la balance des blancs restent justes ?

*Référence à battre.* Spécification `notes/2026-12-19-spec-capteur-reduit.md` : registres fenêtre/sortie confirmés, AE/AWB oubliés.

*Gain visé [POSÉ].* Condition sine qua non du capteur réduit (piste 40 de l'audit / fiche « Capteur réduit » : −28 ms tour, 1,3 Mo SRAM0). Sans ces registres : exposition et balance des blancs faussées [POSÉ], biaisant aussi les mesures de rappel.

*Coût.* 4 écritures I2C avant le *change-config* : `0xC918` = `0xC91A` = `0x01FF` (511), `0xC920` = `0xC922` = `0x0065` (101).

*Risque.* Filtre du scaler non documenté (critère 5 : netteté, MAE à juger par simulation BOX/LANCZOS) ; artefacts de reconfiguration (écarter 10 premières trames).

*Mesure de décision.* Sur la carte : image stable (pas de trame décalée), exposition visuelle correcte, puis `loop_ms` et `npu_ms` inchangés, rejeu 48 identique.

*Agent / branche.* 02 ; –.

*Source.* `notes/2026-12-19-prospection-3.md` § 3 (lignes 111-115), § 4 tableau piste 1.

---

## Capteur réduit (spécification `notes/2026-12-19-spec-capteur-reduit.md`) — **Au second plan**

*Question.* Configurer le MT9M114 pour sortir directement 512×288 (au lieu de 1280×720) évite-t-il le redimensionnement Helium ?

*Référence à battre.* v4 : redimensionnement 32,85 ms, capture 34 ms, tour 163,4 ms. SRAM0 : `raw_image` 1 843 200 o.

*Gain visé [POSÉ].* **−28 ms [POSÉ]** sur le tour (sortie capteur 512×288 ≈ capture 6 ms vs 34 ms) ; **1,3 Mo libérés en SRAM0** (second tampon d'écran possible, piste 40).

*Articulation avec la piste 40 (double tampon).* L'audit montre qu'après le double tampon (piste 2), le gain du capteur réduit **sur le tour devient ~0** (le redimensionnement est déjà caché sous le NPU). Il garde son intérêt mémoire (1,3 Mo de SRAM0, second tampon d'écran) et rend la « trame fraîche » (piste 43) sans risque de marge.

*État.* Suspendue (verdict ci-dessous). *Agent / branche.* 03 ; `exp/capteur-reduit-sim`.

*Verdict (2026-12-19, SIMULÉ).* La simulation sur PC n'a donné aucun rappel exploitable (`exp/capteur-reduit-sim`). Une fois le double tampon fait (piste 40), son gain sur le tour tombe à environ 0, car il porte sur les mêmes ~33 ms de capture. Il ne garde qu'un intérêt mémoire (1,3 Mo de SRAM0, second tampon d'écran) et rend la « trame fraîche » (piste 43) sans risque de marge.

---

## 49. Prétraitement Helium côté HE (P3)

*Question.* Le prétraitement Helium côté HE (`rgb888_mirror_to_codes_mve`, option `DUAL_HE_FAST_PREPROCESS`) peut-il remplacer la voie C (`rgb888_mirror_to_codes`) et faire gagner −9 à −10 ms sur `classify_us` ?

*Référence à battre.* v6.1 : `classify_us` 86,65 ms (moyenne sur rejeu 48), HE miroir C.

*Gain visé [POSÉ].* **−9 à −10 ms** sur `classify_us` (→ ~77–78 ms).

*Essai.* Branche `exp/he-helium` (commit `da1228b7`) : implémentation MVE du miroir + conversion en codes int8 dans `cpp/dual_mailbox/he_fast_preprocess.cpp`, activée par `DUAL_HE_FAST_PREPROCESS=ON`.

*Mesure de décision.* `classify_us` sur la carte (moyenne sur 48 images) ; rejeu 48 : 58/58 décisions et espèces identiques ; pas de figeage du HE.

*Résultat (MESURÉ, cycle 99).* Sans le miroir MVE (conversion seule) : `classify_us` passe de **86,65 à 82,85 ms** (−3,8 ms, 58/58 identique). **Avec le miroir MVE** : le HE fige dans `ethosu_wait` sur la carte (cause inconnue, pas de faute NPU signalée). Le miroir MVE est donc désactivé.

*Verdict (MESURÉ, cycle 106, v6.2, intégration `422866d5`).* **Adoptée** : conversion Helium de l'imagette droite côté HE, miroir en C (`DUAL_HE_MIRROR_MVE=OFF` par défaut). Selftest 5 animaux : `classify_us` 86,65 → 82,70 ms, `e2e_us` 273,7 ms (302 au plus) ; scène vide : tour 109,0 ms, `hp_stalls`/`hp_dropped` 0. Rejeu 48 : 58 boîtes, espèces et logits identiques à `rejeu_fond12_c61.json` (`artifacts/res/rejeu_v62.json`). HP `0183bb0d…`, HE `8d297927…` (`artifacts/firmware/bicoeur-512-fond12-v6.2-he-helium-2026-12-19/`). Le gain (−3,95 ms) reste sous les −9 à −10 ms [POSÉ]. **Miroir MVE exclu** (fige le HE dans `ethosu_wait`, cause inconnue ; ne pas l'activer).

*État.* ✅ Adoptée (v6.2).

*Agent / branche.* 02 ; `exp/he-helium`.

*Source.* `notes/2026-12-19-audit-he-mailbox.md` (R2, diagnostic démarrage HE) ; commit `da1228b7`.

---

## 50. Seuil de détection 0,15 en production

*Question.* Avec le classifieur `fond12` (rejet à marge −8), abaisser le seuil du détecteur de 0,25 à 0,15 (REQ-010) rapporte-t-il assez d'animaux pour justifier les fausses alertes ?

*Verdict (PC, `notes/2026-12-19-seuil-et-rejet.md`).* **Écartée, on garde 0,25.** Missouri : 433 contre 434/685 animaux (0,25 contre 0,15), 24–48 px 40 contre 41/97, images vides signalées 28 contre 38/329 ; rejeu 48 : chaîne 0,8125 contre 0,8333, aucune espèce juste perdue. 0,15 gagne **1 animal pour 10 fausses alertes de plus**. Réserve : écarts d'une boîte, sur PC seulement (pas de mesure carte).

*Agent / branche.* 03 ; –. Voir aussi la piste 30 (classe « fond »).

---

## 51. Écrêtage par nœud de la tête stride 32 (640)

*Question.* Écrêter par nœud les sorties `classes.2.1.0` et `classes.2.1.1` (tête stride 32), avec une calibration élargie limitée à cette branche, évite-t-il la compression des scores int8 du 640 (maxima int8/flottant 0,96 → 0,74 → 0,64) ?

*Verdict (PC, cycle 125).* **Suspendue avec le 640** (réservée au 640). Rejeu 48 (flottant / int8) : 512 → 43/43, 416 → 40/43, 640 → 43/39. Rapport médian des scores stride 32 : 0,90 en 512, 1,00 en 416, 0,86 en 640. Source : `notes/2026-12-19-annexe-qualite.md`, section « Grands plans en 512 et 416 ».

*Statut.* **Close avec le 640** (aucun essai de l'écrêtage par nœud). Les variantes d'export MAX/KL/AA/calibration 128 n'ont rien donné (rejeu 48 de 33 à 40/48, contre 43/48 en flottant). Gain espéré [POSÉ] : retrouver le niveau flottant du 640 ; à ne tenter que si le 640 redevient utile (piste 28 suspendue, ≈ +95 ms de NPU). L'int8 n'abîme pas les grands plans en 512 (écart de 1 animal) ; un cas isolé à surveiller : un grand plan de 508 px, logit 4,0 → 0,25 (`annexe-qualite.md`, « Grands plans en 512 et 416 »).

*Mesure de décision.* Rejeu 48 en 640 ≥ 43/48 et rapport des maxima int8/flottant > 0,9 sur la tête stride 32 (PC).

*Agent / branche.* 03 ; –. Source : `notes/2026-12-19-annexe-qualite.md`.

---

## Capteur réduit / VGA : verdict de l'annexe « Rapide » (cycle 115)

**Suspendue.** Le plafond de tour (≈ 79,5 ms en 416 comme en 320) vient de l'enchaînement capture/redimensionnement, pas du capteur (`notes/2026-12-19-annexe-rapide.md`). Le gain attendu du capteur VGA était faux : le redimensionnement coûte au prorata des pixels de sortie, donc une sortie capteur plus petite n'y change rien d'utile. Option A sur `exp/camera-vga` : 79,2 ms. Les trames lues à 0 ne sont pas un résultat de l'option : la scène était noire même en 1280 × 720 sur la v6.3 (éclairage ; annexe Rapide), l'option n'a donc pas pu être jugée sur l'image. À reprendre seulement pour le gain mémoire (1,3 Mo de SRAM0).

---

## Fragilités relevées (veille, 2026-12-16)

- **Images vides** : 23,7 % est un majorant (annotation incomplète) ; ne pas conclure sur des écarts de quelques
  points avant l'audit de la piste 24.
- **Petits animaux** : les 50 % de 24–48 px viennent du 320 ; la référence 416 reste à refaire, d'où le gain de 4
  points global (75,6 vers 79,6) ne doit pas se lire comme un gain sur les petits.
- **Nuit** : le jeu Missouri mêle jour et nuit ; 72 % d'espèces justes sur un sous-jeu dont la taille n'est pas
  rappelée ici (voir note) : intervalle de confiance large probable.
- **Rejeu J-Link** : il remplace l'image de la caméra ; il ne teste ni l'optique, ni l'exposition, ni la chaîne
  de capture.

---

## 52. Arène du HE en SRAM0 (diagnostic contention, cycles 135-136)

> **Verdict (cycle 136) : adoptée en v6.7** (`-DDUAL_HE_ARENA_SRAM0=ON`, arène du HE en SRAM0 à `0x023B8400`).

*Question.* Pourquoi le détecteur passe-t-il de 105 ms (scène vide) à ~121 ms au selftest ?
*Diagnostic (cycle 135, `notes/2026-12-20-contention-npu-v66.md`).* L'arène du HE est dans la même SRAM1 que celle du détecteur : les deux NPU se disputent la mémoire. Ce n'était pas le travail du M55-HP sous le NPU. Porte mesurée : détecteur 121,5 ms avec le HE en marche, 105 ms HE arrêté.
*Résultat (MESURÉ, cycle 136).* Selftest 5 animaux v6.6 → v6.7 : tour 131,03 → 118,05 ms, détecteur 121,47 → 108,5 ms, HE 84,2 ms inchangé, `e2e_us` 257,3 → 230,7 ms ; scène vide 109,65 ms inchangée ; rejeu 48 identique. v6.7 = nouvelle référence de la carte. *Agent.* 02.

