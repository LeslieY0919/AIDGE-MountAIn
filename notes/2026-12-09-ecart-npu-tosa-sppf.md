# Écart entre le NPU et le modèle de référence TOSA : un changement d'échelle perdu dans le SPPF

- **Auteur** : LeslieY0919
- **Date** : 2026-12-09
- **État** :
  - [MESURÉ] sur la carte (AppKit E7, cœur HP) : sorties du détecteur et tenseurs internes relus par la J-Link et
    comparés au modèle de référence TOSA ; temps du détecteur ; chaîne rejouée sur 288 images de test.
  - [MESURÉ] sur PC : identité des sorties TOSA avant et après chaque réécriture ; estimations de Vela ; rappel du
    détecteur flottant avec la réduction d'image du pilote de caméra.
  - [POSÉ] : l'explication du défaut dans Vela. On observe qu'un changement d'échelle n'est pas exécuté, on sait
    dans quelles conditions et comment l'éviter ; l'endroit du code de Vela qui le perd n'a pas été trouvé.
  - Corrige [la note du 2026-12-08](2026-12-08-detecteur-int8-sur-le-npu.md), §3 : l'écart ne venait pas des SiLU.
    Conclusions reportées dans [AGENTS.md](../AGENTS.md) et [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md).

## En bref

1. **Le NPU calcule maintenant exactement ce que calcule le modèle de référence TOSA** : sur l'image d'essai, les
   six sorties du détecteur sont identiques au code près (65 à 75 % des codes des sorties de boîtes différaient).
2. **La cause était un seul opérateur** : dans le SPPF du détecteur (couche 9), le changement d'échelle (RESCALE
   int8 → int8) placé derrière le dernier max-pool n'était pas exécuté par le NPU. Vela 5.1.0 le perd quand ce
   max-pool n'a pas d'autre consommateur.
3. **Le remède ne change aucun code calculé** : le changement d'échelle est déplacé avant les max-pools
   (`scripts/npu/rescale_maxpool.py`). Un changement d'échelle est croissant, il commute avec un maximum.
4. **Sur la carte, le rappel passe de 82,6 % à 86,8 %** et la chaîne complète de 71,2 % à 73,6 % (288 images
   de test, classifieur 5 espèces en 128 × 128) : exactement les chiffres du modèle de référence TOSA, image
   par image.
5. **Le détecteur prend 31,2 ms au lieu de 43,3 ms** : chaque SiLU quantifié est exporté en une seule table au
   lieu de quatre opérateurs (`scripts/npu/silu_table.py`), sans changer un code non plus.
6. **La réduction d'image du pilote de caméra ne coûte rien au détecteur** (mesuré sur PC, en flottant) : pas
   besoin de filtre anti-repliement dans le firmware.

## 1. Les SiLU en une table : plus rapide, mais l'écart reste

La note précédente attribuait l'écart aux SiLU : un détecteur de diagnostic où ils étaient remplacés par des
ReLU ne s'écartait presque plus. D'où l'essai : exporter chaque SiLU quantifié en un seul opérateur.

Dans le graphe quantifié d'Aidge, un SiLU part du tenseur int8 X sorti de la convolution et devient quatre
opérateurs TOSA : un RESCALE de X, une TABLE (la sigmoïde), un MUL des deux, un RESCALE du produit. Les quatre
ne dépendent que du code de X : c'est une fonction de 256 valeurs. `scripts/npu/silu_table.py` fusionne ces
quatre nœuds (69 des 70 MUL du détecteur) et exporte un seul TABLE, dont les 256 valeurs sont calculées en
entiers comme le fait TOSA. Rien n'est modifié dans les dépôts du porteur : le module enveloppe la passe du fork
qui abaisse les sigmoïdes.

| Détecteur 320 × 320, cœur HP | quatre opérateurs | une table |
|---|---|---|
| sorties du modèle de référence TOSA | — | identiques (844 200 codes comparés, 0 différent) |
| temps estimé par Vela | 52,2 ms | 31,3 ms |
| SRAM estimée par Vela | 804 Kio | 705 Kio |
| temps mesuré sur la carte | 43,3 ms | **31,2 ms** |
| arène TFLM occupée sur la carte | 824 272 octets | 722 592 octets |
| codes des sorties de boîtes qui diffèrent de TOSA, sur la carte | 64 à 75 % | 64 à 75 % : **inchangé** |

Le rejeu des 288 images de test donne les mêmes chiffres qu'avant (82,6 % d'animaux retrouvés, 71,2 % pour la
chaîne). Les SiLU étaient donc calculés juste par le NPU : l'écart venait d'ailleurs, et ne se montrait que dans
un réseau à SiLU.

## 2. Chercher couche par couche : les sondes

Pour savoir où l'écart naît, il faut comparer des tenseurs internes. Trois pièces, toutes dans le dépôt :

- `sdk_eval_detector.py --taps <tenseurs ONNX>` ajoute ces tenseurs aux sorties du modèle (chacun derrière un
  max-pool de noyau 1, qui recopie les codes : Aidge ne garde pour sorties que les tenseurs que rien ne
  consomme), et `--probe-image` fait calculer toutes les sorties par le modèle de référence TOSA sur l'image
  d'essai. Les six sorties du détecteur ne changent pas d'un code.
