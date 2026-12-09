# Détecteur en 416 px, classifieur à dix espèces, imagette en miroir et vote : la chaîne sur la carte

- **Auteur** : LeslieY0919
- **Date** : 2026-12-09
- **État** :
  - [MESURÉ] sur la carte (AppKit E7, cœur HP) : essais au démarrage en 320 et 416 px, identiques au code près à
    la référence ; 586 images de test rejouées par la J-Link en 320 et 416 px, et les 1 006 images de pièges
    photographiques en 384 px, toutes notées comme la référence ; temps, cadence, arènes.
  - [MESURÉ] sur PC : rappel du détecteur flottant et int8 (modèle de référence TOSA) en 320, 384 et 416 px ;
    précision des variantes du classifieur, en flottant et en int8 ; vote rejoué hors ligne.
  - [POSÉ] : les réglages retenus pour l'affichage (`VOTE_KEEP` 192, `VOTE_MIN_MARGIN` 8) sont un compromis, pas
    un optimum ; le seuil de confiance reste à 0,25 (REQ-010), la courbe est donnée pour en discuter (Q9).
  - Suite de [la note sur l'écart NPU / TOSA](2026-12-09-ecart-npu-tosa-sppf.md), qui garantit que la carte
    calcule comme le modèle de référence : tous les chiffres PC int8 ci-dessous valent donc pour la carte.

## En bref

1. **La carte reconnaît maintenant dix espèces** (blaireau, bouquetin, cerf, chamois, chevreuil, écureuil,
   lièvre, marmotte, renard, sanglier) et **la chaîne complète réussit sur 79,9 % des images de test** en 416 px
   (79,2 % en 320 px), sur 586 images, chiffres relus sur la carte.
2. **Le classifieur int8 passe de 79,7 à 83,8 %** (test, dix espèces) : distillation depuis un ConvNeXt, moyenne
   glissante des poids, mixup, et surtout l'écrêtage KL à la quantification. La recette tient sur trois graines.
3. **Classer aussi l'imagette en miroir** ajoute 2,4 à 2,6 points à la chaîne complète, pour 4 ms de plus par
   animal (`-DPIPELINE_FLIP=ON`).
4. **Le détecteur passe en 416 px** : sur les pièges photographiques, 79,6 % des animaux retrouvés en int8
   contre 75,6 % en 320 px ; 59 ms au lieu de 31 ms, 8 images par seconde au lieu de 12,7.
5. **384 px n'apporte rien** : sa quantification perd 5 points sur les pièges photographiques. L'écrêtage KL, qui
   aide tant le classifieur, ruine le détecteur.
6. **Le vote sur plusieurs images** (`-DPIPELINE_VOTE=ON`) gagne 1 à 3 points d'espèces justes sur les séquences
   des pièges photographiques (72,2 → 75,5 % avec la configuration retenue) ; l'espèce n'est affichée que si le
   vote est assez net.

## 1. Résolution du détecteur : 416 px

Mêmes réglages d'export pour les trois tailles (`--cls-range 16 --silu-table --rescale-maxpool`, écrêtage MSE,
64 images de calibration).

| | 320 px | 384 px | 416 px |
|---|---|---|---|
| Vela : temps du détecteur, SRAM | 31,4 ms, 705 Kio | 48,0 ms, 1 013 Kio | 59,4 ms, 1 188 Kio |
| Carte : détecteur, arène occupée | 31,2 ms, 722 592 o | 47,9 ms, 1 037 984 o | 59,0 ms, 1 217 184 o |
| Carte : cadence de la boucle caméra | 12,7 img/s | 9,3 img/s | 7,8 à 8,3 img/s |
| iNat, 586 images : rappel flottant / int8 | 91,6 / 89,9 % | 92,7 / 89,1 % | 93,0 / 92,5 % |
| Pièges photo, 685 animaux : retrouvés, flottant / int8 | 76,5 / 75,6 % | 79,4 / 74,5 % | 80,3 / 79,6 % |
| Pièges photo, 329 images vides : signalées, flottant / int8 | 18,2 / 19,2 % | 22,8 / 17,9 % | 29,2 / 23,7 % |

Pièges photographiques : jeu Missouri de [la note du 2026-12-08](2026-12-08-detecteur-int8-sur-le-npu.md), seuil
0,25. L'arène du détecteur dispose de 1,5 Mio (arène du SDK de 2 Mio, moins 512 Kio pour le classifieur) : 416 px
y tient. Le binaire pèse 3,21 Mo pour 4,46 Mio de MRAM.

