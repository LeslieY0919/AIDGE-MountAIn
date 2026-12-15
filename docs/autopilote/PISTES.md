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
| 10 | HP + HE, deux modèles | ⚪ priorité haute | 02 | `exp/bi-coeur` |
| 11 | Plusieurs animaux par image | 🟢 5 détections ; ⚪ coût mesuré | 02 / 03 | – |
| 12 | Entrée non carrée 16:9 | ⚪ priorité haute | 03 | `exp/entree-16x9` |
| 13 | SRAM6–9 pour l'arène | ⚪ | 03 | `exp/sram-etendue` |
| 14 | Seuil de confiance 0,25 / 0,30 | ⚪ | 03 | `exp/seuil` |
| 15 | Mode caméra adapté | ⚪ | 05 | `exp/mode-camera` |
| 16 | Images de nuit / infrarouge | ⚪ | 04 | `exp/nuit-ir` |
| 17 | Banc caméra réel | ⚪ | 05 | `exp/banc-camera` |
| 18 | Énergie | ⚪ | 05 | `exp/energie` |
| 19 | Pipelining HP / HE | ⚪ (après 10) | 02 | `exp/pipeline-bi-coeur` |
| 20 | Rejet « espèce inconnue » | ⚪ | 04 | `exp/rejet-inconnu` |
| 21 | Vote temporel et suivi des boîtes | 🟢 vote ; ⚪ suivi | 04 | `exp/suivi` |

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
