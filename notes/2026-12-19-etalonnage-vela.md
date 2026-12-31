# Étalonnage de l'estimateur Vela 5.1.0 contre la carte (détecteur, 2026-12-19)

PC uniquement, Vela 5.1.0 du venv, ni carte ni firmware. Aucune estimation recalculée : toutes existaient
(`exports/npu/*/result.json`, CSV `model_summary_*.csv`, notes citées). Chiffres enregistrés : sujet `etalonnage-vela`
(étiquette PC pour l'estimation ; les mesures carte sont reprises telles quelles, avec leur étiquette MESURÉ d'origine).

## Paires estimation / carte (détecteur MDv6-YOLOv10-c, HP)

| Entrée | Export | Vela (ms) | Carte (ms) | Carte / Vela |
|---|---|---|---|---|
| 320, SiLU natifs (avant `--silu-table`) | notes 2026-12-09 | 52,2 | 43,3 | 0,83 |
| 320, `--silu-table` | notes 2026-12-09 | 31,3 | 31,2 | 1,00 |
| 416, `--silu-table` | `exp-resolution-…-sq416` (= `ref-win-…-detecteur-416`) | 59,36 | 59,04 | 0,995 |
| 512, `--silu-table` | `exp-resolution-…-sq512` | 101,24 | 104 | 1,027 |

Le 480 (84,49 ms estimés) n'a jamais été flashé : pas de paire.

## Lecture

- Avec les SiLU en table, l'estimateur tombe à moins de 3 % de la carte sur trois résolutions (de −0,5 % à +2,7 %).
  L'écart croît avec la taille (le 512 est le seul à être sous-estimé) : probablement l'arène de 1,84 Mo et le trafic
  SRAM, non modélisés. Une cause n'est pas démontrée.
- Le seul gros écart (−17 %) concerne l'ancien graphe où chaque SiLU était une chaîne d'opérateurs : l'estimateur
  surestimait ces opérateurs élémentaires. Ce n'est pas le cas des Rescale (AvgPool d'identité).
- **Séparation par famille : impossible avec les données.** Les CSV de Vela ne donnent que des totaux par réseau ; la
  répartition par opérateur (Rescale 22,8 ms, MatMul/PSA 35,5 ms, Conv2D 32,0 ms, DepthwiseConv 3,2 ms, TABLE ≈ 0,
  `notes/2026-12-19-vela-placement.md`) est une répartition au prorata des cycles, et la carte ne mesure que le total
  du détecteur. Il faudrait une trace NPU par couche sur la carte (compteurs PMU de l'Ethos-U) pour trancher.
- Borne : au 512, l'écart total est +2,8 ms. Même s'il était entièrement dû aux Rescale (22,8 → 25,6 ms, +12 %), le gain
  estimé de 14 ms deviendrait ~15,7 ms. Il faudrait des erreurs de signes opposés et grandes entre familles (qui se
  compensent exactement sur trois tailles) pour que le gain disparaisse.

## Conclusion

**Oui, probablement** : un gain estimé sur les Rescale se retrouvera sur la carte avec un facteur de correction
≈ 1,0 (plage raisonnable 0,9 à 1,1, soit −12,6 à −15,4 ms pour L1+L2). Réserves : trois points seulement, un graphe
modifié change la répartition mémoire, et l'erreur par famille n'est pas observable. À confirmer par une mesure
carte du prototype avant de l'adopter.
