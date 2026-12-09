# Détecteur int8 : sorties de classe resserrées, mesure sur le NPU par rejeu d'images, pièges photographiques

- **Auteur** : LeslieY0919
- **Date** : 2026-12-08 (rejeu des pièges photographiques et firmwares de diagnostic : nuit du 8 au 9)
- **État** :
  - [MESURÉ] sur PC : rappel du détecteur flottant et int8 (Aidge, modèle de référence TOSA), sur les images
    d'iNaturalist et sur 1 006 images de pièges photographiques annotées à la main.
  - [MESURÉ] sur la carte (AppKit E7, cœur HP) : la chaîne rejouée sur 288 images de test, puis sur les images de
    pièges photographiques, par la J-Link. C'est le NPU qui calcule ; seule la caméra est court-circuitée.
  - [POSÉ] : les cibles et le seuil de confiance auxquels ces chiffres sont comparés (CLAUDE.md §2).
  - Suite de [la note sur la chaîne](2026-12-08-chaine-detecteur-classifieur.md), dont elle corrige deux points
    (voir « Ce que ça change »). Conclusions reportées dans [AGENTS.md](../AGENTS.md) et
    [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md).

## En bref

1. **La perte de rappel due à l'int8 venait surtout de l'échelle des sorties de classe**, et elle se corrige sans
   toucher aux poids : sur PC, le rappel int8 passe de 86,5 % à 91,6 %, pour 93,2 % en flottant.
2. **On peut maintenant noter la chaîne sur le NPU lui-même**, sans reflasher : `scripts/board/replay_chain.py`
   écrit des images de test dans le tampon de la caméra et relit les résultats.
3. **Le NPU retrouve moins d'animaux que le modèle de référence TOSA** : 3 à 5 points de rappel en moins, avant
   comme après la correction. Les chiffres mesurés sur PC étaient donc optimistes. L'écart vient surtout des
   SiLU du détecteur, pas de son bloc d'attention (trois firmwares de diagnostic, §3).
4. **Sur la carte, la correction fait passer le rappel de 77,1 % à 82,6 %** et la chaîne complète de 66,0 % à
   71,2 % (288 images de test, classifieur 128 × 128).
5. **Sur des images de pièges photographiques annotées à la main**, le détecteur flottant en 320 × 320 retrouve
   76,5 % des animaux : 98 % de ceux de 96 px et plus, 53 % de ceux de 24 à 48 px. Sur la carte : 72,4 %.
6. **Fausses alarmes** : sur 329 images notées sans animal, la carte signale un animal sur 36 (10,9 %), le modèle
   de référence TOSA sur 63 (19,1 %), le flottant sur 60 (18,2 %). Une part de ces images montre en réalité un
   animal : ces taux majorent le vrai taux.
7. **Monter en résolution reste possible** : 416 × 416 tient dans les budgets d'après Vela (95 ms, 1,36 Mio).

## 1. Les sorties de classe du détecteur

**La cause.** Aidge règle l'échelle int8 d'une sortie sur la plage de la convolution qui la produit, *avant* le
ReLU du plancher. Le plancher de 8 (note précédente) ne resserre donc l'échelle que si la convolution elle-même
ne descend pas trop bas. C'est le cas au pas de 8 (pas de quantification de 0,13 logit), pas aux pas de 16 et
de 32, où les logits de fond descendent sous −300 : le pas y restait de 2,3 à 2,4 logits, et le code le plus
élevé ne dépassait pas 5.

**Le correctif** (`--cls-range 16` de `scripts/npu/sdk_eval_detector.py`, fonction
`sdk_commun.resserrer_sorties`). Après la quantification du SDK et avant l'export, le facteur d'échelle du
`Quantizer` qui suit la dernière convolution de classe est multiplié (par 18 à 20 aux pas de 16 et de 32), pour
que la pleine échelle int8 vaille 16 logits. Ce qui dépasse sature : sous le plancher, le ReLU le ramenait déjà
à zéro. Les poids ne changent pas, rien n'est réentraîné, et le firmware n'a pas à changer : il lit l'échelle de
chaque sortie dans `model_io.json`.

