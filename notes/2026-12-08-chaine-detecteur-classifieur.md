# Module crop et chaîne détecteur + classifieur : sur PC de bout en bout, puis sur la carte

- **Auteur** : LeslieY0919
- **Date** : 2026-12-08
- **État** :
  - [MESURÉ] sur PC : la chaîne en int8, les deux exports exécutés par le modèle de référence TOSA, sur
    288 images entières de l'ensemble de test. Ce ne sont pas des mesures sur la carte.
  - [MESURÉ] sur la carte (AppKit E7, cœur HP) : temps de chaque étape, arènes, et comparaison à l'hôte sur
    **une** image embarquée dans le firmware. La chaîne n'a pas été vue sur un animal devant la caméra.
  - [POSÉ] : les cibles et le seuil de confiance auxquels ces chiffres sont comparés (CLAUDE.md §2).
  - Les conclusions sont reportées dans [AGENTS.md](../AGENTS.md) et [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md).

## En bref

1. **Le module `crop` est écrit** (`cpp/crop/`, REQ-013) et donne les mêmes octets que sa référence Python, sur
   hôte comme sur la carte.
2. **Les deux modèles s'enchaînent sur la carte**, sur le cœur HP (`cpp/pipeline_runner/`) : 12,5 images par
   seconde sur une scène vide ; avec quatre animaux, 78 ms de calcul pour une cible de 1 000 ms (REQ-003).
3. **De bout en bout, la chaîne int8 donne la bonne espèce pour 71 à 72 % des images** de test. Le classifieur
   n'est pas en cause (86 à 88 % quand l'animal est retrouvé) : **le détecteur ne retrouve que 82 % des animaux**,
   et 72 % seulement des plus gros.
4. **Baisser le seuil de confiance de 0,25 à 0,23 fait passer le rappel de 82 à 90 %** et la chaîne de 72 à 78 %.
   La cause est la quantification des scores au pas de 32. C'est une proposition, à discuter (Q9).
5. **Dans la chaîne, 96 × 96 fait aussi bien que 128 × 128** pour le classifieur (72,2 % et 70,8 %, écart non
   significatif sur 288 images).
