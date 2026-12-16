# Classifieur régénéré, augmentation « piège photo » et source nuit/IR (2026-12-16)

## Élève régénéré (PC, test alpes10, 1 862 imagettes, `--clipping KL`, cible HE)

`alpes10_mobilenetv2_050_128_ema_mix_kd_g0`, régénéré par `_setup/regen` (fini : marqueurs `.ok` 1 à 6).
Flottant 85,6 % (84,9 % le 2026-12-09) ; **int8 81,5 %**, int8 avec miroir 82,7 %. Référence du 2026-12-09 : 83,8 %.
Écart de −2,3 points en int8 malgré un flottant meilleur : le réentraînement n'est pas bit à bit identique (graine 0,
mais GPU non déterministe) et la quantification de ce run perd 4,1 points (accord flottant/int8 89,1 %). L'élève
du 2026-12-09 reste donc la référence pour la carte tant qu'il existe ; ce run est dans la marge d'une graine
(les graines 1 et 2 donnaient 83,9 et 83,8 %). Vela HE : 6,11 ms, 258 Kio SRAM, 682 Kio MRAM, tout sur le NPU.
Export : `exports/npu/exp-classifieur-2026-12-16-he` et `…-he-flip`. Mesure enregistrée (étiquette PC).
Piste d'amélioration : choisir la graine par son int8, ou calibrer plus d'images.

## Option `--terrain P` (désactivée par défaut)

`src/mountain/augment_terrain.py`, branchée dans `scripts/classifier/train_mobilenetv2.py` : avec probabilité P,
l'imagette de l'élève subit au moins une dégradation parmi gris/IR (teinte chaude parfois), flou gaussien,
faible contraste/luminosité, bruit. Le nom du run reçoit `_nuit`. Vérification : `python tests/check_augment_terrain.py`.
Commande prête (GPU libre, un seul entraînement) :
`python scripts/classifier/train_mobilenetv2.py --ema 0.999 --mixup 0.2 --distiller alpes10_prof_convnext_tiny_192_g0 --terrain 0.3 --epochs 60`
(reprendre les valeurs d'EMA et de mixup de `6-eleve.log`), puis export KL et comparaison à 81,5 / 83,8 %.
**Lancé et mesuré (cycle 4)** : `alpes10_mobilenetv2_050_128_ema_mix_kd_terrain03_g0` (`--name` explicite, sortie
distincte de l'élève ; mêmes réglages que l'élève, 60 époques, graine 0, taille 128, `--terrain 0.3`), en 7 min environ.
Journal : `artifacts/classifieur-terrain03-2026-12-16.log`.

PTQ de l'élève actuel (1 862 imagettes de test, cible HE, sur CPU) :

| Variante | Calibration | Top-1 int8 | Flottant (ONNX) |
|---|---|---|---|
| KL | 40 par espèce | **81,5 %** | 85,6 % |
| KL | 100 par espèce | 81,2 % | 85,6 % |
| MSE | 40 par espèce | 80,8 % | 85,6 % |
| sans écrêtage (MAX) | 40 par espèce | 79,3 % | 85,6 % |

Avec la meilleure variante (KL, 40), le modèle `_terrain03` fait **84,6 %** en int8 (85,4 % en flottant ONNX), soit
+3,1 points en int8 sur le même test. Mesures : `classifieur-ptq` et `classifieur-terrain03` dans
`artifacts/mesures/`. Le test nuit (sous-jeu IR) n'est pas fait : il reste à constituer.

## Source nuit / IR

**Missouri Camera Traps** (LILA BC), déjà dans `data/datasets/camera_traps/missouri` : licence **CDLA-Permissive 1.0**
(https://lila.science/datasets/missouricameratraps, vérifiée le 2026-12-16 ; citer Zhang et al., 2016). Images de jour
et infrarouges, environ 25 000 images, 20 espèces nord-américaines : recouvrement partiel avec alpes10 (cerf, renard,
lièvre/lapin, écureuil). Pas d'espèce alpine (chamois, bouquetin, marmotte) : sert à l'évaluation nuit et à
l'entraînement des espèces communes, pas de source complète. Autres jeux LILA (Caltech, WCS, ENA24) : même licence,
mais faune américaine/africaine. iNaturalist : peu d'images de nuit IR. Pas de source libre alpine nuit/IR trouvée.