| Sortie de classe | Pas de quantification avant | après | Code le plus élevé avant | après |
|---|---|---|---|---|
| pas de 8 | 0,127 logit | 0,126 | 63 | 64 |
| pas de 16 | 2,394 | 0,126 | 5 | 95 |
| pas de 32 | 2,270 | 0,126 | 5 | 80 |

**Mesure sur PC**, MDv6-YOLOv10-c officiel en 320 × 320, seuil 0,25. La référence est la boîte du détecteur
flottant à 640 px ; ce n'est pas un rappel sur des annotations humaines.

| | Flottant | int8 avant | int8 après |
|---|---|---|---|
| 296 images du jeu, hors calibration (graphe Aidge) | 93,2 % | 86,5 % | **91,6 %** |
| 288 images entières de test (graphe Aidge) | 89,2 % | — | 87,8 % |
| 288 images de test, modèle de référence TOSA | — | 82,3 % | 86,8 % |
| … dont animaux de 192 px et plus | — | 72,3 % | 80,4 % |
| Chaîne complète, classifieur 96 × 96 (TOSA) | — | 72,2 % | 76,0 % |
| Chaîne complète, classifieur 128 × 128 (TOSA) | — | 70,8 % | 73,6 % |

- L'int8 ne coûte plus que 1,4 à 1,6 point de rappel sur ces deux jeux (6,8 avant) : REQ-018 (5 points au plus)
  est tenue sur cette mesure, qui n'est pas un mAP.
- Vela ne voit aucune différence : 52,2 ms, 804 Kio de SRAM, 1 645 Kio de MRAM, tout sur le NPU.
- La question du seuil à 0,23 (Q9) ne se pose plus dans les mêmes termes : elle venait de ce que le code 3 valait
  un score de 0,233 au pas de 32. Les scores int8 varient maintenant par pas d'environ 0,02 autour du seuil.
- Le décodeur C++ est contrôlé sur les sorties de ce nouvel export (`make check-decoder`, 12 cas réels) : OK.

## 2. Noter la chaîne sur le NPU : le rejeu d'images

L'essai au démarrage (note précédente) ne compare la carte à l'hôte que sur **une** image embarquée dans le
firmware. `scripts/board/replay_chain.py` le fait sur un jeu entier, avec le firmware tel qu'il est flashé :

1. la J-Link pose un point d'arrêt matériel à l'entrée de `run_chain`, que la boucle caméra atteint une fois par
   image, juste après la capture ;
2. à chaque arrêt, le résultat de l'image précédente est relu dans `g_chain`, puis l'image de test suivante est
   écrite à la place de celle de la caméra, dans le tampon RGB888 (`loadbin … noreset`, en SRAM) ;
3. le cœur repart : prétraitement, détecteur sur le NPU, décodage, recadrage, classifieur, affichage.

Rien n'est écrit en MRAM ; le point d'arrêt est retiré à la fin. Les images vues par la carte sont les mêmes, à
l'octet près, que celles de l'évaluation sur PC : leur empreinte est comparée image par image.
Compter 1,5 à 5 s par image.

**Résultat sur les 288 images entières de test**, classifieur 128 × 128, seuil 0,25 :

| | Modèle de référence TOSA (PC) | NPU (carte) |
|---|---|---|
| Firmware d'avant (plancher seul) : animal retrouvé | 82,3 % | **77,1 %** |
| … chaîne complète | 70,8 % | 66,0 % |
| Firmware corrigé (`--cls-range 16`) : animal retrouvé | 86,8 % | **82,6 %** |
| … chaîne complète | 73,6 % | 71,2 % |
| … animaux de 192 px et plus retrouvés | 80,4 % | 77,7 % |