**384 px** perd en int8 plus que ce qu'il gagne en flottant (5 points sur les pièges photographiques). Le rejeu
des 1 006 images sur la carte en 384 px a donné exactement les chiffres TOSA (510 animaux retrouvés, 59 images
vides signalées) : c'est bien la quantification, pas le NPU. L'écrêtage KL n'y remédie pas, au contraire : en
384 px, 84,4 % en int8 contre 97,0 % en flottant (sur 524 images et non 586 : cette exécution n'a pas évalué le
même ensemble, je n'en ai pas cherché la raison ; un écart de 12,6 points suffit à écarter KL pour le détecteur).

**Seuil de confiance** (Q9). En 416 px et en int8, sur les pièges photographiques :

| Seuil | 0,15 | 0,20 | 0,23 | **0,25** | 0,30 | 0,35 | 0,40 |
|---|---|---|---|---|---|---|---|
| Animaux retrouvés | 81,5 % | 80,6 % | 79,9 % | **79,6 %** | 78,5 % | 76,8 % | 75,2 % |
| Images vides signalées | 33,7 % | 27,4 % | 25,2 % | **23,7 %** | 19,8 % | 16,7 % | 14,6 % |

À 0,30, 416 px signale autant d'images vides que 320 px à 0,25, et retrouve 2,9 points d'animaux de plus. Je
garde 0,25 (REQ-010) ; le choix dépend de ce que coûte une fausse alarme sur le terrain, à décider ensemble.

Le plafond de 64 candidats avant fusion (`kMaxCandidates`) n'a pas été mesuré en 416 px (3 549 ancres au lieu de
2 100) : la référence Python a le même plafond, la carte et le PC le partagent donc. [POSÉ] Les candidats sont
triés par score avant d'être coupés ; il faudrait plus de 64 ancres au-dessus du seuil pour en perdre une utile.

## 2. Classifieur à dix espèces : 79,7 → 83,8 % en int8

MobileNetV2-0.5 en 128 px, dix espèces (`alpes10`), 60 époques. « Val int8 » : graphe quantifié d'Aidge sur les
1 798 imagettes de validation, écrêtage KL ; c'est sur ce chiffre que la variante est choisie, le test ne sert qu'à
la fin.

| Variante | Test flottant | Val flottant | Val int8 (KL) |
|---|---|---|---|
| base, graine 0 | 84,5 % | 84,3 % | 81,4 % |
| distillation (graines 0 / 1 / 2) | 85,0 / 85,6 / 85,2 % | 84,5 / 84,5 / 84,7 % | 82,4 / 82,5 / 81,3 % |
| moyenne glissante (EMA 0,999) | 85,7 % | 84,2 % | 81,9 % |
| mixup 0,2 | 85,2 % | 83,7 % | 81,8 % |
| EMA + distillation | 84,9 % | 84,8 % | 81,4 % |
| **EMA + mixup + distillation** (graines 0 / 1 / 2) | 85,1 / 85,7 / 85,6 % | 84,5 / 85,1 / 85,3 % | **83,5 / 83,9 / 83,8 %** |

Professeur de la distillation : ConvNeXt-Tiny en 192 px (94,8 % en test), α 0,7, température 2.

- **La recette complète est la seule qui réduit nettement la perte à la quantification** : écart quadratique
  moyen entre logits flottants et int8 de 0,34 contre 0,39 à 0,52 pour les autres. Les trois graines donnent
  83,5 à 83,9 % : ce n'est pas un tirage heureux.
- **L'écrêtage compte autant que l'entraînement** (graine 0 de base, val int8) : MAX 75,8 %, MSE 79,8 %,
  AA 81,0 %, **KL 81,4 %**. Ce qui marche pour le classifieur ne marche pas pour le détecteur (§1).
- Écartés : la quantification par canal d'Aidge (`channel_wise=True`) échoue à l'export TOSA (forme du Mul) ;
  MobileNetV2-0.75 n'a pas de poids pré-entraînés dans timm ; MobileNetV2-1.0 ne tient pas dans le budget de
  MRAM du classifieur.

**Retenu : EMA + mixup + distillation, graine 0** (`alpes10_mobilenetv2_050_128_ema_mix_kd_g0`, export
`--clipping KL`). La graine 1 fait 0,45 point de mieux en validation, moins que l'incertitude (environ 0,9 point
sur 1 798 images) ; la graine 0 était déjà validée sur la carte. En test : **84,9 % en flottant, 83,8 % en int8**
(79,7 % pour la base exportée en MSE). Vela : 2,0 ms, 258 Kio de SRAM, 683 Kio de MRAM, tout sur le NPU.

