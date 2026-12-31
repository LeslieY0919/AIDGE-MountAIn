# Affichage de l'image N-1 pendant le NPU (cycle 81, branche `exp/affichage-sous-npu`)

Piste 1 de [l'audit de la boucle HP](2026-12-19-audit-boucle-hp.md). Option CMake `-DDUAL_DRAW_UNDER_NPU` (OFF par défaut).

## Mécanisme
- `cpp/pipeline_dual/npu_hook.c` : définition forte de `ethosu_semaphore_take()` (la version du SDK est `weak`, SDK intact).
  Elle exécute le travail armé par l'application (`g_dual_npu_work`), une seule fois, puis reprend la boucle `__WFE()`
  d'origine (même sémaphore, même compteur).
- `g_dual_npu_skip = 1` : le premier `take` après l'armement est la réservation du pilote (`ethosu_reserve_driver`,
  avant le lancement du NPU) ; le travail part au second, l'attente de fin (`ethosu_wait`), NPU déjà lancé.
- `cpp/detector_runner/main.cpp` : `draw_frame(rgb, g_chain…)` et `draw_stats` déplacés dans le crochet ; `draw_ms`
  mesuré dans le crochet, `npu_ms` mesuré comme avant. Le tampon `rgb` et `g_chain` (N-1) sont inchangés pendant le NPU.

## Mesures (MESURÉ, HP `1bf2f0af9493a16f`, HE v4 `fd378a57…`, scène vide, 40 lectures J-Link)
| | v4 (référence) | draw sous NPU |
|---|---|---|
| tour | 164,1 ms | **146,1 ms** (6,78 img/s) |
| détecteur (`npu_ms`) | 104 ms | 104,0 ms (pas de contention de bus visible) |
| affichage | 17–18 ms sur le chemin | 19 ms, masqués par le NPU |
| `hp_stalls` / `hp_dropped` | 0 / 0 | 0 / 0 |

- Gain −18,0 ms (visé −17 à −19). Critère `loop_ms` ≤ 147 tenu.
- Rejeu 48 images (`artifacts/res/rejeu_fond12_c81_draw.json`, `comparer_fond12_c81_draw.json`, réf. TOSA fond12 m = −8) :
  58/58 décisions de rejet et espèces, codes 54/58 (inchangé), 2 rejetées des deux côtés.
- Affichage vérifié par lecture de `g_framebuffer` par J-Link (image + bandeau « NPU 104 ms, 6.8 FPS » corrects ;
  capture `_captures/affichage-sous-npu_480x800.png`, non versionnée).
- Non fait : selftest 5 animaux (l'affichage sous NPU n'y change que la durée du dessin, pas le chemin HE).
- Léger écart d'affichage : le bandeau montre le `fps` de l'image précédente (calculé après le dessin).

## Verdict
Adoptable : −18 ms, sortie inchangée. Retour à la v4 par défaut (option OFF). La carte est remise sur la v4
(HP `137a31c8…`). Images HP de l'essai : `build/pipeline_dual_hp_draw/` (non archivées).

## Étape 0 du plan double tampon (cycle 83) : le travail ne part pas à la réservation
Déjà tenu par la v2 : `g_dual_npu_skip = 1` est posé par `main.cpp` avec le drapeau ; `npu_hook.c` laisse passer le
premier `ethosu_semaphore_take` (réservation du pilote, avant le lancement) et n'exécute le travail qu'au second
(`ethosu_wait`, NPU lancé). Preuve par la mesure : `npu_ms` 104 (si le dessin partait avant le lancement, il s'ajouterait).
Mesure v2 : tour 145,8 ms, 6,76 img/s, `draw_ms` 19, stalls/drops 0 ; rejeu `rejeu_c81_draw.json` 58/58 décisions et espèces.
Option : `-DDUAL_DRAW_UNDER_NPU=ON`, défaut OFF (build sans option = v4). Latence d'affichage : inchangée (N−1 déjà
affiché avant), seul le dessin passe sous le NPU.
