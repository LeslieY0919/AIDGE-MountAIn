# Seuil du détecteur (0,25 ou 0,15) avec le rejet du fond — 2026-12-19 (PC)

Détecteur 512 int8 (`exp-resolution-2026-12-16-sq512`, réduction caméra), classifieur `fond12` int8 (miroir, marge −8),
référence TOSA, sans carte. Script : `scripts/detector/seuil_et_rejet.py` (chiffres : `artifacts/res/seuil-rejet.json`).
Un JSON par seuil : `eval_camera_traps.py --classifier exports/npu/fond12-2026-12-16-he --miroir --conf <s> --camera`
(Missouri 1 006) et `sdk_eval_chain.py --max-per-class 5 --miroir --conf <s>` (rejeu 48, mêmes 48 images que la carte).
Le « sans rejet » redonne exactement les chiffres de l'agent 03 (549/685, 63/97, 81/329 ; 561/685, 64/97, 112/329) et
ceux de la carte (rejeu 48 : 0,8958 / 0,907 / 0,8125).

| | seuil 0,25 | seuil 0,15 |
|---|---|---|
| Missouri, animaux retrouvés, sans rejet → avec rejet | 549 → **433** /685 | 561 → **434** /685 |
| dont 24–48 px | 63 → 40 /97 | 64 → 41 /97 |
| images vides signalées | 81 → **28** /329 | 112 → **38** /329 |
| boîtes « animal » par image (Missouri, avant → après rejet) | 0,705 → 0,491 | 0,792 → 0,517 |
| rejeu 48 : animal retrouvé / chaîne, après rejet | 0,875 / 0,8125 | 0,8958 / 0,8333 |
| rejeu 48 : espèces justes perdues par le rejet | 0 | 0 |

## Lecture

- Après rejet, le seuil 0,15 ne gagne qu'**1 animal** sur 685 (et 1 sur 97 entre 24 et 48 px), contre **+10 images vides
  signalées** (38 contre 28). Les 12 animaux gagnés avant rejet (561 − 549) sont presque tous rejetés derrière : ce sont
  des détections de faible score que `fond12` écarte. Le seuil 0,15 **ne domine pas** sur Missouri.
- Rejeu 48 : +1 image (0,8333 contre 0,8125), aucune espèce juste perdue. Une image sur 48 ne pèse pas face à Missouri.
- Réserve : Missouri a des espèces que `fond12` ne connaît pas (cerfs, ratons laveurs…) ; le rejet y coûte 116 animaux
  (549 → 433), ce qui est une mesure hors domaine, pas celle du terrain alpin (le banc d'adoption de `fond12` est
  WSU/Missouri avec les imagettes alpines). La comparaison entre seuils reste valable (même rejet des deux côtés).

## Recommandation

**Garder 0,25.** Un changement ne se justifierait que si l'on privilégie le rappel au prix de fausses alertes sur images
vides (+36 % d'images vides signalées après rejet pour +0,2 % d'animaux).

## Si l'on voulait 0,15 (non codé)

- Le seuil n'est pas dans le C++ : il est écrit dans `model_io.json` de l'export (`params.conf_threshold`, défaut 0,25
  de `scripts/npu/sdk_eval_detector.py --conf`) et relu par `cpp/yolov10_decode` (`cfg.conf_threshold`, REQ-010). Il
  suffit de réexporter le détecteur avec `--conf 0.15` (même modèle, mêmes poids) puis de régénérer ; HP seul à reflasher.
- Coût HE : au plus 5 détections par image (`DETECTION_MAX_DET`). Boîtes moyennes par image (Missouri) 0,705 → 0,792
  (+12 %) envoyées au HE ; ~16 ms par boîte (HE avec miroir) soit ~1,4 ms/image en moyenne ; pire cas inchangé (5).