| int8, test | blaireau | bouquetin | cerf | chamois | chevreuil | écureuil | lièvre | marmotte | renard | sanglier |
|---|---|---|---|---|---|---|---|---|---|---|
| sans miroir | 85,6 | 79,8 | 86,0 | 76,6 | 72,2 | 93,9 | 87,6 | 91,3 | 82,6 | 83,6 |
| avec miroir | 86,6 | 80,7 | 86,9 | 80,4 | 74,7 | 94,8 | 89,3 | 93,2 | 82,6 | 84,9 |

Chevreuil et chamois restent les plus faibles ; le chevreuil est surtout pris pour un cerf, le bouquetin pour un
chamois, le sanglier pour un blaireau.

## 3. L'imagette en miroir : +2,5 points de chaîne pour 4 ms par animal

Un animal vu de profil vers la gauche ou vers la droite est le même animal : classer l'imagette et son miroir,
puis additionner les deux sorties, corrige une partie des erreurs. Avec `-DPIPELINE_FLIP=ON`, le firmware garde la
demi-somme des codes int8 ((a + b) >> 1), qui tient dans la place prévue dans `g_chain` ; la référence est
`mountain.chain.codes_avec_miroir`.

| Chaîne complète, 586 images de test, dix espèces | sans miroir | avec miroir |
|---|---|---|
| 320 px | 76,6 % | 79,2 % |
| 416 px | 77,5 % | 79,9 % |