6. **Les sorties du NPU ne sont pas exactement celles du modèle de référence TOSA** pour le détecteur (2 à
   2,5 codes d'écart moyen sur les sorties de boîtes, sur une image). Question pour le porteur (Q8).

## Le module crop

Même schéma que le décodeur : du C++ pur partagé par le firmware et par un build hôte, une référence Python, un
script qui compare les deux.

- **Géométrie** : le carré de `mountain.preprocess.square_crop_box` (plus grand côté de la boîte, 10 % de marge
  de chaque bord, ramené dans l'image), celui du jeu de données et de l'entraînement, arrondi au pixel.
- **Rééchantillonnage** : bilinéaire, centres de pixels alignés, sans filtre anti-repliement, en arithmétique
  entière. L'entraînement tirait au hasard une réduction avec ou sans filtre : le classifieur a vu les deux.
- **Contrôle** : `make check-crop` exige le même carré et les mêmes octets que `mountain.crop` sur 992 boîtes
  tirées au hasard. Sept mutations volontaires du C++ sur huit sont détectées ; la huitième ne change aucun octet.
- La marge vient de `configs/classifier_mobilenetv2.yaml` et passe par `model_io.json` (`crop_margin`).

## La chaîne de bout en bout, sur PC

`scripts/npu/sdk_eval_chain.py` exécute les deux exports par le modèle de référence TOSA et les enchaîne par
`mountain.chain`, qui suit le firmware pas à pas. Les images sont 300 photos entières de l'ensemble de test (60
par espèce, `scripts/classifier/fetch_test_frames.py`), que le classifieur n'a jamais vues ; 12 sont écartées
parce que l'animal sort du carré central. La référence est la boîte du détecteur flottant à 640 px : un animal
est retrouvé si une détection « animal » la recouvre avec un IoU d'au moins 0,5.

Détecteur : MDv6-YOLOv10-c officiel en 320 × 320, plancher de 8, seuil 0,25. Sur 288 images :

| | Classifieur 96 × 96 | Classifieur 128 × 128 |
|---|---|---|
| Classifieur seul, image d'origine, boîte de référence | 85,8 % | 85,1 % |
| Classifieur seul, image vue par la carte (320 px), boîte de référence | 82,3 % | 83,3 % |
| Animal retrouvé par le détecteur int8 | 82,3 % | 82,3 % |
| Espèce juste, quand l'animal est retrouvé | 87,8 % | 86,1 % |
| **Chaîne complète** : animal retrouvé et espèce juste | **72,2 %** | **70,8 %** |

- Sur 288 images, l'intervalle de confiance à 95 % est d'environ ± 5 points : l'écart entre 96 et 128 n'est pas
  significatif.
- Passer de l'image d'origine à l'image de 320 px coûte 2 à 3,5 points au classifieur.
- La chaîne perd surtout au détecteur. Sur les 51 animaux non retrouvés, 45 n'ont aucune détection « animal ».

Par taille de l'animal dans l'image de 320 px (classifieur 96 × 96) :

| Plus grand côté | Images | Animal retrouvé | Chaîne complète |
|---|---|---|---|
| moins de 96 px | 53 | 92,5 % | 81,1 % |
| 96 à 192 px | 123 | 87,0 % | 72,4 % |
| 192 px et plus | 112 | 72,3 % | 67,9 % |

Ce sont les **gros** animaux qui manquent, pas les petits. Une piste : au pas de 32, la sortie de classes est
quantifiée avec un pas de 2,27 logits. Le code 3 y vaut un score de 0,233 et le code 4 un score de 0,746 : toute
ancre dont le score flottant est entre 0,09 et 0,49 reçoit le code 3, juste sous le seuil de 0,25.

**Avec un seuil de 0,23**, ce code 3 passe (`--conf 0.23`, classifieur 96 × 96). Aux deux autres pas, ce
changement ne touche presque rien : aucun code au pas de 16, un seul au pas de 8, ne tombe entre 0,23 et 0,25.

| | Seuil 0,25 | Seuil 0,23 |
|---|---|---|
| Animal retrouvé | 82,3 % | 89,6 % |
| Animal retrouvé, 192 px et plus | 72,3 % | 83,9 % |
| Chaîne complète | 72,2 % | 78,5 % |
| Détections « animal » par image | 1,01 | 1,13 |

Ce que cette mesure ne dit pas : le nombre de fausses alarmes sur des images **sans** animal. Le jeu de test n'en
contient pas, alors que c'est le cas le plus fréquent sur le terrain.

## Sur la carte

Firmware `cpp/pipeline_runner/`, cœur HP, détecteur ci-dessus et classifieur 128 × 128
(`equipe5_mobilenetv2_050_128_g2`), 2,94 Mo de MRAM avec l'image d'essai. Le SDK du porteur n'est pas modifié ;
le classifieur est ajouté comme second modèle, et les deux se partagent l'arène de 2 Mio.

| | Mesure |
|---|---|
| Images par seconde, scène sans animal | 12,5 (tour complet : 79 ms) |
| Détecteur | 43,3 ms |
| Décodage | 0,22 ms sans détection, 0,41 ms avec 4 détections |
| Recadrage, par imagette | 4,5 ms |
| Classifieur, par imagette | 2,9 ms |
| Arènes occupées | détecteur 824 272 octets, classifieur 264 592 octets |

- Les temps de recadrage et de classification viennent de l'image d'essai, lue en MRAM : devant la caméra, la
  scène ne contenait pas d'animal.
- Le recadrage coûte plus que le classifieur. Il est fait de multiplications par pixel sur le M55 ; l'optimiser
  n'a de sens que s'il pèse dans la cadence, ce qui n'est pas le cas aujourd'hui.

**L'essai au démarrage.** Le firmware applique la chaîne à une image embarquée (une photo de blaireaux de
l'ensemble de test, CC BY, Ewan Shilland) et garde ses résultats intermédiaires ;
`scripts/board/selftest_chain.py` les relit par la J-Link et les compare à l'hôte, étape par étape :

| Étape | Résultat |
|---|---|
| Décodeur C++ sur le M55 | redonne les 4 détections de la référence Python appliquée aux sorties de la carte |
| Recadrage C++ sur le M55 | mêmes carrés et mêmes octets que la référence Python, pour les 4 imagettes |
| Classifieur sur le NPU | codes identiques à ceux du modèle de référence TOSA quand l'imagette est la même (2 sur 4) |
| Détecteur sur le NPU | **différent** du modèle de référence TOSA, voir ci-dessous |

Sorties du détecteur, carte contre modèle de référence TOSA, sur cette image :

| Sortie | Codes différents | Écart moyen | Écart de plus de 16 codes |
|---|---|---|---|
| boîtes, pas de 8 | 65 % | 2,0 codes | 0,7 % |
| boîtes, pas de 16 | 72 % | 2,6 codes | 1,6 % |
| boîtes, pas de 32 | 76 % | 2,5 codes | 1,0 % |
| classes, les trois pas | moins de 1 % | 0,03 code au plus | 0 |

- L'écart n'a pas de biais (moyenne signée nulle). À titre de comparaison, le contrôle de l'export entre Aidge
  et TOSA donne 0,6 code d'écart moyen sur ces mêmes sorties, pour son image de contrôle.
- Effet sur le résultat : les trois détections bien notées sont les mêmes, à 0,3 px près. Les détections proches
  du seuil changent : quatre sur la carte, cinq pour la référence. Une imagette décalée d'un pixel donne la même
  espèce avec des logits différents (46 au lieu de 62 pour le blaireau).
- Je n'ai pas cherché la cause.

## Ce que ça change pour le projet

- **La chaîne complète existe**, de la caméra au nom de l'espèce, sur un seul cœur. Il reste la répartition
  HP + HE (Q4), que le SDK ne fait pas.
- **Le maillon faible est le rappel du détecteur quantifié**, pas le classifieur ni la résolution des imagettes.
  REQ-017 (rappel d'au moins 70 %) est tenue sur ce jeu, mais la chaîne plafonne à cause de lui.
- **REQ-106** : dans la chaîne, rien ne justifie 128 × 128 plutôt que 96 × 96, qui demande moins de SRAM
  (146 Kio pour 258) et un recadrage plus court.
- **Les rappels mesurés sur PC sont des approximations** de ce que fait le NPU, tant que l'écart avec le modèle
  de référence n'est pas expliqué.

## À vérifier

- Présenter des animaux à la caméra et lire les espèces sur l'écran : la chaîne n'a tourné que sur l'image
  d'essai. L'orientation de l'image de la caméra reste à contrôler (elle semblait tournée d'un quart de tour).
- Mesurer les fausses alarmes sur des images sans animal avant de toucher au seuil (Q9).
- Refaire la comparaison carte contre référence sur plusieurs images, pour chiffrer l'écart du NPU en rappel.
- Reprise après une erreur d'inférence (REQ-035) : le firmware s'arrête, comme les exemples du SDK.
- Flasher le firmware avec le classifieur 96 × 96, si l'équipe le retient.

## Reproduire

Sur la machine avec GPU, puis dans l'image `docker/aidge/` (dépôts du porteur en tête du `PYTHONPATH`) :

```sh
python scripts/classifier/fetch_test_frames.py --per-class 60
python scripts/npu/sdk_export_classifier.py --run equipe5_mobilenetv2_050_128_g2 --target hp --verify
D=exports/npu/sdk_MDV6-yolov10-c_brut_320_plancher8_hp_eval
C=exports/npu/sdk_equipe5_mobilenetv2_050_128_g2_hp
python scripts/npu/sdk_eval_chain.py --detector $D --classifier $C --dataset data/datasets/inat/faune \
    --selftest-dir exports/npu/selftest_equipe5_128        # résultat dans $C/chain.json ; --conf 0.23 pour le seuil
```

Sur la machine reliée à la carte : compilation et flash dans [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md) §4 et
§5 (le flash est une opération à faire valider), puis :

```sh
make check-crop check-decoder
python scripts/board/selftest_chain.py --build build/pipeline_runner_hp --selftest exports/npu/selftest_equipe5_128 \
    --detector $D --classifier $C --samples 10
```
