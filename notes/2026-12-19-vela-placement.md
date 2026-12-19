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
