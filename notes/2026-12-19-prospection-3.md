# Prospection, passe 3 : Vela 5.2/5.3, MatMul et Rescale sur l'U55, scaler du MT9M114

Date : 2026-12-19 (cycle 80). Auteur : agent 08 (prospection, lecture seule). Suite de
`notes/2026-12-19-prospection-chaine.md` (passes 1 et 2), en appui de `notes/2026-12-19-vela-placement.md` (agent 03)
et de `notes/2026-12-19-spec-capteur-reduit.md` (agent 09). Ni code, ni modèle, ni carte touchés.

Référence : images v3, tour 169,6 ms (capture 34, prétraitement 9, détecteur 104, affichage 17), MESURÉ cycle 71.
Détecteur 512 : 104 ms sur la carte pour 101,24 ms estimés par Vela 5.1.0.

Étiquettes : **[LU]** = lu dans le code source ou le changelog, lien donné ; **[PC]** = constaté sur ce poste dans des
fichiers déjà produits par l'agent 03 ; **[POSÉ]** = hypothèse, gain non mesuré.

## 1. Résultat principal : le gain « 101 → 71 ms » de Vela 5.2.0 vient de l'estimateur, pas du flux de commandes

L'agent 03 ne pouvait pas le trouver dans `tosa_graph_optimiser.py` ni `scheduler.py` : ce sont les fichiers de
l'ancien cœur Python, et un TOSA passe par le cœur C++ **Regor** (`regor.pyd`). Entre les deux installations locales,
le Python ne diffère que de 46 lignes sur 3 fichiers (`vela.py` : un avertissement ; `stats_writer.py` ;
`tflite_graph_optimiser.py`), sans rapport avec le TOSA [PC].