Le classifieur seul passe de 83,8 à 85,2 % en test (somme des codes ; la demi-somme du firmware ne diffère qu'en
cas d'égalité). Sur la carte, une imagette coûte 7,1 ms de classifieur au lieu de 2,9 ms, plus 4,7 ms de
recadrage : au plus 59 ms pour les cinq détections d'une image.

Piège rencontré : retourner sur place l'entrée du classifieur après le premier `Invoke()` donnait des codes faux.
TFLM réutilise la mémoire du tenseur d'entrée pour ses tenseurs intermédiaires ; l'imagette en miroir est donc
recodée depuis l'imagette RGB. L'essai au démarrage l'a montré tout de suite.

## 4. Vote sur plusieurs images et espèce « inconnue »

`cpp/vote` (référence `mountain.vote`, `make check-vote`) apparie les boîtes d'images successives en pistes et
cumule les codes du classifieur, avec un oubli de `VOTE_KEEP`/256 par image. Rejoué hors ligne sur les séquences
des pièges photographiques (`scripts/detector/eval_vote.py`), parmi les animaux retrouvés dont l'espèce est connue
du classifieur :

| | Animaux | Image seule | Vote, keep 128 | keep 192 | keep 224 |
|---|---|---|---|---|---|
| 384 px, 5 espèces (carte) | 75 | 88,0 % | 89,3 % | 89,3 % | 89,3 % |
| 416 px, 10 espèces, sans miroir | 151 | 66,2 % | 68,2 % | 68,9 % | 68,9 % |
| 416 px, 10 espèces, retenu (miroir) | 151 | 72,2 % | 77,5 % | 75,5 % | 75,5 % |

Les séquences de ce jeu sont courtes (quelques images) : le vote a peu de matière. Sur une caméra qui filme en
continu, il en aurait plus ; [POSÉ] à mesurer avec la vraie caméra.

Ces images infrarouges ou de nuit sont loin des photos d'iNaturalist du classifieur : 72 % d'espèces justes sur une
image seule, contre 86 % sur les images de test. Le lièvre (9 justes sur 20), le renard (12 sur 19) et le cerf
(36 sur 55, 12 fois pris pour un sanglier) sont les plus touchés.
Des images de pièges photographiques à l'entraînement seraient le prochain levier, sous réserve de licence.

**« Inconnu »** : le firmware n'écrit le nom que si l'écart moyen entre les deux premières espèces du vote atteint
`VOTE_MIN_MARGIN` codes, sinon « animal ? ». Sur le classifieur seul (test, int8) :

| Marge minimale (codes) | 0 | 4 | 8 | 12 | 16 | 24 | 32 |
|---|---|---|---|---|---|---|---|
| Imagettes nommées | 100 % | 96,6 % | 93,4 % | 89,9 % | 86,5 % | 79,3 % | 73,0 % |
| Noms justes | 83,8 % | 85,7 % | 87,1 % | 88,7 % | 90,0 % | 92,9 % | 94,8 % |

Sur les pièges photographiques, après le vote (keep 192), une marge de 8 nomme 81 % des animaux avec 82,9 % de noms
justes, au lieu de 75,5 % en les nommant tous ; 16 en nomme 68 % avec 89,2 % de justes. Je compile avec 8 : sur
les images de test, un nom faux sur huit au lieu d'un sur six, pour 7 % d'animaux sans nom. Ce réglage ne touche
que l'affichage, pas `g_chain`.

## 5. La chaîne sur la carte

Firmware : détecteur 416 px, classifieur retenu, miroir, vote, image d'essai. Essai au démarrage : sorties du
détecteur, décodage, cinq recadrages et codes du classifieur identiques à la référence.

| 586 images de test rejouées, dix espèces | 320 px | 416 px |
|---|---|---|
| Animal retrouvé | 89,6 % | 92,3 % |
| Espèce juste si retrouvé | 88,4 % | 86,5 % |
| Chaîne complète | 79,2 % | 79,9 % |
| Images où carte et référence diffèrent | 0 | 0 |
| Par imagette : recadrage, classifieur (miroir compris) | 4,7 ms, 7,1 ms | 4,9 ms, 7,1 ms |

En 416 px, les animaux supplémentaires que retrouve le détecteur sont plus difficiles à classer : l'espèce juste
si retrouvé baisse de 2 points, la chaîne gagne 0,7 point sur ces images. Le gain est plus net sur les pièges
photographiques (§1), où les animaux sont petits.

Le matin même, avec cinq espèces, la chaîne était à 73,6 % (288 images) ; les chiffres ne se comparent pas
directement (deux fois plus d'espèces, deux fois plus d'images).

## Ce que ça change pour le projet

- Configuration recommandée de la carte : détecteur 416 px, classifieur
  `alpes10_mobilenetv2_050_128_ema_mix_kd_g0` exporté en KL, `-DPIPELINE_FLIP=ON -DPIPELINE_VOTE=ON
  -DVOTE_MIN_MARGIN=8` ; commandes dans [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md) §4. Les options restent
  éteintes par défaut dans `cpp/pipeline_runner/CMakeLists.txt` : une image d'essai calculée sans miroir ne
  s'accorde pas avec un firmware qui en a un, et `selftest_chain.py` le signale.
- REQ-016 (top-1 ≥ 80 %) est tenu par le classifieur int8 seul sur les images de test (83,8 %, 85,2 % avec le
  miroir) ; pas sur les pièges photographiques (72 % sur une image seule, 75,5 % après le vote).
- Le temps n'est plus une contrainte forte : 8 images par seconde en 416 px, pour une cible de 1 (REQ-006).

## À vérifier

- La vraie caméra : toutes ces mesures passent par des images rejouées. Exposition, mise au point et bruit du
  capteur restent sans chiffre.
- Le vote sur des séquences longues (caméra filmant en continu).
- Le seuil de confiance en 416 px (Q9) et le plafond de 64 candidats.

## Reproduire

```sh
# dans l'image docker/aidge/, dépôts du porteur en tête du PYTHONPATH (voir docs/GUIDE_CARTE.md)
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_416_plancher8.onnx \
    --size 416 --dataset data/datasets/inat/faune --eval 600 --cls-range 16 --silu-table --rescale-maxpool
python scripts/classifier/train_mobilenetv2.py --especes alpes10 --size 128 --seed 0 --ema 0.999 --mixup 0.2 \
    --distiller alpes10_prof_convnext_tiny_192          # sur la machine à GPU, après le professeur
python scripts/npu/sdk_export_classifier.py --run models/classifier_mobilenetv2/<nom> --target hp \
    --clipping KL [--split val] [--flip]
python scripts/npu/sdk_eval_chain.py --detector exports/npu/<détecteur> --classifier exports/npu/<classifieur> \
    --dataset data/datasets/inat/faune --miroir --selftest-dir exports/npu/<essai>
python scripts/detector/eval_camera_traps.py --detector … --classifier … \
    --dataset data/datasets/camera_traps/missouri --conf 0.25 --miroir --out <résultat>
# hors de l'image, sans modèle
python scripts/detector/eval_vote.py --result <résultat>
# sur le poste relié à la carte, après le flash (opération à faire valider)
python scripts/board/selftest_chain.py --build build/<firmware> --selftest exports/npu/<essai> …
python scripts/board/replay_chain.py --build build/<firmware> --dataset data/datasets/inat/faune … \
    --reference <chaîne de sdk_eval_chain.py>
```
