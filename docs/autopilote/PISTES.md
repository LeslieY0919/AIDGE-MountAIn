# Pistes d'amélioration

Numéros 1 à 11 : ceux du document du groupe (repris de la session macOS du 2026-12, dont le banc Docker sans carte
est abandonné). À partir de 12 : pistes ouvertes depuis, la carte étant disponible. L'agent 06 en ajoute au fil du
projet ; le cerveau tranche.

**Étiquettes** : MESURÉ (carte, firmware identifié) · PC (ce poste : TOSA, flottant, Vela) · SIMULÉ (Renode, sans
NPU) · POSÉ (hypothèse) · SOURCÉ (document). Une affirmation chiffrée sans commande rejouable n'a pas sa place ici.

**Format d'une fiche** : *Question* · *Référence à battre* · *Essai* · *Mesure de décision* · *Résultat* ·
*Verdict* · *Agent / branche*.

**États** : 🟢 adoptée · 🔴 abandonnée · 🟡 en cours · ⚪ à faire.

| # | Piste | État | Agent | Branche |
|---|---|---|---|---|
| 1 | Budget de calcul | 🟢 base mesurée | 01 | – |
| 2 | Chaîne complète | 🟢 HP seul ; 🟡 à refaire sur ce poste | 01 | – |
| 3 | Approche IA du classifieur | 🟡 | 04 | `exp/classifieur-*` |
| 4 | Résolution d'entrée | 🟡 | 03 | `exp/resolution-*` |
| 5 | Analyse approfondie après détection | ⚪ | 03 / 04 | `exp/seconde-passe` |
| 6 | Statistiques locales | ⚪ | 05 | `exp/stats` |
| 7 | Affichage | ⚪ | 05 | `exp/affichage` |
| 8 | Disque externe | ⚪ (faible priorité) | 05 | – |
| 9 | Analyse récursive / tuiles | ⚪ | 03 | `exp/tuiles` |
| 10 | HP + HE, deux modèles | 🟡 T6 validée sur carte (séquentiel) ; T8 en cours | 02 | `exp/bi-coeur` |
| 11 | Plusieurs animaux par image | 🟢 5 détections ; ⚪ coût mesuré | 02 / 03 | – |
| 12 | Entrée non carrée 16:9 | ⚪ priorité haute | 03 | `exp/entree-16x9` |
| 13 | SRAM6–9 pour l'arène | ⚪ | 03 | `exp/sram-etendue` |
| 14 | Seuil de confiance 0,25 / 0,30 | ⚪ | 03 | `exp/seuil` |
| 15 | Mode caméra adapté | ⚪ | 05 | `exp/mode-camera` |
| 16 | Images de nuit / infrarouge | 🟢 `terrain03` adopté (nuit 64,2 %) | 04 | `exp/nuit-ir` |
| 17 | Banc caméra réel | ⚪ | 05 | `exp/banc-camera` |
| 18 | Énergie | ⚪ | 05 | `exp/energie` |
| 19 | Pipelining HP / HE | 🟡 T8 en cours (après 10) | 02 | `exp/pipeline-bi-coeur` |
| 20 | Rejet « espèce inconnue » | ⚪ | 04 | `exp/rejet-inconnu` |
| 21 | Vote temporel et suivi des boîtes | 🟢 vote ; ⚪ suivi | 04 | `exp/suivi` |
| 22 | Budget mémoire et protocole bi-cœur chiffrés | 🟡 plan et T6 mesurés sur carte | 02 | `exp/bi-coeur-memoire` |
| 23 | Zoom adaptatif sur le plein cadre caméra (SAHI déclenché) | ⚪ | 03 | `exp/zoom-adaptatif` |
| 24 | Faux positifs : audit de l'annotation, classe « fond », calibration du domaine | ⚪ | 03 / 04 | `exp/faux-positifs` |
| 25 | Nuit / IR : jeu d'essai du détecteur et du classifieur | ⚪ | 04 | `exp/nuit-ir-mesure` |
| 26 | Dossier de démonstration : scénario, tableau avant/après | ⚪ | 05 | `exp/demo` |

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

## 3. Approche IA du classifieur

*Question.* Peut-on gagner en top-1 int8 sans ralentir (HE : U55-128 à 160 MHz) ?
*Référence.* `alpes10_mobilenetv2_050_128_ema_mix_kd_g0` : 83,8 % en int8 (PC).
*Essais.* Largeur 0,75 ; 160 × 160 ; plus de données (iNat, licences libres vérifiées) ; distillation plus longue ;
QAT si la PTQ d'Aidge le permet ; augmentation « piège photo » (flou, bruit, noir et blanc).
*Mesure de décision.* Top-1 int8 sur le même test + temps HE (Vela puis carte).
*Agent.* 04.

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
*Carte (2026-12-16, MESURÉ, bi-cœur 512 + terrain03, scène vide).* Tour 182 ms (capture 49, prétraitement 9, détecteur 104, décodage 0,5, affichage 17), **5,4 img/s** contre 8,8 en T8 416 (tour 112 ms) ; arène 1 840 800 o (Vela 1 840 128) ; `hp_stalls` 0, `hp_dropped` 0. Rejeu de 48 images : 0 différence avec la référence TOSA 512. Coût : −39 % de cadence pour +12,4 points en 24–48 px (PC) ; REQ-003 et REQ-006 tenus. Référence TOSA 512 + terrain03 sur 600 images : en cours.
*Décision (orchestrateur, 2026-12-16).* **512 carré adopté par défaut du bi-cœur** (fusion de `exp/detecteur-512`) ; le 416 reste accessible par `-DDUAL_DETECTOR=416`. Images : `artifacts/firmware/bicoeur-final-512-terrain03-2026-12-16/`. Reste : référence TOSA 600 images, `e2e_us` avec animaux.
Détails : [notes/2026-12-16-resolution-416-512.md](../../notes/2026-12-16-resolution-416-512.md).