- `cpp/pipeline_runner` compilé avec `-DPIPELINE_PROBE=ON` s'arrête après l'essai au démarrage et laisse toutes
  les sorties dans l'arène, décrites par `g_probe`.
- `scripts/board/probe_npu.py` les relit par la J-Link et les compare une à une.

Premier firmware, sept sondes :

| Tenseur | Forme | Codes qui diffèrent |
|---|---|---|
| sortie de la couche 0 (après SiLU) | 160 × 160 × 16 | 0 % |
| sortie de la couche 1 | 80 × 80 × 32 | 0 % |
| concaténation de la couche 4 | 40 × 40 × 128 | 0 % |
| concaténation de la couche 6 | 20 × 20 × 256 | 0 % |
| concaténation de la couche 8 | 10 × 10 × 384 | 0 % |
| **concaténation de la couche 9 (SPPF)** | 10 × 10 × 512 | **25 %**, écart moyen +4,7 |
| concaténation de la couche 10 (attention) | 10 × 10 × 256 | 87 %, écart moyen 7,0 |

Toute la colonne vertébrale est exacte. L'écart naît dans la couche 9, et pas n'importe où : les 25 % sont
exactement le dernier quart des canaux, différent partout (100 % des codes), toujours vers le haut.

## 3. Ce que le NPU ne fait pas

Le SPPF concatène son entrée et trois max-pools 5 × 5 en cascade. Dans notre ONNX, chaque 5 × 5 est écrit en deux
max-pools (1 × 5 puis 5 × 1). Après quantification, chaque branche passe par un Quantizer (RESCALE int8 → int8)
qui l'amène à l'échelle de la concaténation :

```
x ──────────────────────────────── Quantizer ─┐
x ─ MaxPool ─ MaxPool ─┬────────── Quantizer ─┤
                       └ MaxPool ─ MaxPool ─┬─ Quantizer ─┤ Concat
                                            └ MaxPool ─ MaxPool ─ Quantizer ─┘   <- celui-ci
```

Sur le dernier quart des canaux, les codes de la carte valent ceux de la référence multipliés par 1,39, saturés
à 127 pour 152 d'entre eux ; et `arrondi(code de la carte × 0,721)` redonne le code de la référence à 1 près,
partout. La carte a donc tout calculé juste, **sauf le dernier Quantizer, qu'elle n'a pas appliqué**.

Ce qui distingue cette branche des deux autres : son max-pool n'a qu'un consommateur, le Quantizer. Dans les
autres, le max-pool alimente aussi le max-pool suivant. Pour le vérifier, un second firmware pose une sonde sur
la sortie de ce dernier max-pool, ce qui lui donne un second consommateur : **les neuf sorties sont alors
identiques à la référence**, y compris les six sorties du détecteur.

Le défaut est donc dans la compilation par Vela 5.1.0 (le fichier TOSA est juste, le modèle de référence le
prouve) : un RESCALE int8 → int8 dont l'entrée vient d'un max-pool sans autre consommateur disparaît du flux de
commandes du NPU. [POSÉ] Vela transforme ces RESCALE en AvgPool « sans effet » à échelle explicite
(`tosa_graph_optimiser.rewrite_rescale`) ; nous n'avons pas trouvé la passe qui supprime celui-ci.

[POSÉ] Pourquoi les détecteurs de diagnostic à ReLU s'écartaient si peu : sans valeurs négatives, les plages
des branches du SPPF seraient presque les mêmes, et le changement d'échelle perdu proche de 1. Non vérifié.

## 4. Le remède : passer le changement d'échelle devant les max-pools

Un Quantizer int8 → int8 multiplie par une échelle positive, arrondit et sature : c'est une fonction croissante,
et une fonction croissante commute avec un maximum. `scripts/npu/rescale_maxpool.py` déplace donc le Quantizer
avant la suite de max-pools qu'il terminait, jusqu'à un tenseur qui a un autre consommateur :

```
… ─ MaxPool ─┬─ MaxPool ─ MaxPool ─ Quantizer ─ Concat        avant
             └─ …
… ─ MaxPool ─┬─ Quantizer ─ MaxPool ─ MaxPool ─ Concat        après : mêmes codes
             └─ …
```

Comme `silu_table.py`, le module ne touche pas aux dépôts du porteur (il enveloppe la quantification du SDK) et
s'active par une option : `sdk_eval_detector.py --silu-table --rescale-maxpool`.

Contrôles :

- `scripts/npu/check_reecritures_tosa.py` exporte deux fois un petit réseau (trois SiLU, une addition, un SPPF),
  sans puis avec les deux réécritures, et compare les sorties du modèle de référence TOSA : 0 code différent
  sur 8 192, 3 SiLU fusionnés, 1 Quantizer déplacé.
- Sur le détecteur : mêmes échelles de sortie, et sur la carte (`build/pipeline_runner_v3_hp`), essai au
  démarrage :

