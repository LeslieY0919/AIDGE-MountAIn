# Double tampon RGB : étapes 1 à 6 implémentées (cycle 85, sans la carte)

Branche `exp/double-tampon`. Suite de [2026-12-19-plan-double-tampon.md](2026-12-19-plan-double-tampon.md), adapté à la v5.

- Option CMake `-DDUAL_DOUBLE_TAMPON=ON` (OFF par défaut) : exige `DUAL_DRAW_UNDER_NPU=ON`, `DUAL_FAST_RESIZE=ON`,
  `DUAL_RGB_DTCM=OFF`. Build : `cmake -S cpp/pipeline_dual -B build/pipeline_dual_hp_dt -G Ninja -DALIF_SUBSYSTEM=HP
  -DTARGET_BOARD=AppKit-e7 -DALIF_CAMERA_MODULE=MT9M114 -DDUAL_DOUBLE_TAMPON=ON`.
- Fichiers : `cpp/pipeline_dual/{rgb_b_dtcm.ld, double_tampon.hpp, double_tampon.cpp, host_test_double_tampon/}`,
  `tests/check_double_tampon_cpp.py`, modifiés `npu_hook.c` (`dual_npu_fini`, sous `#ifdef`), `CMakeLists.txt`,
  `cpp/detector_runner/main.cpp`, `scripts/board/lire_dual.py` (champs `dt_*`).
- Mesures de build (PC) : OFF = HP `1bf2f0af9493a16f…`, 2 028 928 o, identique à la v5 (build reproductible).
  ON = HP `b5795aae368d8274…`, 2 029 632 o. `dual_mem_check.py` OK. `g_dual_rgb_b` en DTCM 0x20002160 (786 432 o),
  `rgb_image` inchangé (0x021C2000), marge DTCM `__StackLimit` − `__HeapLimit` = 98 600 o ; SRAM0 inchangée.
- Écarts au plan : (1) étape 0 déjà faite par `g_dual_npu_skip` (conservée, pas la condition `count == 0`) ;
  `dual_npu_fini` s'appuie sur `s_inference` posé autour de `work()`. (2) Pas de `DUAL_CROP_UNDER_NPU`,
  `DUAL_DT_MESURE_CAPTURE`, `DUAL_DRAW_SKIP_LATE` (hors périmètre 1–6) : les champs `draw_sautes`, `capture_us*` de
  `g_dt_stats` restent à 0. (3) Étapes 7–10 (replay_chain, verif_*) non faites : le rejeu J-Link ne marche pas
  tel quel (`R0` alterne entre deux tampons). (4) Le bandeau (`capture_ms`) vaudra ~0 : lire `loop_ms`.
- Avertissement ld (nouveau avec l'option ON) : `rgb_b_dtcm.ld:12 memory region 'DTCM' not declared`, comme avec
  `rgb_dtcm.ld` (script passé avant celui du SDK) ; le placement est correct (nm). Aucun avertissement de compilation
  dans nos fichiers.

## Étapes 7 à 10 (cycle 86) — résultats

**PC (étapes 7 à 9)** : `replay_chain.py` (paramètre `tampons`, image écrite dans les deux tampons, contrôle `R0` ∈ tampons
et alternance), `verif_redim.py` et `verif_preprocess.py` (deux tampons, `R0` lu à l'arrêt, erreur si un seul tampon vu)
adaptés selon le plan ; sans `g_dual_rgb_b` dans l'`.axf`, comportement inchangé. Le selftest n'a pas de changement de code.
`compileall` vert. Contrôle de non-régression sur la v5 : `replay_chain.py` adapté a rejoué les 48 images sur la v5 jusqu'au
bout (`artifacts/res/rejeu_fond12_c86_v5ctrl.json`) ; sa comparaison à la référence TOSA n'a pas été relue.

**Carte, image ON (HP `b5795aae…`, HE v2), scène vide, 40 lectures J-Link (MESURÉ, `artifacts/res/c86_dt_vide.json`)** :

| | v5 | double tampon ON |
|---|---|---|
| tour `loop_ms` | 145,5 | **109,9** (109 à 121) |
| `npu_ms` | 104 | 105 |
| prétraitement / affichage | 3 / 18 | 3 / 18 |
| `dt_cam_us` (capture sous NPU) | – | 34,5 ms |
| `dt_hook_us` | – | 53,3 ms ; `dt_attente_us` 0 ; `dt_depasse` 0 ; `dt_echecs` 0 |
| `hp_stalls` / `hp_dropped` | 0 / 0 | 0 / 0 |

`dt_tampons_distincts` = 2 : `R0` alterne bien (0x20002160 et 0x021C20B0 observés aux arrêts). Critères de tour tenus (≤ 115 ms, NPU ≈ 104).

**Validation sur la carte, image ON (cycle 88, MESURÉ, `artifacts/mesures/20261219-105911-bi-coeur.json`)** :

| Contrôle | Résultat |
|---|---|
| `verif_redim.py --n 4` (tampons 0, 1, 0, 1) | 0 octet différent sur 786 432, écart max 0 |
| `verif_preprocess.py --n 4 --inj 2` (4 trames, 2 injectées à 256 valeurs, deux tampons) | 0 octet différent, table identique |
| rejeu 48 images (`artifacts/res/rejeu_fond12_c88_dt.json`, comparé à fond12 marge −8 : `cmp_fond12_c88_dt.json`) | 58 boîtes, décisions 58/58, espèces 58/58, codes 54/58 (2 rejetées des deux côtés) : identique à la v5 |
| tour / `npu_ms` / stalls / drops (cycle 86) | 109,9 ms / 105 / 0 / 0 |

Selftest 5 animaux : non fait (demande de construire et flasher la variante `selftest/`).

**Causes du blocage du cycle 86 (établies)** :
1. **Déphasage des arrêts** : en double tampon, `get_image_data` (capture N+1) est appelé sous le NPU de N, donc entre deux
   `dual_run_chain`. Selon l'endroit où `h` arrête le cœur, le premier arrêt tombait sur l'un ou l'autre point ; les scripts
   lisaient alors `R0` au mauvais arrêt (`R0` = 0x200, la largeur). Correctif : calage de phase (un seul point d'arrêt d'abord,
   le second ensuite) dans `verif_redim.py` et `verif_preprocess.py`.
2. **`reset_dual.py` (reset J-Link du HE puis du HP) laisse le HP en faute** sur cette image : HP bloqué dans `FaultDump`
   (IPSR 7, pile dans `arm_ethosu_npu_init`), d'où « CPU not halted » et des compteurs à zéro. Même après 20 s de pause. Il faut
   **reflasher** (`carte.py flasher`, 70 s) : la carte démarre alors proprement et les scripts passent sans reset. À ne pas
   utiliser sur cette image ; non éclairci : le reset marchait-il sur la v5 ? (non retesté).
3. Passer `--hote` de `verif_redim.py` avec un chemin absolu (`$(pwd -W)/build/host_resize/host_resize.exe`) sous Windows.

Procédure qui marche : flasher, attendre ~15 s, puis `verif_redim`, `verif_preprocess`, rejeu, chacun seul, sans reset.

**Verdict : adoptable** (tour −35,6 ms, octet par octet identique à l'ancien code, rejeu 58/58 décisions et espèces, codes 54/58).
Carte laissée sur l'image ON (HP `b5795aae368d8274`, HE v2 `fd378a57…`).
