# Vela : poids en SRAM et part des Concat (détecteur 512, 2026-12-19)

Modèle : `exports/npu/exp-resolution-2026-12-16-sq512/model.tosa` (détecteur 512 par défaut), Vela 5.1.0 **du venv**
(le `vela` du PATH est en 5.2.0 et donne 71 ms avec 210 passes : à ne pas utiliser), `ensemble_vela.ini` du SDK, U55-256.
Sorties : `exports/npu/vela-placement-2026-12-19/` (`mram/`, `sram/`, `mram_verbose/`, `repartition_operateurs.txt`).
Référence reproduite : 101,24 ms, 1 796,95 Kio de SRAM, poids 1 644,84 Kio, comme l'export d'origine.

## A3 — poids en SRAM : ABANDON
| | temps estimé | pic SRAM | poids |
|---|---|---|---|
| poids en MRAM (`RTSS_HP_SRAM_MRAM`, Shared_Sram) | 101,24 ms | 1 796,95 Kio | 1 644,84 Kio (MRAM) |
| poids en SRAM (`RTSS_HP_SRAM_Only`, Sram_Only) | 101,13 ms | 1 792,00 Kio | 1 644,80 Kio |

Gain estimé 0,11 ms (< 5 ms) : le détecteur est limité par le calcul NPU (28,5 M cycles NPU sur 40,5 M), pas par la
lecture des poids (954 k cycles d'accès MRAM, recouverts). Encombrement : 1,61 Mio de poids + arène 1,84 Mo tiendraient
(SRAM1 2,5 Mio pour l'arène, SRAM0 avant la zone partagée `0x02340000` pour les poids), mais sans intérêt.

## A6 — Concat / MemoryCopy : ABANDON
Concat n'apparaît pas comme opérateur NPU ; le seul MemoryCopy (Slice) coûte 0,16 ms (0,2 %), loin des 10 %.
Répartition (temps estimé réparti au prorata des cycles, `repartition_operateurs.txt`) :
MatMul (PSA) 35,5 ms (35,1 %), Conv2D 32,0 ms (31,6 %), Rescale 22,8 ms (22,5 %), DepthwiseConv 3,2 ms (3,1 %),
Add 2,1 ms, Resize/AvgPool 2,0 ms, reste < 3 ms au total. SiLU (70 Table/LUT) : 0 cycle propre, fusionnée.

## Piste découverte (non explorée)
Les 60 **Rescale** (22,5 %, ~23 ms) et surtout les **2 MatMul** du PSA (35 %, ~36 ms) pèsent bien plus que prévu.
À étudier par l'agent concerné : aligner les échelles pour supprimer des Rescale (autour des Concat/Add), et la
formulation du MatMul du PSA. Estimations Vela uniquement ; rien mesuré sur la carte.

## Diagnostic des 60 Rescale autonomes et du PSA (cycle 75, PC seulement)

Même modèle (`exp-resolution-2026-12-16-sq512/model.tosa`), Vela 5.1.0 du venv, même configuration. Sorties, scripts
et journaux : `exports/npu/rescale-diag-2026-12-19/` (`categories.txt` : rattachement de chaque Rescale ;
`proto_identity.py` : prototype ; `ref/`, `G/`, `BCG/`, `BCDG/`, `BCDG_verbose/` : compilations Vela ;
`ref_vela52_verbose/` : Vela 5.2.0). Ni carte ni firmware.

### Origine

Le TOSA contient 186 RESCALE. Vela fusionne ceux qui convertissent un int32 en int8 derrière une convolution, et
ceux qui encadrent un ADD. Les 66 RESCALE int8 → int8 ne se fusionnent pas : Vela 5.1.0 (`rewrite_rescale`) en fait
chacun un AvgPool qui ne fait que changer l'échelle. Cela donne 60 opérations autonomes, les 6 autres étant absorbées
ailleurs. **Presque toutes viennent de la façon dont `aidge_quantization` traite les Concat** :
- il découpe chaque Concat à n entrées en Concat binaires imbriqués, par exemple le C2f `[y0, y1, m0]` en
  `Concat_2(Concat_1(y0, y1), m0)` ;
- il place un Quantizer « Res » devant chaque entrée, pour l'aligner sur l'échelle du Concat ;
- il place un Quantizer « _Scaling » derrière chaque Concat.

Une même entrée traverse ainsi 2 à 4 RESCALE à la suite. Dans `layers_2`, par exemple : ×0,7952 puis ×1,2576
puis ×1,0476, ce qui fait ×1,0476 au total.

| Groupe (lettre de `categories.txt`) | n | Vela 5.1 (PC) | Pourquoi Vela ne le fusionne pas |
|---|---|---|---|
| C : « _Scaling » en sortie de Concat, devant la convolution cv2 | 12 | 8,48 ms | l'U55 ne change l'échelle qu'en sortie d'opérateur, pas en entrée de convolution |
| B : « _Scaling » d'un Concat interne vers le Concat externe | 12 | 5,85 ms | un Concat n'est qu'un placement mémoire et ne porte pas d'échelle |
| A : « Res », alignement des entrées de Concat (moitiés du Split de cv1, sorties TABLE) | 22 | 5,12 ms | idem ; la TABLE qui produit l'entrée a toujours un autre consommateur (conv, max-pool, resize), donc la replier dans la table changerait aussi cet autre chemin |
| D : « Res » du résiduel des bottlenecks, int8 → int8 puis → int32 pour l'ADD | 7 | 1,82 ms | deux RESCALE de suite ; Vela n'absorbe dans l'ADD que le second |
| G : upsample → Concat (identité exacte, 2^30 >> 30) | 2 | 0,99 ms | voir le prototype : Vela garde une copie |
| E, F : SPPF (dont `--rescale-maxpool`, 0,09 ms) et Split du PSA | 5 | 0,51 ms | négligeable |

Les SiLU ne coûtent rien ici : `--silu-table` en fait une TABLE, fusionnée dans la convolution.

### Prototype (PC, Vela 5.1.0)

Dans des copies du TOSA, le code d'opérateur des RESCALE visés passe de RESCALE à IDENTITY, que Vela retire.
**Seul le temps a un sens** : dans le vrai levier, le facteur retiré est reporté sur le RESCALE en amont de la
chaîne.

| Variante | Temps Vela | Passes |
|---|---|---|
| référence | 101,24 ms | 207 |
| G retiré | 101,24 ms (aucun gain) | 207 |
| B + C retirés | 92,77 ms | 195 |
| B + C + D retirés | **90,95 ms** | 188 |

Dans la variante B + C + D, par couche : les Rescale passent à 29 pour 6,62 ms, mais apparaissent 12
`Concat/MemoryCopy` pour 5,85 ms. Sans son RESCALE, un Concat imbriqué devient une copie : il faut aplatir le Concat.

### Leviers sans réentraînement

| Levier | Gain estimé (Vela 5.1) | Risque sur la précision | Coût |
|---|---|---|---|
| L1 : composer chaque chaîne Res × Scaling en un seul RESCALE par entrée de Concat (supprime C) | **8,48 ms** (PC, prototypé) | faible : un arrondi au lieu de 2 à 4, aucune saturation intermédiaire ; codes à ±1 par endroits, donc **pas identique à l'octet** : nouvelle référence TOSA et nouveau rappel à mesurer | passe Aidge après la PTQ, sur le modèle de `silu_table.py`, avec contrôle dans `check_reecritures_tosa.py` : environ 0,5 jour |
| L2 : aplatir les Concat imbriqués en un seul Concat à n entrées (supprime B), à faire avec L1 | **5,85 ms** (PC, déduit des cycles par couche, non prototypé) | aucun de plus que L1 | dans la même passe : +0,5 jour |
| L3 : résiduel D, reporter 1/a sur la TABLE de m.cv2 et a sur l'échelle de sortie de l'ADD | **1,82 ms** (PC, prototypé) | faible à moyen : le Res d'origine **sature** le résiduel (×1,74 : codes > 73 écrêtés), et L3 supprime cet écrêtement, donc les sorties s'en rapprochent du flottant mais changent | +0,5 jour |
| L4 : aligner l'échelle du Concat sur celle de la sortie de cv1 (supprime A) | ≤ 5,1 ms [POSÉ], sans doute moins (une copie resterait, la TABLE ayant deux consommateurs) | moyen : saturation des sorties d'ADD, dont la plage est plus large | élevé ; déconseillé |
| G (identités), E, F | 0 à 0,5 ms | – | sans intérêt |
| **L1 + L2 + L3** | **≈ 16,2 ms → ≈ 85 ms** (PC, de 101,24 ms, −16 %) | à valider : rejeu 48 images + Missouri 1006 | ≈ 1,5 jour |

Report sur la carte [POSÉ, rapport carte/Vela ≈ 1,03] : détecteur 104 → ≈ 87 ms, tour 169,6 → ≈ 153 ms, environ
6,5 img/s.

### PSA / MatMul (35,5 ms, 2 opérateurs)

Le PSA de `layers_10` compte 2 têtes sur N = 256 jetons (16 × 16) :
- q·kᵀ : 256 × 32 × 256 × 2 = 4,2 M MAC ;
- v·attnᵀ : 64 × 256 × 256 × 2 = 8,4 M MAC.

Il y a donc peu de MAC, mais l'U55 n'a pas de MatMul : Vela l'émule par des multiplications élément par élément
puis des sommes, à moins d'un MAC par cycle. **Aucune réécriture équivalente ne vaut la peine.** Les deux opérandes
sont des activations, alors qu'une convolution de l'U55 veut des poids constants, encodés hors ligne par Vela : pas
de MatMul → convolution possible. Découper les têtes ou changer l'ordre des transpositions ne change pas le nombre
de MAC émulées. Il reste deux pistes hors réécriture :
- calculer l'attention sur le M55 (CMSIS-NN, Helium) entre deux appels NPU : gain ≈ 25 ms [POSÉ], mais le SDK
  n'enregistre que l'opérateur Ethos-U, donc il faudrait couper le graphe et écrire le runner, soit plusieurs jours ;
- passer à Vela 5.2.0, ci-dessous.

**Constat imprévu, Vela 5.2.0 (PC)** : sur le même TOSA, sans aucune modification, l'estimation tombe à **71,42 ms**
(210 passes). MatMul passe de 35,5 à 19,8 ms, Rescale de 22,8 à 11,5 ms, Conv2D reste à 31,2 ms. Le chiffre « à
ignorer » de la section précédente l'est comme référence de l'export 5.1, mais **c'est un levier** de −30 ms
estimés, à vérifier sur la carte. Deux points restent ouverts [POSÉ] :
- le pilote Ethos-U du SDK accepte-t-il le flux de commandes de Vela 5.2 ?
- la carte redonne-t-elle à l'octet la référence TOSA, comme le faisait la 5.1 (piège du SPPF) ?

Avec Vela 5.2, L1 + L2 + L3 ne gagneraient plus que ≈ 8 ms (déduit, au prorata du coût des Rescale).

### Recommandation, dans l'ordre

1. **Vela 5.2.0** :
   - recompiler l'export 512 tel quel ;
   - flasher par `carte.py` ;
   - rejouer les 48 images (`replay_chain.py`, comparaison à l'octet avec la référence TOSA) ;
   - relire `g_stats`.

   Gain ≈ 30 ms estimé, coût de quelques heures, sans toucher au modèle.
2. **L1 + L2** : une passe Aidge qui compose les Quantizer et aplatit les Concat. Gain ≈ 14 ms (Vela 5.1) ou
   ≈ 7 ms (Vela 5.2), puis nouvelle référence TOSA et rappel Missouri 1006 (≈ 3,7 h).
3. **L3**, seulement si l'étape 2 tient le rappel.
4. Renoncer à L4, G, E et F, ainsi qu'à toute réécriture du MatMul. L'attention sur le M55 n'est à envisager que si
   la cadence redevient critique.
