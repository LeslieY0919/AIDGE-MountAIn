# Classifieur MobileNetV2 et MegaDetector officiel : entraînement, quantification, première mesure sur la carte

- **Auteur** : LeslieY0919
- **Date** : 2026-12-08
- **État** :
  - [MESURÉ] sur PC : précisions sur un jeu de test tiré d'iNaturalist, estimations de Vela (temps, SRAM, MRAM).
    Ce ne sont pas des mesures sur la carte.
  - [MESURÉ] sur la carte (AppKit E7, cœur HP) : cadence, temps NPU et arène du classifieur, lus par la J-Link.
    La justesse sur de vrais animaux devant la caméra n'a **pas** été mesurée.
  - [POSÉ] : les budgets et les cibles auxquels ces chiffres sont comparés (CLAUDE.md §2).
  - Les conclusions sont reportées dans [AGENTS.md](../AGENTS.md) et [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md).

## En bref

1. **Un MobileNetV2-0.5 à 5 espèces est entraîné et tient dans les budgets du cœur HE.** En int8, il atteint
   85,6 % de top-1 en 96 × 96 et 86,6 % en 128 × 128 sur 1 054 imagettes de test, pour une cible de 80 %
   (REQ-016). Vela l'estime à 3,8 ms ou 6,1 ms sur le HE, 0,65 Mio de MRAM, 146 ou 258 Kio de SRAM.
2. **Il tourne sur la carte**, sur le cœur HP, avec le firmware de l'exemple du SDK : 24,9 images par seconde,
   2 ms de NPU, 258 Kio d'arène occupée.
3. **Le MegaDetector officiel (MDv6-YOLOv10-c, non réentraîné) passe entièrement sur le NPU en 320 × 320** :
   52 ms sur le HP, 0,79 Mio de SRAM, 1,61 Mio de MRAM d'après Vela.
4. **La quantification du détecteur coûte trop** : 10,5 points de rappel, ramenés à 6,8 par un plancher sur les
   logits de classe, alors qu'on en vise 5 au plus (REQ-018). La cause est identifiée ; c'est une question pour
   le porteur (Q8).
5. **Une variante à 10 espèces de montagne** (chamois, bouquetin, marmotte, cerf, lièvre en plus) atteint
   84,7 % en flottant en 128 × 128, mais 79,7 % en int8, juste sous la cible. C'est une proposition, pas une
   décision.

## Le jeu d'images

`scripts/classifier/build_dataset_inat.py`, réglages dans `configs/classifier_mobilenetv2.yaml`.

- **Source** : iNaturalist, observations de niveau « recherche », licences CC0, CC BY et CC BY-SA uniquement
  (10 352 CC BY, 2 496 CC0, 855 CC BY-SA). L'auteur, la licence et l'adresse de chaque image sont dans
  `sources.csv`.
- **Imagettes** : le MegaDetector officiel, en 640 sur PC, localise l'animal ; on garde la boîte la plus sûre
  (score ≥ 0,40, côté ≥ 48 px), mise au carré avec une marge. 4 490 photos sont écartées faute d'animal détecté,
  4 120 parce qu'il est trop petit.
- **Découpage par observateur** : un même observateur n'apparaît que dans un seul des trois ensembles (0 en
  commun). Les photos d'une même sortie ne se retrouvent donc pas à la fois à l'entraînement et au test.
- **Effectifs**, 5 espèces de l'équipe : 5 738 imagettes d'entraînement, 1 102 de validation, 1 054 de test. Avec
  les 10 espèces : 10 044, 1 798 et 1 861. Le blaireau est l'espèce la moins fournie (467 à l'entraînement).
- Les observations annotées « mort » ou « trace » sont écartées. Il en reste qui ne sont pas annotées (crânes,
  empreintes, animal tenu en main) : vues sur la planche de contrôle, **non comptées**.

Deux limites à garder en tête :

- ce sont des photos de naturalistes, de jour, souvent de près. Une caméra autonome donne des images de nuit, en
  infrarouge, floues, de loin. Les chiffres ci-dessous ne valent que pour ce jeu ;
- il n'y a pas de classe « autre » : devant un chien ou un chamois, le modèle à 5 espèces répond l'une des cinq.

## Entraînement

`scripts/classifier/train_mobilenetv2.py`, modèle dans `src/mountain/mobilenetv2.py`.

