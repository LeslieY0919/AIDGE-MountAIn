# Détecteur 512 : 105 ms en scène vide, 117 ms sur l'image selftest (cycle 121)

## Ce que mesure `npu_ms` / `detecteur_ms`

`detecteur_ms` de `lire_dual.py` = `g_chain.detect_us` = durée de `g_runner.invoke()` (`cpp/detector_runner/main.cpp`).
Depuis la v5/v6, `invoke()` **englobe** le travail exécuté sous le NPU par `npu_hook.c` : capture et redimensionnement
de l'image N+1 (~34,8 ms) puis affichage N-1 (~19,5 ms), soit ~54 ms (`dt.hook_us`). Ce travail dure moins que le NPU
(`dt.depasse` = 0), donc il ne rallonge pas `invoke()` par débordement. Le recadrage des imagettes (23,8 ms) est
dans `dual_run_chain`, **avant** le chronomètre : il n'y entre pas.

## Chiffres

| Cas | Détecteur | Tour | Source |
|---|---|---|---|
| v2, selftest 5 animaux, séquentiel (2026-12-16) | 104,9 | 216,3 | `20261216-111507-bi-coeur` |
| v2, scène vide | 104,0 | 183,1 | `20261216-111508-bi-coeur` |
| v6.3, scène vide | 105 | 109,65 | `20261219-195029-bi-coeur` |
| v6.2, selftest 5 animaux | non relevé | 151,1 | `20261219-173033-bi-coeur` |
| **v6.3, selftest 512 (HP `f1a61e38`), 5 boîtes** | **117,25** (112–118) | 153,97 | `20261220-005147-detecteur-selftest` |
| sans double tampon ni affichage sous NPU, selftest (HP `e7098d8a`) | **106,85** (104–107) | 195,5 | `…-detecteur-selftest-2` |
| Rapide 416, scène vide | 70,08 | 79,75 | `20261219-204703-annexe-rapide` |

L'écart est donc réel : +12 ms sur le selftest avec le travail sous NPU, alors que le même selftest sans ce travail
ne donne que +2 ms sur la scène vide (HE actif), et que la scène vide avec ce travail donne +1 ms (HE au repos).
Le 416 selftest n'a pas de valeur de détecteur enregistrée (seul le tour : 94,8 contre 79,75 ms).

## Hypothèses

Écartées :
- **Dessin de plus de boîtes** : `draw_ms` passe de 18 à 19,5 ms ; le travail reste à 54 ms, très en dessous des 105 ms
  du NPU. Aucun débordement.
- **Recadrage** : hors du chronomètre.
- **HE seul** : détecteur 106,85 ms avec HE actif et sans travail sous NPU, contre 104,9 en v2.
- **Travail sous NPU seul** : 105 ms en scène vide avec ce travail.

Retenue **[POSÉ], non isolée** : contention d'accès mémoire quand les trois agents sont actifs ensemble, NPU du HP
(poids en MRAM, activations en SRAM), NPU du HE (poids et arène) et M55-HP qui redimensionne (lecture de `raw_image`
de 1,8 Mio) puis dessine. Aucun des deux seuls ne dépasse +2 ms ; leur conjonction donne +12 ms. L'effet se voit sur le
NPU, pas sur le travail du M55 (54,4 ms contre ~52,5 ms en scène vide).

Non tranché : la part de la capture et celle de l'affichage. L'essai « affichage seul sous NPU » (v5, `-DDUAL_DOUBLE_TAMPON=OFF
-DDUAL_DRAW_UNDER_NPU=ON`) a été flashé mais sa lecture a été perdue : l'agent 02 a reflashé la carte entre le flash et
la lecture ; les valeurs (aberrantes) ont été écartées. Le build existe : `build/dual_c100_st_off`.

## Conséquence

Sans effet sur le tour : le NPU est le chemin critique et le HE classe à peine en dessous (e2e inchangé). Le « 118 ms » n'est
**pas** un temps NPU intrinsèque plus long : c'est `invoke()` ralenti de ~11 ms par le trafic concurrent. Un chiffre de
détecteur à citer pour une chaîne avec animaux : 117 ms (MESURÉ, v6.3 selftest 5 animaux).

## Pour trancher (une mesure)

Relancer l'essai v5 : flasher `build/dual_c100_st_off` (déjà configuré ainsi) avec le HE v6.3, lire `lire_dual.py` **dans la
même commande verrouillée**, puis remettre la v6.3 (`artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/`).
Si le détecteur reste ≈ 107 : la capture/redimensionnement est le facteur d'interaction ; si ≈ 117 : l'affichage.

## État de la carte

Non restaurée par moi : l'agent 02 la tient (piste 38) avec HP selftest `df754a88…` + HE v6.3 `4c812b8d…`. Restaurer la
v6.3 par défaut (HP `0183bb0d…`) serait écraser son essai.

## Verdict (cycle 124, MESURÉ)

Essai v5 (`build/dual_c100_st_off` : affichage sous NPU, sans double tampon, HE v6.3, selftest 512, 40 lectures dans une seule
commande verrouillée, `artifacts/res/c124_st512_v5_affichage.json`) : `invoke()` **110,56 ms** (106–111), `draw_ms` 17, tour
182,4 ms, e2e 298 ms, HE 82,8 ms, stalls/drops 0.

| Variante (selftest 512) | `invoke()` | écart au séquentiel |
|---|---|---|
| ni double tampon ni affichage sous NPU | 106,85 | – |
| affichage seul sous NPU (v5) | 110,56 | +3,7 |
| capture + affichage sous NPU (v6.3) | 117,25 | +10,4 |

Les deux travaux gonflent `invoke()`, la **capture/redimensionnement pèse le plus** (~6,7 ms de plus, deux tiers) ; l'affichage
seul n'en ajoute que 3,7. Contention mémoire compatible, mais elle reste [POSÉ] (non isolée). Le chiffre de la vidéo reste 117 ms.

Carte remise sur la v6.3 (HP `0183bb0d…`, HE `4c812b8d…`), confirmé par `carte.py statut`. Au départ elle portait le HP selftest
DEFAUT=ON de 02 (`df754a88…`) + HE v6.3, pas la v6.4 : v6.3 remise par la consigne.
Archive vidéo : `artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/selftest/`.