Firmware corrigé, image par image : 231 animaux retrouvés par les deux, 19 par la référence seule, 7 par la
carte seule, 31 par aucune ; même nombre de détections sur 252 images ; même espèce pour 218 des 231 animaux
retrouvés par les deux.

- **Le NPU n'est pas le modèle de référence TOSA**, et l'écart coûte 4 à 5 points de rappel. L'essai au démarrage
  du firmware corrigé redit ce qu'on avait vu sur une image : 64 à 75 % des codes des sorties de boîtes diffèrent,
  de 2,3 à 4,1 codes en moyenne ; les sorties de classes diffèrent pour 0 à 3 % des codes. Le classifieur, lui,
  rend les mêmes codes que la référence quand l'imagette est la même.
- Temps mesurés pendant le rejeu, l'image étant cette fois en SRAM : détecteur 43,3 ms, décodage 0,26 ms,
  recadrage 4,75 ms par imagette, classifieur 2,94 ms par imagette. Le recadrage n'est donc pas plus rapide
  depuis la SRAM que depuis la MRAM, contrairement à ce que supposait la note précédente.

## 3. D'où vient l'écart entre le NPU et la référence

> **Correction du 2026-12-09.** La conclusion de cette section est fausse : l'écart ne vient pas des SiLU. Il
> vient d'un changement d'échelle du SPPF que Vela n'exécute pas sur le NPU, et il est supprimé depuis. Les
> mesures ci-dessous restent justes, leur interprétation non. Voir
> [la note du 2026-12-09](2026-12-09-ecart-npu-tosa-sppf.md). — LeslieY0919

L'essai au démarrage compare, sur une image, les six sorties du détecteur calculées par le NPU à celles du
modèle de référence TOSA, pour le même `model.tosa`. Pour savoir quels opérateurs portent l'écart, trois variantes
du détecteur ont suivi la même chaîne (export, Vela, firmware, flash, essai au démarrage) :
elles ne servent qu'à comparer les deux calculs. Elles ne sont pas réentraînées, et celles sans SiLU ne
détectent plus rien.

| Détecteur | Codes différents, sorties de boîtes (pas de 8 / 16 / 32) | Écart moyen, en codes | Écart maximal | Temps du détecteur sur la carte |
|---|---|---|---|---|
| officiel (SiLU, attention) | 64,5 % / 75,1 % / 72,6 % | 2,28 / 4,12 / 2,30 | — | 43,3 ms |
| sans le bloc d'attention | 74,2 % / 73,5 % / 64,7 % | 2,43 / 2,60 / 1,45 | 49 / 45 / 14 | — |
| SiLU remplacés par des ReLU | 27,2 % / 25,7 % / 35,8 % | 0,30 / 0,27 / 0,42 | 5 / 3 / 4 | 27,4 ms |
| ReLU et sans attention | 29,6 % / 27,9 % / 41,5 % | 0,33 / 0,30 / 0,49 | 7 / 3 / 5 | 16,9 ms |

- **Le bloc d'attention n'y est pour rien** (Softmax entier, deux MatMul) : sans lui, l'écart est le même.
- **Les SiLU portent l'essentiel de l'écart** : sans eux, l'écart moyen est divisé par 5 à 15. Le graphe en compte
  69, exportés chacun en une table pour la sigmoïde (TOSA `TABLE`), un `MUL` de deux int8 vers int32, puis un
  `RESCALE` vers int8.
- **Il reste un écart d'un code sur un quart à un tiers des valeurs** sans SiLU : convolutions, additions,
  concaténations, redimensionnements. C'est l'ordre de grandeur d'un arrondi différent.
- Limites : une seule image ; les variantes ont d'autres plages d'activation que le modèle officiel. Lequel des
  trois opérateurs du SiLU diverge, et pourquoi, n'est pas établi. Dans Vela 5.1.0, `rewrite_rescale`
  (`tosa_graph_optimiser.py`) ne traite le `RESCALE` qu'après une convolution, après une addition, ou d'int8 à
  int8 : comment celui qui suit le `MUL` est compilé reste à lire.