- MobileNetV2 de largeur 0,5 (`timm`, pré-entraîné sur ImageNet), **avec des ReLU à la place des ReLU6** : la
  quantification d'Aidge refuse l'opérateur `Clip`.
- La normalisation ImageNet est repliée dans la première convolution avant l'entraînement : le modèle prend une
  image dans [0, 1], comme le veut le SDK (Q6), et l'ONNX n'a que Conv, Relu, Add et GlobalAveragePool.
- L'entraînement imite la carte : boîte et marge tirées au hasard, réduction avec ou sans filtre, images floues
  ou en niveaux de gris de temps en temps, entrée arrondie sur 7 bits.
- Le modèle retenu est celui de la meilleure époque sur la validation ; le test n'est lu qu'une fois.
- 6 à 10 minutes par entraînement sur un GPU portable (RTX 5070 Ti).

Top-1 en flottant sur le test, trois graines par taille :

| Entrée | Graine 0 | Graine 1 | Graine 2 | Moyenne |
|---|---|---|---|---|
| 96 × 96 | 87,2 % | 87,0 % | 86,9 % | 87,0 % |
| 128 × 128 | 89,1 % | 89,9 % | 89,1 % | 89,4 % |

L'écart entre graines est de moins d'un point ; l'écart entre tailles, de 2,4 points.

## Quantification et NPU

`scripts/npu/sdk_export_classifier.py` : PTQ d'Aidge sur 200 imagettes d'entraînement (40 par espèce), puis fork
`aidge_tosa` et Vela. Le top-1 int8 est celui du graphe quantifié par Aidge, avec l'entrée que la carte envoie.
Le top-1 flottant est recalculé par Aidge sur le même ONNX : il s'écarte de quelques dixièmes de point du tableau
précédent, calculé par PyTorch.

| Modèle | Top-1 flottant | Top-1 int8 | Accord | HE (Vela) | SRAM | MRAM |
|---|---|---|---|---|---|---|
| 96 × 96, graine 0 | 86,9 % | 85,6 % | 91,6 % | 3,83 ms | 146,0 Kio | 663,8 Kio |
| 96 × 96, graine 2 | 86,6 % | 85,6 % | 91,8 % | 3,83 ms | 146,0 Kio | 664,9 Kio |
| 128 × 128, graine 2 | 89,1 % | 86,6 % | 90,6 % | 6,10 ms | 258,0 Kio | 659,4 Kio |

- Les trois modèles passent entièrement sur le NPU (un seul opérateur Ethos-U dans le `.tflite`) et tiennent dans
  les budgets [POSÉ] du classifieur : 1 Mo de MRAM (REQ-105), 512 Ko d'arène (REQ-103).
- Sur le HP, le modèle en 128 × 128 est estimé à 1,99 ms.
- **La quantification coûte 1,0 à 1,3 point en 96 et 2,5 points en 128.** En 128, c'est le blaireau qui paie :
  89,7 % en flottant, 71,1 % en int8.
- Changer la méthode d'écrêtage ne règle rien, en 128 : MSE 86,6 %, MAX 86,3 %, AA 87,2 %, KL 82,2 %. Avec
  500 images de calibration au lieu de 200 (MSE) : 87,0 %. Sur 1 054 images, un écart de 1 point n'est pas
  significatif ; seul KL est nettement moins bon.
- En int8, passer de 96 à 128 rapporte donc environ 1 point, pour 1,6 fois le temps NPU et 1,8 fois la SRAM.
  **REQ-106 (imagette de 96 × 96) reste à trancher par l'équipe** ; les deux tailles tiennent.

## Sur la carte

Le firmware est l'exemple `mobilenetv2` du SDK, non modifié, compilé par `cpp/classifier_runner/` avec le modèle
en 128 × 128 (graine 2) exporté pour le HP. Ce projet garde le domaine de débogage sous tension, ce qui permet de
lire les mesures du firmware par la J-Link sans déplacer les cavaliers J15
([GUIDE_CARTE.md](../docs/GUIDE_CARTE.md) §6).

| | Sur la carte | Estimation de Vela |
|---|---|---|
| Images par seconde | 24,9 | – |
| Attente de la caméra | 28 ms | – |
| NPU | 2 ms (entier tronqué) | 1,99 ms |
| Affichage | 6 ms | – |
| Arène TFLM occupée | 264 592 octets | 258,0 Kio |