| Sortie | Codes qui diffèrent de TOSA, avant | Après |
|---|---|---|
| boîtes, pas de 8 (40 × 40 × 64) | 64,5 %, écart moyen 2,28 | **0 %** |
| boîtes, pas de 16 (20 × 20 × 64) | 75,1 %, écart moyen 4,12 | **0 %** |
| boîtes, pas de 32 (10 × 10 × 64) | 72,6 %, écart moyen 2,30 | **0 %** |
| classes, trois échelles | 0 à 3,3 % | **0 %** |

Détections, carrés de recadrage, imagettes et codes du classifieur sont identiques à ceux de l'hôte. Le temps du
détecteur ne bouge pas (31,2 ms), l'arène non plus (722 592 octets).

## 5. Ce que ça donne sur les images de test

Chaîne rejouée sur la carte (`scripts/board/replay_chain.py`), 288 images de test d'iNaturalist, seuil 0,25,
classifieur 5 espèces en 128 × 128 :

| | Animal retrouvé | Chaîne complète |
|---|---|---|
| carte, avant (2026-12-08) | 82,6 % | 71,2 % |
| **carte, après** | **86,8 %** | **73,6 %** |
| modèle de référence TOSA, sur PC | 86,8 % | 73,6 % |

La carte et la référence s'accordent sur les 288 images : même nombre de détections partout, les mêmes 250
animaux retrouvés, la même espèce pour chacun. Avant, 19 animaux n'étaient retrouvés que par la référence et 7
que par la carte. Parmi les animaux retrouvés, 84,8 % reçoivent la bonne espèce : c'est maintenant le
classifieur, et les 38 animaux que le détecteur manque en 320 × 320, qui bornent la chaîne.

## 6. La réduction d'image du pilote de caméra

Toutes nos mesures réduisent l'image avec Pillow, qui filtre. Le pilote de caméra du SDK, lui, découpe le carré
central 720 × 720 du capteur (RGB565) et le réduit en bilinéaire sans filtre anti-repliement
(`resize_image_RGB565`). `mountain.preprocess.camera_resize` reprend ce calcul en entiers (contrôlé contre une
transcription pixel par pixel du C, `tests/test_reference_carte.py`), et `eval_camera_traps.py --camera` s'en
sert. Détecteur flottant, 685 animaux annotés à la main, seuil 0,25 :

| Entrée | Réduction de Pillow | Réduction du pilote |
|---|---|---|
| 320 × 320 | 76,5 % | 76,5 % |
| 384 × 384 | 79,4 % | 79,9 % |
| 416 × 416 | 80,3 % | 80,3 % |

Aucune perte mesurable : de 720 à 320, le rapport n'est que de 2,25, et l'interpolation part d'un demi-pixel, ce
qui moyenne déjà presque toutes les sources. Reste [POSÉ] tant que la caméra elle-même n'est pas mesurée :
exposition, mise au point, et le passage en RGB565 que fait le capteur (ici supposé par troncature).

## Ce que ça change pour le projet

- Les rappels mesurés sur PC par le modèle de référence TOSA valent de nouveau pour la carte. La réserve « les
  rappels calculés sur PC sont optimistes de 3 à 5 points » de la note précédente tombe, **à condition d'exporter
  le détecteur avec `--rescale-maxpool`** et de vérifier l'essai au démarrage (« identiques au code près »).
- 12 ms de gagnés sur le détecteur, 100 Ko d'arène : de la marge pour monter en résolution (REQ-002).
- Tout modèle qui passe par Vela 5.1.0 avec un max-pool suivi d'un changement d'échelle est exposé au même
  défaut. L'essai au démarrage le détecte ; les sondes le localisent.
- À signaler au porteur et à la communauté (question Q8) : le cas minimal est dans
  `check_reecritures_tosa.py`.

## À vérifier

- Les exports en 384 et 416 avec les deux réécritures, sur la carte.
- L'endroit exact de Vela qui perd le RESCALE, et si une version plus récente le corrige.
- Les images de pièges photographiques rejouées sur la carte avec ce détecteur (72,4 % avant).

## Reproduire

```bash
# dans l'image docker/aidge/, dépôts du porteur en tête du PYTHONPATH (voir docs/GUIDE_CARTE.md)
python scripts/npu/check_reecritures_tosa.py                        # les deux réécritures, sur un petit réseau
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_320_plancher8.onnx \
    --size 320 --dataset data/datasets/inat/faune --cls-range 16 --silu-table --rescale-maxpool --verify \
    --out exports/npu/<détecteur>
# les sondes : mêmes options, plus
#   --taps /layers.8/Concat_output_0 /layers.9/Concat_output_0 --probe-image exports/npu/<essai>/selftest_320.rgb

# sur le poste relié à la carte
source scripts/board/env.sh
python scripts/board/selftest_chain.py --build build/<firmware> --selftest exports/npu/<essai> \
    --detector exports/npu/<détecteur> --classifier exports/npu/<classifieur>
python scripts/board/probe_npu.py --build build/<firmware avec -DPIPELINE_PROBE=ON> --export exports/npu/<sondes>
```
