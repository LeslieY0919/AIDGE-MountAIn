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


## Cycle 12 : rejet des inconnus (PC, sans la carte)

Question : le classifieur range-t-il de force un animal hors liste dans une des 10 espèces, et un score de confiance
permet-il de le rejeter ? Classifieur de référence `alpes10_mobilenetv2_050_128_ema_mix_kd_terrain03_g0`, export int8
KL 40 (`scripts/classifier/rejet_inconnus.py`).

Jeux :
- **connus** : test iNat des 10 classes, 1 862 imagettes. Top-1 int8 sans rejet : 84,6 % (brut), 85,5 % après vote miroir.
- **inconnus** : `data/datasets/camera_traps/inconnus` (`scripts/classifier/jeu_inconnus.py`), 630 imagettes de Missouri
  Camera Traps hors des 6 espèces communes à alpes10, boîte d'au moins 24 px. Licence **CDLA-Permissive-1.0** (champ
  `licence` de `frames.jsonl`). 133 imagettes de jour, 497 de nuit / IR. Missouri ne contient ni humain ni véhicule :
  les cas terrain les plus fréquents ne sont **pas** mesurés ici.

Scores (plus haut = plus sûr d'être connu) : `prob_max` (softmax des codes × échelle de sortie 0,04636) et `marge`
(top 1 − top 2, en codes int8), chacun brut ou après vote miroir (`(a + b) >> 1`, comme `-DPIPELINE_FLIP=ON`).

| Score | AUROC (tous) | AUROC (jour) | Seuil | Rejet inconnus | dont jour | Rejet connus | Top-1 connus retenu |
|---|---|---|---|---|---|---|---|
| prob max, brut | 0,825 | 0,812 | 0,354 | 30,8 % | 28,6 % | 6,2 % | 82,6 % |
| marge, brut | 0,808 | 0,779 | 5 codes | 13,5 % | 15,0 % | 4,2 % | 82,9 % |
| prob max, miroir | 0,829 | 0,814 | 0,346 | 28,4 % | 27,1 % | 6,1 % | 83,5 % |
| **marge, miroir** | 0,811 | 0,778 | **6 codes** | **17,3 %** | 17,3 % | 4,4 % | **83,8 %** |

Règle du seuil : le plus grand seuil t (on accepte si score ≥ t) qui garde le top-1 des connus à 2 points près de la
base sans rejet (84,6 % brut, 85,5 % miroir). Un connu rejeté compte comme une erreur.

Lecture :
- Les AUROC sont entre 0,78 et 0,83 : la confiance sépare mal connus et inconnus. Le rejet est utile mais faible :
  environ 1 inconnu sur 6 est rejeté pour 1,7 point de top-1 perdu.
- Le vote miroir apporte +0,9 point de top-1 sur les connus et une AUROC un peu meilleure pour les deux scores.
- Le jour seul donne les mêmes taux de rejet (17,3 % pour la marge miroir, sur 133 imagettes) : la part de nuit du jeu
  inconnu ne fait pas le résultat.
- Incertitude : sur 630 inconnus, un taux de rejet porte une erreur binomiale d'environ 1,5 à 2 points ; l'écart
  d'AUROC entre `prob max` et `marge` (environ 0,015) est à la limite de cette incertitude.
- Biais : le seuil est choisi sur le **même** test iNat qui sert à le mesurer (pas de jeu de calibration séparé). Le
  top-1 retenu et le taux de rejet sont donc optimistes.

**Seuil recommandé : marge sur les codes moyennés, rejeter si `marge < 6` codes int8.** Il ne demande aucun flottant.
Il se calcule ainsi, sur les codes du classifieur (`codes_a` : imagette ; `codes_b` : imagette retournée) :

```c
int16_t m1 = -128, m2 = -128;
for (int i = 0; i < 10; i++) {
    /* (a + b) >> 1, comme mountain.chain.codes_avec_miroir ; décalage arithmétique, comme le firmware */
    int16_t v = (int16_t)(((int16_t)codes_a[i] + (int16_t)codes_b[i]) >> 1);
    if (v > m1) { m2 = m1; m1 = v; }
    else if (v > m2) { m2 = v; }
}
int inconnu = (m1 - m2) < 6;   /* 6 codes int8 */
```

Sans le miroir (firmware sans `-DPIPELINE_FLIP`), le seuil équivalent est 5 codes sur la marge brute (rejet 13,5 %).
Le seuil en probabilité (`prob max`) demande un softmax en C : non retenu.

Verdict : **retenir la marge miroir ≥ 6 codes comme porte de rejet provisoire.** Elle ne suffit pas à éliminer les
fausses espèces (une fois sur six seulement sur ces inconnus). Non mesurée sur la carte, et non intégrée au firmware
(demandé : ne pas modifier le firmware). Avant de la valider : un jeu d'inconnus avec humains et véhicules, et un jeu
de calibration du seuil distinct du test.

Mesures enregistrées (étiquette PC, sujet `rejet-inconnus`, 4 entrées) ; journal : `artifacts/rejet_inconnus/terrain03-kl40.json`.
Codes int8 en cache : `artifacts/rejet_inconnus/codes-terrain03-kl40.npz`. Log : `artifacts/rejet_inconnus/run-terrain03.log`.

Rejouer (export puis codes, environ 25 min sur CPU, `OMP_NUM_THREADS=4`) :
`.venv/Scripts/python.exe scripts/classifier/jeu_inconnus.py`, puis
`.venv/Scripts/python.exe scripts/classifier/rejet_inconnus.py --run alpes10_mobilenetv2_050_128_ema_mix_kd_terrain03_g0 --nom terrain03`
(sans `--recalculer`, les codes du cache sont relus et seule l'analyse est refaite).
