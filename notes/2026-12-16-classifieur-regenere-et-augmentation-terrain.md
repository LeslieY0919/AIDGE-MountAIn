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

## Cycle 7 : nuit / IR contre jour, les deux exports KL 40 (PC)

Sous-jeu nuit / IR bâti sur Missouri Camera Traps (CDLA-Permissive-1.0), seul jeu libre du poste qui a des images
infrarouges. Script : `scripts/classifier/sous_jeu_nuit_jour.py` → `data/datasets/camera_traps/alpes_nuit_jour/`
(`sources.csv`, `LISEZMOI.md` : effectifs et licence). Correspondance exacte d'espèce : red_deer → cerf,
roe_deer → chevreuil, red_squirrel → ecureuil, red_fox → renard, european_hare → lievre, wild_boar → sanglier.
Écartées : white_tailed_deer (autre espèce que le cerf élaphe), mouflon. Condition lue sur les pixels : fraction des
pixels à canaux R≈G≈B (écart ≤ 3). La répartition est nette : jour ≤ 0,15, nuit ≥ 0,995 ; aucune image ambiguë.
Boîtes ≥ 24 px (REQ-033). Recadrage : `mountain.preprocess.classifier_crop_input`, marge `crop_margin` (0,10).

Effectifs (animaux) : nuit 201 (cerf 68, sanglier 43, écureuil 38, renard 25, chevreuil 13, lièvre 14) ;
jour Missouri 45 (chevreuil 33, lièvre 11, écureuil 1, sans cerf, renard ni sanglier). Le jour Missouri est trop petit
pour une mesure par espèce. Référence de jour plus solide : test iNat des 6 espèces (1 436 imagettes).
Les animaux d'une même séquence se ressemblent : le nombre effectif est inférieur à ces chiffres.

Top-1 int8 (`scripts/classifier/eval_nuit_jour.py`, export KL 40, calibration comme l'export du jour) :

| Modèle | Ensemble | Imagettes | Flottant 10 cl. | Int8 10 cl. | Int8 6 cl. Missouri |
|---|---|---|---|---|---|
| élève `g0` | nuit / IR | 201 | 65,7 % | 54,2 % | 59,7 % |
| élève `g0` | jour Missouri | 45 | 82,2 % | 75,6 % | 77,8 % |
| élève `g0` | jour iNat (6 espèces) | 1 436 | 84,9 % | 81,5 % | 86,0 % |
| `terrain03` | nuit / IR | 201 | 63,2 % | **64,2 %** | **68,2 %** |
| `terrain03` | jour Missouri | 45 | 77,8 % | 82,2 % | 86,7 % |
| `terrain03` | jour iNat (6 espèces) | 1 436 | 84,3 % | 83,1 % | 86,3 % |

« 6 cl. Missouri » : argmax restreint aux 6 espèces de la correspondance, fixée à l'avance (pas de lecture des
étiquettes). Sans restriction, le jour Missouri n'a que 3 espèces présentes et le restreint gagne artificiellement.

Par espèce, int8 10 cl., nuit (g0 → terrain03) : cerf 50 → 46 % (68) ; sanglier 77 → 91 % (43) ; écureuil 47 → 63 %
(38) ; renard 56 → 60 % (25) ; chevreuil 54 → 85 % (13) ; lièvre 21 → 64 % (14). Les deux dernières sont sous 30
imagettes : fragiles.

Lecture : sur la nuit, `terrain03` gagne +10,1 points en int8 (+8,5 en 6 cl.) contre l'élève. Sur le jour iNat, il gagne
+1,6 points, ce qui est dans l'ordre de grandeur du bruit sur 1 436 imagettes. L'écart flottant/int8 de nuit est
faible pour `terrain03` (+1 point) et de −11,5 points pour l'élève : l'augmentation « terrain » rend le modèle plus
insensible au passage en int8 sur ces images, pas seulement plus juste. Une erreur binomiale sur 201 imagettes vaut
environ 3,5 points, et le biais de séquence la rend plus grande : le gain de nuit est net mais à confirmer sur un jeu
nuit plus grand et de source plus variée (aucune source alpine nuit/IR libre n'existe).

Contrôle : l'export KL 40 refait ici a le même `model_vela.tflite` (SHA-256 identique) que
`exp-classifieur-2026-12-16-ptq-kl40`, donc les chiffres portent bien sur l'élève de la note.
Mesures enregistrées (étiquette PC) : `classifieur-nuit-jour-{nuit,jour,jour-inat}-{g0,terrain03}`.
Journaux : `artifacts/nuit_jour/{g0,terrain03}-kl40.json`, `artifacts/nuit_jour-{g0,terrain03}.log`.

Rejouer (export puis mesure, environ 10 min sur CPU, `OMP_NUM_THREADS=4`) :
`.venv/Scripts/python.exe scripts/classifier/sous_jeu_nuit_jour.py` (une fois), puis
`.venv/Scripts/python.exe scripts/classifier/eval_nuit_jour.py --run alpes10_mobilenetv2_050_128_ema_mix_kd_terrain03_g0 --nom terrain03`
(et `--run alpes10_mobilenetv2_050_128_ema_mix_kd_g0 --nom g0`).