- Piste, non essayée : le SiLU quantifié est une fonction du seul code int8 d'entrée. Une table unique de
  256 entrées le calculerait exactement des deux côtés, et sans `MUL`. Cela demande un abaissement de plus dans
  `aidge-tosa-fork`, sur le modèle de celui de la sigmoïde : à voir avec le porteur.
- Mesure annexe : sur la carte, les SiLU coûtent 16 ms sur 43, et le bloc d'attention une dizaine.

## 4. Sur des images de pièges photographiques

Les jeux tirés d'iNaturalist sont des photos cadrées sur l'animal, leur boîte de référence vient du détecteur
lui-même, et aucune image n'est vide. `scripts/detector/fetch_camera_traps.py` récupère de **Missouri Camera
Traps** (LILA BC, licence CDLA-Permissive-1.0) les deux parties annotées image par image : 867 images dont tous
les animaux sont tracés à la main, et 329 notées sans animal. Vingt espèces, d'Europe (cerf, chevreuil,
sanglier, renard, mouflon, lièvre) et du Panama. `scripts/detector/eval_camera_traps.py` les présente au
détecteur comme la carte les verrait (carré central réduit à 320 px) ; 190 images sont écartées parce qu'un
animal sort du carré. Restent 677 images avec 685 animaux, et 329 images sans animal.

Ce jeu n'est pas dans la liste publiée des données d'entraînement de MegaDetector v3 à v5 ; pour MDv6, aucune
liste n'est publiée. « Jamais vu par le modèle » reste une hypothèse.

**Rappel par animal tracé**, seuil 0,25, entrée 320 × 320 :

| Plus petit côté de l'animal, en pixels de l'image de 320 | Animaux | Flottant | int8 (TOSA) | NPU (carte) |
|---|---|---|---|---|
| tous | 685 | 76,5 % | 75,6 % | **72,4 %** |
| moins de 24 px | 17 | 23,5 % | 17,6 % | 17,6 % |
| 24 à 48 px | 221 | 52,9 % | 54,3 % | 51,6 % |
| 48 à 96 px | 279 | 85,3 % | 84,6 % | 79,9 % |
| 96 px et plus | 168 | 98,2 % | 94,6 % | 92,9 % |

- La quantification coûte ici 0,9 point (flottant contre TOSA) ; le NPU en perd 3,2 de plus. Image par image, la
  carte et la référence voient les mêmes octets (1 006 empreintes égales) : 490 animaux retrouvés par les deux,
  28 par la référence seule, 6 par la carte seule.
- Le rappel s'effondre sous 48 px de côté : c'est la résolution d'entrée qui limite, pas l'int8 (§5).
- Temps sur la carte pendant ce rejeu : détecteur 43,3 ms, décodage 0,25 ms, recadrage 4,6 ms et classifieur
  2,9 ms par imagette.

**Images sans animal** (329), part de celles où au moins un « animal » est détecté :

| | Seuil 0,25 | Seuil 0,23 |
|---|---|---|
| Flottant | 18,2 % (60) | 20,1 % (66) |
| int8 (TOSA) | 19,1 % (63) | 21,0 % (69) |
| NPU (carte) | 10,9 % (36) | — |

- **Ce taux majore le vrai taux de fausses alarmes.** Sur une planche de 24 de ces images, regardées une à une,
  plusieurs montrent bien un animal que l'annotation n'a pas retenu : un pécari qui remplit l'image (score 0,97),
  des tinamous, un petit animal au bord de l'eau. D'autres sont de vraies fausses alarmes : des gouttes sur
  l'objectif (scores de 0,33 à 0,84), une branche.