| Preuve | Constat | Source |
|---|---|---|
| Commit `84e5bc64`, « Fix Ethos-U55/U65 activation perf estimation » (2026-06-05, donc dans 5.2.0) | dans `EstimateAOCyclesPerElement`, l'indice d'activation par défaut passe de 0 (LUT) à 2 (aucune) : « If no activation, it should use the perf index 2 » | [LU] [commit](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/commit/84e5bc64) |
| Table de coûts de l'U55-256 | sortie `{0,625 ; 1,125 ; 0,5 ; 0,375 ; 0,5 ; 0,75 ; 0,125 ; 0,25}`, activation `{1,0 (LUT) ; 0,25 (ReLU) ; 0,0}` cycle par élément ; le coût retenu est le maximum des deux | [LU] [`ethos_u55.cpp:61-70`](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.2.0/ethosu/regor/architecture/ethosu55/ethos_u55.cpp), [`ethos_u55_performance.cpp:514-584`](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.2.0/ethosu/regor/architecture/ethosu55/ethos_u55_performance.cpp) |
| Conséquence | tout opérateur **sans** activation fusionnée comptait 1,0 cycle/élément en 5.1 ; en 5.2 : Rescale (AvgPool) 0,25, Mul → int32 0,5, Mul int8 0,375, Add 0,75. Une convolution suivie de sa table SiLU garde 1,0 | déduit des deux lignes ci-dessus |
| Les deux compilations de l'agent 03 | 280 lignes chacune, **mêmes opérateurs et mêmes MAC par type** ; seuls les cycles changent : MatMul 14,2 → 7,93 M, Rescale 9,53 → 5,00 M, Resize 0,79 → 0,40 M, Conv2D 12,8 → 12,5 M | [PC] `exports/npu/vela-placement-2026-12-19/mram_verbose/model_per-layer.csv` contre `exports/npu/rescale-diag-2026-12-19/ref_vela52_verbose/model_per-layer.csv` |
| Flux de commandes | en-tête identique sur 30 octets (`COP1`, version, configuration) ; longueur 42 883 → 43 069 mots (+0,43 %, lecture de l'en-tête) ; `.tflite` +720 o. Les 3 passes de plus (207 → 210) sont probablement les 3 Clamp, qui passent de 0 à 9 290 cycles | [PC] les deux `model_vela.tflite` |
| Autres commits d'estimation de la 5.2 | `fdeade7a` (DMA), `6c2976e1` (transferts), `767a5cfb` (tranches en profondeur) | [LU] [comparaison 5.1.0…5.2.0](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/compare/5.1.0...5.2.0) (53 commits) |

**Conclusion** : recompiler le même TOSA avec Vela 5.2.0 donnerait sur la carte un temps voisin de 104 ms, pas 74 ms
[POSÉ, très probable : même graphe, flux quasi identique]. La recommandation n° 1 de `vela-placement.md` (« Vela 5.2.0,
−30 ms ») est à rétrograder.

**Ce que cela change pour les autres chiffres.** La part des Rescale (22,8 ms) et du MatMul (35,5 ms) dépend du même
coefficient. Notre seul point d'ancrage favorise l'estimateur 5.1 : 104 ms mesurés pour 101,24 estimés (+2,7 %),
contre 71,4 avec la 5.2 (+46 %). Les gains L1 + L2 + L3 de l'agent 03 (≈ 16 ms) restent donc plausibles, et ne sont
pas à diviser par deux [POSÉ]. **Règle** : ne jamais comparer deux estimations de versions différentes de Vela.

**Mesure qui tranche, sans flash (agent 03, 1 à 2 h, PC)** : estimer avec 5.1.0 et 5.2.0 les trois détecteurs déjà
MESURÉS sur la carte (320 : 31,2 ms ; 416 : 59,0 ms ; 512 : 104 ms). Le MatMul du PSA varie en N² (100, 169 puis
256 jetons), donc sa part change beaucoup d'une résolution à l'autre : la version dont l'erreur reste constante sur
les trois points est la bonne, et elle fixe le coût réel des Rescale et du PSA.

### Risques et faits utiles relevés dans le changelog

| Point | Fait | Source |
|---|---|---|
| Notre bogue du SPPF (2026-12-09) | corrigé en amont dans la 5.2.0 : « Fixed incorrect output for `MAX_POOL_2D` and `REDUCE_MAX` when output scaling was required » (commit `1e94c30a`, « Max pooling mode … doesn't support any OFM scaling »). `--rescale-maxpool` devient inutile mais reste inoffensif. À citer dans le rapport (agent 07) : diagnostic confirmé par Arm | [LU] [changelog](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.3.0/CHANGELOG.md), [commit](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/commit/1e94c30a) |
| Régressions numériques de la 5.2.0 | la fusion des Rescale y est réécrite (`1aaa4125`, `cb6f7ca6`, `dbdc4378`), puis corrigée six fois dans la 5.3.0 : débordement (`59f3419e`), `QuantizedScale` différent de la référence (`0b5db182`), bornes d'écrêtage (`d3295aac`, `a904ee40`, `bf1903b8`), `ee364713`. **Ne pas livrer avec la 5.2.0** ; si l'on migre, aller à la 5.3.0 | [LU] [comparaison 5.2.0…5.3.0](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/compare/5.2.0...5.3.0) (76 commits) |
| Pilote, `ARCH_VER` | aucune mention d'une version minimale du pilote dans les changelogs 5.1 à 5.3 ; l'en-tête du flux est identique entre 5.1 et 5.2 [PC]. Pour la 5.3, non vérifié : le générateur de flux U55 a été modifié | [LU] changelog ; [PC] |
| Identité à l'octet | non garantie : 3 Clamp explicites en 5.2, écrêtage des int32 modifié (`GenerateActivation`). Tout changement de Vela exige le rejeu 48 contre la référence TOSA | [LU] diff de `ethos_u55_register_cs_generator.cpp` |

### Vela 5.3.0 (PyPI, 2026-11-30) : ce qu'elle apporte pour nous

| Apport | Intérêt ici | Source |
|---|---|---|
| « Improved performance of initial `CONV_2D` operations with horizontal strides of two or three on Ethos-U55 » (`f94a6b69` : le pas horizontal est replié dans la profondeur de l'entrée) | `layers_0` est une 3×3 de pas 2 sur 512×512×3 : 1,05 M cycles, 2,6 ms, MAC utilisés à 10,5 % [PC]. Gain ≤ 1,5 ms [POSÉ] | [LU] [commit](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/commit/f94a6b69) |
| `232bdd69` : « This allows more fusing of consecutive rescales » (les échelles sont réduites avant le test d'unité) | nos chaînes Res × Scaling sont des RESCALE int8 consécutifs : la 5.3 pourrait faire seule une partie de L1. Gain 0 à 8 ms [POSÉ] | [LU] [commit](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/commit/232bdd69) |
| `751ed3da`, passe `FoldOperatorsToLUT` | « For now only supporting Mul and LUT ops » : ne replie pas encore un RESCALE dans une table. Sans effet ici | [LU] [commit](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/commit/751ed3da) |
| Colonne `NPU_OP` de `--verbose-performance`, outil `ethosu-trace` (cycles PMU par opérateur sur FVP) | aide au diagnostic. Limite : Arm indique que les FVP ne sont pas exacts au cycle | [LU] changelog ; [forum Arm](https://community.arm.com/support-forums/f/arm-virtual-hardware-forum/55667/how-to-get-cycle-count-in-fvp-corstone-sse-300-ethos-u55) |

Pas de version plus récente que la 5.3.0 ([PyPI](https://pypi.org/project/ethos-u-vela/)).
**Mesure qui décide (agent 03, PC)** : compiler le TOSA 512 avec la 5.3.0 et compter les Rescale et les passes, sans
regarder les millisecondes ; si le nombre de Rescale baisse, flasher et rejouer les 48 images.

## 2. MatMul et Rescale sur l'U55 : ce qui est publié

**MatMul. Aucune accélération sur le NPU n'existe ; la conclusion de l'agent 03 est confirmée par le code.**
- Regor émule `A·B` par K paires d'opérations, une par colonne de sortie : `Mul` de `A` par une ligne diffusée de `Bᵀ`
  vers un tampon int32, puis `ReduceSum` [LU]
  [`ethos_u55_register_cs_generator.cpp:1528-1620`](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.3.0/ethosu/regor/architecture/ethosu55/ethos_u55_register_cs_generator.cpp).
  Le PSA donne (256 + 256) paires, soit 1 024 opérations NPU. Le nombre d'éléments traités vaut le nombre de MAC,
  quelle que soit l'orientation.
- MatMul → convolution : impossible, les deux opérandes sont des activations. Regor accepte une convolution à poids non
  constants (`RewriteNonConstWeightOp`), mais l'U55 n'a pas de produit matriciel matériel (l'U85 en a un) [LU]
  [`graphir_optimiser.cpp:2954`, `:3377`](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.3.0/ethosu/regor/compiler/graphir_optimiser.cpp).
- Seul degré de liberté : écrire `v·attnᵀ` comme `(attn·vᵀ)ᵀ` fait passer ce MatMul de 256 à 64 pas, à MAC égal. Vela
  n'y voit aucun gain ; un gain réel n'existerait que si chaque petite opération a un coût fixe (Arm a déjà corrigé
  une dépendance entre le `Mul` et la somme des petits MatMul,
  [MR 128](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/merge_requests/128) ou 129, vu
  dans un résumé de recherche seulement, non ouvert). À n'essayer qu'après l'étalonnage du § 1.
- Hors NPU : CMSIS-NN fournit `arm_batch_matmul_s8` et TFLM son noyau
  ([CMSIS-NN](https://github.com/ARM-software/CMSIS-NN/blob/main/Source/FullyConnectedFunctions/arm_batch_matmul_s8.c),
  [TFLM](https://github.com/tensorflow/tflite-micro/blob/main/tensorflow/lite/micro/kernels/cmsis_nn/batch_matmul.cc),
  fichiers présents, chemin Helium non lu). 12,6 M MAC en Helium sur le M55 à 400 MHz : ≈ 10 à 15 ms [POSÉ], contre
  35,5 ms estimés. **Bloqué par la contrainte « 100 % NPU »** (TFLM du SDK n'enregistre que l'opérateur Ethos-U ;
  REQ-020 ne vise que les convolutions) et repli CPU non établi pour une entrée TOSA.

**Rescale. La pratique publiée est de ne pas en créer : une seule échelle pour toutes les entrées et la sortie d'un
Concat.**
- Spécification de quantification de LiteRT : CONCATENATION, MAX_POOL_2D et RESIZE_BILINEAR portent « restriction:
  Input and outputs must all have same scale/zero_point »
  ([spécification](https://ai.google.dev/edge/litert/models/quantization_spec)).
- Le backend Arm d'ExecuTorch, écrit pour l'Ethos-U, fait de même : `cat`, `concat` et `stack` reçoivent un
  `SharedQuantizationSpec((inputs[0], node))` [LU]
  [`quantization_annotator.py:877-892`](https://github.com/pytorch/executorch/blob/main/backends/arm/quantizer/quantization_annotator.py).
- Indice interne [PC, AGENTS.md] : YOLOv10n en 320, 48,2 ms par TFLite contre 54,3 ms par Aidge (Vela, −11 %).
- **Fait nouveau par rapport à L4** (jugé déconseillé) : L4 alignait le Concat sur l'échelle d'**une** entrée, d'où une
  saturation. La règle publiée fait l'inverse : chaque producteur prend l'échelle du Concat, c'est-à-dire la plage la
  plus large de la classe. Rien ne sature ; les entrées de plus petite plage perdent de la résolution (dans
  `layers_2`, facteurs 0,80 à 1,26, soit moins de 0,4 bit). La table SiLU du producteur peut sortir à n'importe quelle
  échelle, et son autre consommateur (convolution) absorbe le changement dans son propre multiplicateur.
- Sans objet sur l'U55 : la quantification par canal est refusée pour Rescale, élément par élément, table et MatMul
  ([`ethos_u55_constraints.cpp:136`](https://gitlab.arm.com/artificial-intelligence/ethos-u/ethos-u-vela/-/blob/5.3.0/ethosu/regor/architecture/ethosu55/ethos_u55_constraints.cpp)) ;
  une échelle en puissance de deux reste une opération autonome et ne supprime rien.

## 3. MT9M114 : contre-vérification de `2026-12-19-spec-capteur-reduit.md`

Source : pilote Linux [`drivers/media/i2c/mt9m114.c`](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/mt9m114.c)
(lignes du 2026-12-19) et pilote d'Alif local (`DRV`).

| Point de la spécification | Verdict | Source |
|---|---|---|
| Registres `0xC854`–`0xC85A` (fenêtre), `0xC85C` (mode), `0xC868`/`0xC86A` (sortie) | **confirmés**, mêmes adresses et mêmes rôles | Linux `:135-143`, `:893-905` |
| Alignement (280, 0, 720, 720), étiqueté [POSÉ] | **confirmé** : décalages et tailles de la fenêtre pairs, sortie paire, entre 32 et la taille de la fenêtre (« The scaler can only downscale »). Le multiple de 4 vise le fenêtrage de la matrice de pixels, pas la sortie | Linux `:2020-2052`, `:1324-1332` |
| **Oubli : fenêtres de statistiques AE et AWB** | Linux et **les cinq** configurations d'Alif les écrivent en coordonnées de **sortie** : AWB `0xC918`/`0xC91A` = largeur − 1 / hauteur − 1, AE `0xC920`/`0xC922` = largeur / 5 − 1 / hauteur / 5 − 1. La spécification les laisse à 1279 / 719 et 255 / 143, hors d'une image 512 × 512. **Ajouter quatre écritures avant le *change-config* : `0xC918` = `0xC91A` = `0x01FF` (511), `0xC920` = `0xC922` = `0x0065` (101).** Sans elles : exposition et balance des blancs faussées [POSÉ], ce qui biaiserait aussi le critère 5 | Linux `:908-924` ; `DRV:356-363` (720p), `DRV:477-484` (320 × 320 : 319 / 319, 63 / 63) |
| Filtre du scaler | **non documenté publiquement**. La fiche technique dit seulement « Arbitrary Image Scaling with Anti-aliasing » ; le Developer Guide reste introuvable et le pilote Linux n'en dit rien. Le critère 5 (netteté, MAE) et la simulation BOX / LANCZOS restent le seul moyen de juger | recherche du jour, sans résultat |
| Latence de reconfiguration | une seule fois, à l'initialisation. Linux attend la fin de commande jusqu'à 100 × 5 ms ; les 2 000 × 1 ms de la spécification couvrent. Deux *change-config* à la suite : remesurer REQ-036 (initialisation < 3 s) | Linux `:664-690` |
| Artefacts | aucun rapport public trouvé. À prévoir [POSÉ] : l'AE et l'AWB reconvergent après le second *change-config* ; écarter les 10 premières trames avant toute mesure | – |
| Chronologie CSI-2 pour 512 × 512 | aucune configuration d'Alif ne sort ce format : c'est le premier point à observer sur la carte (image stable, pas de trame décalée) | `DRV` (640 × 480, 320 × 240, 320 × 320 seulement) |

Le scaler ne se contourne qu'en RAW10 ([correctif LKML](https://lkml.iu.edu/2512.3/00396.html)) : sans objet en RGB565.

## 4. Pistes classées par gain attendu

| # | Piste | Source | Gain [POSÉ] | Coût | Risque | Agent |
|---|---|---|---|---|---|---|
| 1 | Capteur 512 × 512 direct, **avec les 4 registres AE/AWB du § 3** | spécification de l'agent 09 ; Linux `:908-924` | tour −28 ms (169,6 → ≈ 142) | 1 à 2 jours | filtre inconnu ; exposition fausse sans le correctif | 02 |
| 2 | Rescale : L1 + L2, puis échelle unique par Concat pour le groupe A | LiteRT ; ExecuTorch Arm | −14 ms (L1 + L2), jusqu'à −19 ms avec le groupe A, au coût de l'estimateur 5.1 | 1,5 jour, +1 jour | sorties non identiques : nouvelle référence TOSA et rappel Missouri 1006 | 03 |
| 3 | Attention du PSA sur le M55 (Helium) | CMSIS-NN, TFLM | −20 ms | plusieurs jours | **contrainte « 100 % NPU » à renégocier** ; à écarter sinon | 03 |
| 4 | Vela 5.3.0 | changelog, `f94a6b69`, `232bdd69` | −1,5 ms sûr sur `layers_0`, 0 à −8 ms si les Rescale consécutifs fusionnent | 0,5 jour | sorties à revérifier ; pilote non vérifié pour la 5.3 | 03 |
| 5 | Étalonner l'estimateur sur 320 / 416 / 512 | § 1 | aucun gain direct : fixe la valeur des pistes 2 et 3 | 1 à 2 h, PC | aucun | 03 |
| 6 | Vela 5.2.0 telle quelle | § 1 | **≈ 0** (et non −30 ms) | – | régressions de fusion corrigées en 5.3 | abandon |
| 7 | Réorienter `v·attnᵀ` (256 → 64 pas) | générateur de flux U55 | 0 selon Vela, inconnu sur la carte | 0,5 jour | faible | 03, après la piste 5 |

Agent 04 (classifieur) : rien de neuf. Son estimation HE (6,11 ms, Vela 5.1) bougerait aussi avec une Vela ≥ 5.2, pour
la même raison d'estimateur.

## 5. Reste

- Compilation du TOSA 512 avec Vela 5.3.0 : non faite (essai dans un dossier temporaire refusé par le mode
  automatique, non contourné). À faire par l'agent 03, dans un environnement qui lui appartient.
- En-tête du flux et pilote pour la 5.3.0, chemin Helium de `arm_batch_matmul_s8`, MR 128 de Vela : non ouverts.
- Filtre du scaler du MT9M114, présence d'un filtre IR sur le module : toujours non établis.