- Pour ce petit modèle, l'estimation de Vela et la mesure concordent, à la milliseconde près. La règle « la carte
  vaut 2 fois Vela » d'AGENTS.md ne se vérifie pas ici ; à refaire sur le détecteur.
- La cadence est limitée par la caméra, pas par le NPU.
- Le binaire pèse 0,85 Mo, contre 2,7 Mo pour la démonstration à 398 classes qu'il remplace sur la carte.
- **Non fait** : présenter des photos d'animaux à la caméra et relever les réponses. Le cœur HE n'a pas été
  flashé : ses chiffres sont ceux de Vela.

## Le MegaDetector officiel sur le NPU

`make detector-onnx-npu`, puis `scripts/npu/sdk_eval_detector.py`. Les poids sont ceux que publie
PyTorch-Wildlife (empreinte contrôlée, `configs/detector.yaml`) ; rien n'est réentraîné.

- **Il passe** : en 320 × 320, tout est sur le NPU, pour 52 ms sur le HP, 804 Kio de SRAM et 1 645 Kio de
  MRAM d'après Vela. C'est dans les budgets [POSÉ] (2,5 Mo d'arène, 3 Mo de MRAM) et proche des chiffres du
  YOLOv10n qui servait jusqu'ici de remplaçant (54,3 ms, 0,79 Mio, 1,62 Mio).
- **Mesure du rappel** : sur 296 images entières du jeu, hors calibration, vues comme sur la carte (carré central
  réduit à 320). La référence est la boîte du modèle officiel en flottant à 640. Une image est « retrouvée » si
  le modèle testé donne une boîte de score ≥ 0,25 dont l'IoU avec la référence dépasse 0,5. Ce n'est pas un
  rappel sur des annotations humaines.

| Modèle en 320 × 320 | Rappel |
|---|---|
| flottant | 93,2 % |
| int8 | 82,8 % |
| int8, plancher de 8 sur les logits de classe | 86,5 % |

- **Cause de la perte.** Aidge règle la plage int8 d'une sortie sur les valeurs de la convolution. Or les logits
  de classe des ancres de fond descendent jusqu'à −312, alors que le maximum observé est de +2,7 : le pas de
  quantification atteint 1,5 à 2,6 logits, et les scores proches du seuil s'écrasent.
- **Le plancher** (`--cls-floor 8` de `export_onnx_npu.py`) ajoute 8 au biais de la dernière convolution de classe
  et la fait suivre d'un ReLU, que le NPU fusionne : les logits sous −8 (score < 0,03 %) sont ramenés à −8. Les
  poids ne changent pas ; le décodeur retranche 8.
- **Piège du SDK.** Il ajuste l'échelle de chaque sortie sur une seule image. Si aucune ancre n'y dépasse le
  plancher sur une échelle, l'ajustement donne 0 et cette sortie est perdue. `sdk_eval_detector.py` refait
  l'ajustement sur 16 images et réécrit `model_io.json`.
- Sans plancher, le code int8 le plus élevé des sorties de classe vaut 0 ou 1 : les scores ne prennent plus que
  quelques valeurs (0,13, 0,50 ou 0,87 sur l'échelle de pas 16), et le score moyen des animaux retrouvés tombe de
  0,81 à 0,54. Avec le plancher, il remonte à 0,77.
- Il reste 6,8 points d'écart avec le flottant. Sur deux des trois échelles (pas de 16 et de 32), le code le plus
  élevé ne dépasse toujours pas 5 : la plage reste mal employée.
- Changer l'écrêtage (MAX au lieu de MSE) ne change rien de significatif : 82,4 % sans plancher et 85,5 % avec,
  sur un premier tirage de 193 images.
- Les animaux de moins de 48 px de côté sont trop peu nombreux dans ce jeu (17 images) pour conclure sur REQ-033.

## Dix espèces de montagne

Même script, liste `alpes10` de la configuration : blaireau, bouquetin, cerf, chamois, chevreuil, écureuil,
lièvre, marmotte, renard, sanglier. Une graine, 1 861 imagettes de test.

| Entrée | Top-1 flottant | Top-1 int8 | HE (Vela) | SRAM | MRAM |
|---|---|---|---|---|---|
| 96 × 96 | 80,6 % | 76,6 % | 3,84 ms | 146,0 Kio | 673,8 Kio |
| 128 × 128 | 84,7 % | 79,7 % | 6,11 ms | 258,0 Kio | 668,6 Kio |

**La quantification coûte ici 4 à 5 points**, deux fois plus qu'avec 5 espèces : l'int8 passe juste sous la cible
de 80 % en 128, et nettement en 96. En 128, le chevreuil tombe de 75,5 % à 64,1 %. Avec dix espèces, la taille
d'entrée compte davantage : 4 points d'écart en flottant entre 96 et 128.

Les confusions du modèle flottant se concentrent sur cerf et chevreuil (26 et 24 images dans chaque sens, en
128) et sur bouquetin pris pour chamois (14). `configs/classes.json` n'est pas modifié : la liste de l'équipe
reste à 5 espèces.

## Ce que ça change pour le projet

- **Q3 a une réponse** : le classifieur MobileNetV2 existe, il est dans les budgets et il tourne sur la carte.
- **Q2** : le détecteur officiel est mesuré par Vela ; plus besoin des poids de l'équipe pour cela.
- **Chemin critique** : le décodeur YOLOv10 en C++ pour le firmware, puis la mémoire partagée HP → HE. Le
  classifieur n'est plus un point bloquant.
- **REQ-018** n'est pas tenue par le détecteur en l'état (perte de rappel au-dessus de 5 points).

**Complément, le même jour.** Le décodeur YOLOv10 est écrit en C++ (`cpp/yolov10_decode/`) et comparé sur hôte à
la référence Python : 146 contrôles sur 146, dont les sorties int8 du modèle quantifié sur 12 images
(`make check-decoder`). Sur ces 12 images, la fusion des boîtes (REQ-011) n'en écarte aucune : la branche
one-to-one reste sans doublon en int8. Le firmware `cpp/detector_runner/` tourne sur le cœur HP :

- [MESURÉ] 12,5 images par seconde, NPU 43 ms (Vela : 52,2 ms), décodage 0,22 ms sur une image sans détection,
  arène occupée 824 272 octets (Vela : 804,2 Kio) ;
- la scène était vide : **aucune détection n'a été observée sur la carte**. Le temps de décodage avec des
  détections et la justesse des boîtes y restent à relever ;
- le chemin critique devient le recadrage de l'imagette (module `crop`), puis l'enchaînement des deux modèles.

— LeslieY0919, 2026-12-08

## À vérifier

- Présenter des animaux à la caméra (photos sur un écran) et relever les réponses de la carte.
- Mesurer le classifieur sur des images de caméras autonomes sous licence libre ; aucun jeu de ce type n'est
  encore dans le dépôt.
- Compter le bruit restant dans le jeu (crânes, traces), au moins sur le test.
- Flasher et mesurer le cœur HE (opération à faire valider).
- Détecteur : demander au porteur comment borner la plage des sorties de classe (Q8) ; essayer une quantification
  par canal ou une plage imposée ; mesurer le rappel sur des annotations humaines.
- Réduire `ACTIVATION_BUF_SZ` du classifieur : 2 Mio réservés pour 258 Kio occupés.

## Reproduire

Machine avec GPU, extra `train` de `pyproject.toml` (les caches restent dans le dépôt) :

```sh
. scripts/classifier/env_gpu.sh
make detector-onnx-npu                                   # models/detector/MDV6-yolov10-c_brut_320.onnx
python scripts/detector/export_onnx_npu.py --cls-floor 8 # ..._brut_320_plancher8.onnx
make dataset-inat                                        # 5 espèces ; --especes alpes10 pour les dix
python scripts/classifier/train_mobilenetv2.py --size 128 --seed 2
```

Image Aidge, dépôts du porteur en tête du `PYTHONPATH` (commande complète dans
[la note sur l'export](2026-11-17-aidge-vers-npu.md), « Reproduire »), avec `OMP_NUM_THREADS=4` :

```sh
python scripts/npu/sdk_export_classifier.py --run equipe5_mobilenetv2_050_128_g2 --target hp --verify
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_320_plancher8.onnx \
    --size 320 --dataset data/datasets/inat/faune --eval 300
```

La quantification d'Aidge s'arrête parfois sur une erreur de segmentation : relancer.

Firmware, flash (opération à faire valider) et lecture des mesures : [GUIDE_CARTE.md](../docs/GUIDE_CARTE.md)
§3 à §6, avec `cpp/classifier_runner/`.