- La comparaison entre modèles et entre seuils, elle, reste valable : mêmes images, mêmes étiquettes.
- **La carte signale moins que la référence TOSA** : 34 images signalées par les deux, 29 par la référence seule
  (scores de 0,25 à 0,86), 2 par la carte seule. C'est le même écart que pour le rappel, vu de l'autre côté : sur
  les 579 images où les deux ont une détection, le meilleur score est le même 197 fois, plus bas sur la carte
  246 fois, plus haut 136 fois (−0,035 en moyenne). La carte rend 598 détections, la référence 662. Le NPU perd
  donc des animaux et des fausses alarmes à la fois ; ce n'est pas un gain, c'est un calcul qui s'écarte du
  modèle.

**Espèces.** Trois espèces du jeu sont connues du classifieur de l'équipe : chevreuil, sanglier, renard
(80 animaux dans le champ). Chaîne int8 sur PC (modèle de référence TOSA, classifieur 96 × 96) :

| Espèce | Animaux | Retrouvés | Espèce juste | Confondue avec |
|---|---|---|---|---|
| chevreuil | 30 | 30 | 30 | — |
| renard | 19 | 18 | 14 | sanglier (3), chevreuil (1) |
| sanglier | 31 | 27 | 20 | chevreuil (6), blaireau (1) |
| **total** | 80 | 75 | 64 | |

Sur la carte (classifieur 128 × 128) : 74 retrouvés, 62 à la bonne espèce (chevreuil 29 sur 30, renard 12 sur 19,
sanglier 21 sur 31).

- 64 animaux sur 80 reçoivent la bonne espèce : 80 %, et 85 % de ceux que le détecteur retrouve. C'est le même
  ordre de grandeur que sur les photos d'iNaturalist (88 %), alors que le classifieur n'a jamais vu d'image de
  piège photographique : beaucoup sont prises de nuit, en infrarouge.
- 80 animaux, c'est peu : l'intervalle de confiance à 95 % est d'environ ± 9 points. L'écureuil du jeu n'est pas
  compté : son dossier est rangé avec les espèces du Panama, ce n'est sans doute pas l'écureuil roux.

## 5. Résolution d'entrée

Même export (`--cls-floor 8`, `--cls-range 16`), cible HP. Temps et mémoire : estimations de Vela. Rappel : 296
images du jeu iNaturalist hors calibration (référence : détecteur flottant à 640 px), et les 685 animaux tracés
à la main de Missouri Camera Traps.

| Entrée | Temps NPU | SRAM | MRAM | Rappel flottant / int8, iNaturalist | Rappel flottant, pièges photo |
|---|---|---|---|---|---|
| 320 × 320 | 52,2 ms | 804 Kio | 1 645 Kio | 93,2 % / 91,6 % | 76,5 % |
| 384 × 384 | 77,8 ms | 1 156 Kio | 1 645 Kio | 96,3 % / 91,6 % | 79,4 % |
| 416 × 416 | 94,6 ms | 1 356 Kio | 1 645 Kio | 95,3 % / 93,6 % | 80,3 % |
| 480 × 480 | 133,1 ms | 1 804 Kio | 1 645 Kio | 98,0 % / 95,3 % | 82,2 % |

- Tout passe sur le NPU à chaque taille, et la MRAM ne change pas.
- Les quatre tailles tiennent dans le budget [POSÉ] de 2,5 Mo d'arène pour le détecteur. Dans le firmware actuel,
  l'arène du SDK fait 2 Mio, partagée avec le classifieur (512 Kio réservés) : 416 y tient, 480 demande de la
  redécouper (`PIPELINE_ARENA`, `CLASSIFIER_ARENA`).
- Sur la carte, le 320 prend 43 ms pour 52 estimés : les temps réels sont sans doute sous ces estimations.
- Le gain vient des petits animaux : sur les pièges photo, 5,7 points de rappel entre 320 et 480.
- Non fait : compiler et flasher une de ces tailles. La caméra doit alors livrer une image de cette taille
  (`board::camera_init`), et l'affichage est à revoir.