## 5. Analyse approfondie après détection

*Question.* Une boîte douteuse (score entre 0,15 et 0,35) relancée en recadrage agrandi confirme-t-elle ou
infirme-t-elle l'animal ?
*Essai.* Seconde passe du détecteur sur la zone, ou classifieur avec une classe « fond ».
*Mesure de décision.* Faux positifs sur images vides (référence 23,7 %, PC) sans perte de rappel.
*Agent.* 03 / 04.

## 6. Statistiques locales

*Question.* Quelles statistiques utiles garder sur la caméra (passages par espèce, heures) sans coûter de mémoire ?
*Essai.* Compteurs en SRAM, affichés sur le LCD.
*Agent.* 05.

## 7. Affichage

*Question.* L'affichage (REQ-021/022) est-il lisible pour la vidéo, et que coûte-t-il (6 à 9 ms mesurés) ?
*Agent.* 05.

## 8. Disque externe

*Question.* Enregistrer les imagettes classées (carte SD) ? Faible priorité : pas d'exigence, coût matériel.
*Agent.* 05.

## 9. Analyse récursive / tuiles

*Question.* Découper l'image caméra en tuiles chevauchantes à la résolution du détecteur retrouve-t-il les petits
animaux mieux qu'une image réduite ?
*Essai.* 2 × 1 tuiles 16:9 (ou 3 × 2) + fusion NMS des boîtes ; coût = n × détecteur.
*Mesure de décision.* Rappel 24–48 px, img/s.
*Agent.* 03.

## 10. HP + HE, deux modèles

*Question.* Détecteur sur HP, classifieur sur HE, boîtes par mémoire partagée : cadence et latence ?
*Référence.* HP seul : 7,8–8,3 img/s.
*Essai.* Deux images MRAM (adresses distinctes, TOC à deux entrées : `carte.py flasher --hp … --he …@0x…`), SRAM
découpée, synchronisation MHU (exemples `dual_core_mhu_hp/he` d'E7 Twin et d'Alif), arène classifieur côté HE.
*Mesure de décision.* Résultats identiques au HP seul sur le rejeu ; img/s ; latence par image.
*Agent.* 02.

## 11. Plusieurs animaux par image

*Question.* Le coût par animal (recadrage + classifieur) reste-t-il acceptable à 5 animaux ? Classement séquentiel
ou par lot ?
*Agent.* 02 / 03.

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

## 14. Seuil de confiance

*Question.* 0,25 (POSÉ) ou 0,30 : quel compromis rappel / faux positifs sur les pièges photo ?
*Agent.* 03.

## 15. Mode caméra adapté

*Question.* Configurer le MT9M114 pour une sortie proche de l'entrée du détecteur (CLAUDE.md §2) gagne-t-il en
temps de capture et de prétraitement ?
*Agent.* 05.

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

## 18. Énergie

*Question.* Consommation moyenne (REQ-034, ≤ 150 mW POSÉ) : mesurable avec le matériel disponible ? Sinon,
estimation sourcée (fiches Alif) et modes de veille entre deux images.
*Agent.* 05.

## 19. Pipelining HP / HE

*Question.* HP détecte l'image n+1 pendant que HE classe l'image n : cadence = max(détecteur, classifieur) ?
*Agent.* 02 (après 10).

## 20. Rejet « espèce inconnue »

*Question.* Un animal hors des 10 espèces ne doit pas recevoir un nom au hasard : seuil sur la marge ou classe
« autre » ; taux de faux noms sur des espèces hors liste.
*Agent.* 04.

## 21. Vote temporel et suivi des boîtes

*Référence.* Vote adopté (`-DPIPELINE_VOTE=ON -DVOTE_MIN_MARGIN=8`) : 72,2 % → 75,5 % d'espèces justes (PC).
*Question.* Suivre les boîtes d'une image à l'autre (IoU) pour voter par animal et non par image ?
*Agent.* 04.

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
classification 21 760 µs, par image (et non « ms par animal »). Latence de bout en bout **calculée** ≈ 97 ms (somme), **non mesurée**. T8 (pipelining) en
cours. Ligne `bi-coeur` de `artifacts/mesures/TABLEAU.md`.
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