## Ce que ça change pour le projet

- **Le détecteur à flasher est celui de `--cls-range 16`.** Il est sur la carte depuis le 2026-12-08
  (`build/pipeline_runner_plage16_hp`).
- **Corrections à la note précédente** : le rappel de 82 % et la chaîne à 71-72 % étaient mesurés sur le modèle
  de référence TOSA ; sur le NPU, c'était 77 % et 66 %. Et baisser le seuil à 0,23 (Q9) n'est plus la bonne
  réponse au problème qu'elle décrivait.
- **REQ-017** (rappel d'au moins 70 %) : tenue sur la carte sur les images de test d'iNaturalist (82,6 %) ;
  sur les pièges photographiques, 72,4 % sur la carte en 320 × 320. La marge est faible, et ces images sont celles
  où l'animal tient entier dans le carré central.
- **REQ-033** (animal de 24 × 24 px détectable) : non tenue en 320 × 320. À cette taille, le détecteur flottant
  lui-même ne retrouve qu'un animal sur quatre (17 animaux seulement), et un sur deux entre 24 et 48 px.
- **L'écart entre le NPU et la référence TOSA est maintenant chiffré, et localisé dans les SiLU** : c'est la
  première perte à reprendre, avec le porteur (Q8).

## À vérifier

- Comment Vela compile le SiLU (`TABLE`, `MUL`, `RESCALE`) et lequel des trois s'écarte de la référence ; essayer
  un SiLU en une seule table. Refaire l'essai des variantes sur plusieurs images.
- Présenter de vrais animaux à la caméra : toutes ces mesures court-circuitent le capteur.
- Mesurer un mAP sur les boîtes tracées à la main, pour REQ-018 au sens strict.
- Essayer 384 ou 416 sur la carte, si l'équipe veut gagner sur les petits animaux.

## Reproduire

Sur la machine avec GPU (`make dataset-camera-traps` n'a besoin que de Python) :

```sh
python scripts/detector/export_onnx_npu.py --size 320 --cls-floor 8
make dataset-camera-traps
python scripts/detector/eval_camera_traps.py --onnx models/detector/MDV6-yolov10-c_brut_320_plancher8.onnx \
    --dataset data/datasets/camera_traps/missouri --conf 0.25 0.23           # flottant, onnxruntime
```

Dans l'image `docker/aidge/` (dépôts du porteur en tête du `PYTHONPATH`) :

```sh
D=exports/npu/sdk_MDV6-yolov10-c_brut_320_plancher8_plage16_hp_eval
C=exports/npu/sdk_equipe5_mobilenetv2_050_128_g2_hp
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_320_plancher8.onnx --size 320 \
    --dataset data/datasets/inat/faune --eval 300 --cls-range 16 --verify --dump-cases 12 --out $D
python scripts/npu/sdk_eval_chain.py --detector $D --classifier $C --dataset data/datasets/inat/faune \
    --out $D/chain_cls128.json --selftest-dir exports/npu/selftest_plage16_128
python scripts/detector/eval_camera_traps.py --detector $D --classifier $C \
    --dataset data/datasets/camera_traps/missouri --conf 0.25 0.23 --out exports/camera_traps/missouri_int8.json
```

Sur la machine reliée à la carte, firmware compilé et flashé comme dans
[docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md) §4 et §5 (le flash est une opération à faire valider) :

```sh
source scripts/board/env.sh
python scripts/board/replay_chain.py --build build/pipeline_runner_hp --dataset data/datasets/inat/faune \
    --detector $D --classifier $C --reference $D/chain_cls128.json
python scripts/board/replay_chain.py --build build/pipeline_runner_hp --dataset data/datasets/camera_traps/missouri \
    --frames data/datasets/camera_traps/missouri/frames.jsonl --detector $D --classifier $C \
    --reference exports/camera_traps/missouri_int8.json
```
