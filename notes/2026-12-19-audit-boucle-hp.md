# Audit de la boucle HP : ce qui peut se recouvrir ou disparaître

Agent 09 (audit code), cycle 80, 2026-12-19. Lecture seule : aucun code, firmware ni modèle modifié, carte non
touchée. Suite de [2026-12-19-audit-chemin-hp.md](2026-12-19-audit-chemin-hp.md) (point 7, ici détaillé) et de
[2026-12-19-spec-capteur-reduit.md](2026-12-19-spec-capteur-reduit.md).

Tous les gains sont **[POSÉ]** : estimés à partir des mesures existantes, à confirmer sur la carte.
`SDK` = `external/organisateur/alif_aidge_sdk` ; `HAL` = `SDK/third_party/mlek/camera/source/alif/source` ;
`DRV` = `SDK/third_party/ethos-u-core-driver/src`.

## Références (MESURÉ)

- v3 : tour 169,6 ms = capture 34 (dont redimensionnement Helium 32,85) + prétraitement 9 + NPU 104 + affichage 17
  + reste ~4.
- v4 (essai, `exp/helium-pretraitement`, `rgb_image` en DTCM) : tour 163,4 ms, prétraitement ~3 ms.
- 5 animaux (v2) : recadrage HP 23,9 ms, HE 88 ms.

## Résumé

La boucle est strictement en série (`cpp/detector_runner/main.cpp:223-322`) et le M55 **dort** pendant les 104 ms
du NPU. Environ 55 ms de travail CPU par tour (affichage 17, redimensionnement 33, texte et console ~2 à 4) ne
dépendent pas du résultat de l'inférence en cours et peuvent passer sous le NPU. Le tour tomberait de 163,4 ms à
**~110 ms** (9 img/s), **sans changer un seul pixel** : même redimensionnement, même prétraitement, mêmes rejeux.
Après cela, le NPU pèse 95 % du tour : le reste du gain est chez l'agent 03 (modèle).

## Réponses aux cinq questions

### 1. Le M55 peut-il travailler pendant que le NPU calcule ? Oui.

- `g_runner.invoke()` (`main.cpp:254`) → `interpreter_->Invoke()` (`SDK/runtime/model_runner.cpp:62`) → noyau TFLM
  → `ethosu_invoke_v3()` (`SDK/third_party/tflite-micro/tensorflow/lite/micro/kernels/ethos_u/ethosu.cc:152`).
- `ethosu_invoke_v3()` = `ethosu_invoke_async()` puis `ethosu_wait(drv, true)` (`DRV/ethosu_driver.c:730-743`).
- L'attente n'est **pas** une attente active : `ethosu_semaphore_take()` boucle sur `__WFE()` jusqu'à l'interruption
  du NPU (`DRV/ethosu_driver.c:234-250`, donnée par `ethosu_irq_handler`, `:391-403`). Le cœur dort 104 ms.
- Un mode asynchrone existe dans le pilote (`ethosu_invoke_async()` `:625` + `ethosu_wait(drv, false)` `:539-553`),
  mais TFLM appelle la version bloquante et lit les sorties au retour : l'utiliser demanderait de modifier le noyau
  TFLM. **À écarter.**
- Le bon crochet : `ethosu_semaphore_take()` est déclarée `weak`. Une définition forte dans l'application la
  remplace à l'édition de liens, sans toucher au SDK ni à TFLM. Elle est appelée **après** le lancement du NPU
  (`ethosu_wait`, `:560`). Elle exécute le travail du tour, puis reprend la boucle `__WFE()` d'origine.
- Piège 1 : `ethosu_inference_begin()` (faible aussi) ne convient pas, elle est appelée **avant**
  `ethosu_dev_run_command_stream()` (`:380` contre `:383`) : y travailler retarderait le NPU. Elle est de plus déjà
  définie par le kit (`SDK/third_party/mlek/npu/ethosu_profiler.c:208`).
- Piège 2 : `ethosu_semaphore_take()` sert aussi à réserver le pilote (`:309`, `:752`) avec la même constante de
  délai (`ETHOSU_SEMAPHORE_WAIT_INFERENCE` = `WAIT_FOREVER`, `ethosu_driver.h:44-47`). Armer le travail par un
  drapeau de l'application posé juste avant `invoke()`.
- Le cache de données reste actif pendant l'inférence : `platform_ethosu_inference_begin()` ne touche que la flash
  OSPI (`SDK/third_party/mlek/platform/source/platform_drivers.c:811-826`, `:846-849`), sans effet avec un modèle
  en MRAM.

### 2. Capture : la trame arrive seule, les 34 ms sont du calcul.

- La capture est matérielle : `camera_start()` (`HAL/camera.c:288`, `:314`) lance `CaptureFrame` en mode
  instantané ; le CPI écrit `raw_image` en SRAM0 sans CPU. Elle se recouvre **déjà** avec le prétraitement et le
  NPU, car elle est relancée en `main.cpp:230`.
- `hal_camera_get_captured_frame()` (`HAL/hal_camera_alif.c:214-229`) : attente `__WFE` de la trame (`:200-202`),
  puis `SCB_CleanInvalidateDCache()` (`:224`), puis `get_image_data()` (`:225`), remplacée par notre
  redimensionnement (`cpp/pipeline_dual/camera_wrap.c:20-31`).
- Répartition des 34 ms : **redimensionnement 32,85 ms (calcul, MESURÉ par `tprof3`)** ; le reste, ~1,2 ms, couvre
  l'attente, le vidage du cache et `camera_start()` (qui renvoie un ordre I2C de démarrage au capteur à chaque
  trame : `Driver_CPI.c:491-497`, `MT9M114_Camera_Sensor.c:1610-1625`). **Attente de trame ≈ 0** : lancée ~130 ms
  plus tôt, la trame est finie depuis longtemps (33 à 66 ms à 30 img/s [POSÉ]).
- Conséquence non mesurée par `e2e_us` : la trame traitée est **vieille de 100 à 133 ms** quand le NPU démarre
  [POSÉ, calcul : lancée à T, finie à T+33..66, NPU suivant à T+166].
- Où part le calcul [POSÉ, décompte des opérations] : ~50 cycles par pixel de sortie. La passe horizontale
  (`cpp/pipeline_dual/camera_resize.cpp:83-105` : 2 lectures groupées, 6 multiplications et 3 écritures dispersées
  pour 4 pixels) pèse ~23 ms ; la passe verticale (`:161-167`, 4 octets par itération) ~8 ms. L'identité à l'octet
  avec le SDK impose des poids sur 14 bits, donc des voies de 32 bits.

### 3. Affichage : ni DMA ni HE, mais sous le NPU.

- Il n'y a pas de transfert à déléguer : le CDC200 balaie seul `g_framebuffer` (`SDK/runtime/board.cpp:27-28`,
  `:41`). Les 17 ms sont une **conversion** RGB888 → RGB565 écrite par le CPU
  (`SDK/runtime/display_draw.cpp:73-91`, appelée en `main.cpp:149`). Un DMA ne convertit pas.
- Sur le HE : **à écarter**. En v4, `rgb_image` est en DTCM, privée au HP (illisible du HE) ; le HE tourne à
  160 MHz (17 ms → ~42 ms) et il est déjà pris 88 ms avec 5 animaux.
- `draw_frame()` dessine les boîtes et espèces de `g_chain` (image N−1), pas celles de l'inférence en cours
  (`main.cpp:278-282`) : l'affichage **ne dépend pas** du NPU en cours et peut passer dans le crochet (piste 1).
- Rappel : une couche RGB888 lue directement par le CDC200 supprimerait le blit (note précédente) ; inutile si la
  piste 1 est faite.

### 4. Copies, invalidations, attentes

| Emplacement | Constat | Poids [POSÉ] |
|---|---|---|
| `main.cpp:254` | M55 endormi pendant tout le NPU | 104 ms par tour : pistes 1 à 3 |
| `cpp/pipeline_dual/dual_hp_publish.cpp:34-38`, `:139` ; `cpp/pipeline_dual/main_he.cpp:106` | FNV-1a octet par octet sur chaque imagette, côté HP puis côté HE | 5 imagettes de 49 152 o à 4-5 cycles/o : ~2,5 ms HP, ~6 à 8 ms HE (piste 4) |
| `main.cpp:301` (`draw_stats`, `:126-139`) ; `main.cpp:304-321` | 2 `snprintf` flottants + 2 lignes de texte à chaque tour, hors `draw_ms` ; console une image sur 16 | ~1 ms par tour ; ~13 ms sur 1 tour sur 16 si l'UART est bloquante (gigue) |
| `HAL/hal_camera_alif.c:224` ; `SDK/third_party/mlek/npu/ethosu_cpu_cache.c:91`, `:114` | 3 opérations sur **tout** le cache de données par tour | ≤ 0,2 ms au total (1 024 lignes) : ne pas y toucher |
| `main.cpp:259`, `dual_hp_publish.cpp:41`, `:91`, `:128` | `map_outputs`, copies de `DualChain` (368 o), `memset` | quelques µs : rien à gagner |
| `HAL/hal_camera_alif.c:200-202` | pas d'attente réelle (trame déjà là), mais trame vieille de 100 à 133 ms | latence, pas tour (piste 5) |

Aucune copie d'image entière évitable ne reste dans la boucle : le redimensionnement lit la trame en place, le
prétraitement écrit directement le tenseur d'entrée.

### 5. Mémoire pour un double tampon

Lu dans l'image v3 (`arm-none-eabi-nm`), `cpp/pipeline_dual/dual.cmake:11-13`, `:33-34` et
`SDK/linker/AE722F80F55D5-RTSS-HP.ld:165-175`.

| Zone (fenêtre du HP) | Occupation v3 | Libre |
|---|---|---|
| SRAM0 `0x02000000`–`0x02340000` (3,25 Mio) | `raw_image` 1 843 200 o, `rgb_image` 786 608 o, `g_framebuffer` 768 000 o | **10 048 o** |
| SRAM1 `0x08000000`–`0x08200000` (2 Mio) | arène 2 Mio (1 840 800 o occupés) | 0 ; le HE tient `0x08200000`–`0x08280000` |
| DTCM (1 Mio, privée au HP) | jusqu'à `0x2001FE88` (tas compris), pile dès `0x200F8000` | **885 112 o** |

- Un second tampon RGB 512 (786 432 o) ne tient **que** dans la DTCM en v3. En v4, `rgb_image` est déjà en DTCM
  (98 Ko restants) et la place libérée en SRAM0 (786 608 o à `0x021C2000`) accueille le second tampon : **un
  tampon en DTCM, un en SRAM0**, sans rien retirer. Les tours pairs et impairs n'auront pas le même coût de
  lecture (SRAM0 en *write-through*, quelques ms d'écart [POSÉ]).
- Réduire l'arène (2 Mio → 1 843 200 o) ne libère que 254 Ko : inutile ici.
- Second tampon d'écran (768 000 o, fin du déchirement) : ne tient nulle part tant que `raw_image` fait 1,84 Mo. Il
  tiendrait après la phase 2 du capteur réduit (1,3 Mo libérés en SRAM0).
- SRAM6 à SRAM9 : 7 à 9 fois plus lentes en écriture (AGENTS.md), à exclure pour un tampon chaud.
- `scripts/board/dual_mem_check.py` exempte les TCM (`:24`) et compare les sections HP et HE : un tampon de plus
  dans la fenêtre SRAM0 du HP passe ; un dépassement de `0x02340000` échoue dès l'édition de liens.

## Pistes classées par gain sur le tour [POSÉ]

Coût : F ≤ 1 jour, M = 2-3 jours. Base : v4 à 163,4 ms, scène vide. Toutes reviennent à l'agent 02.

| # | Piste | Lignes | Mécanisme | Gain [POSÉ] | Coût | Risque | Mesure carte qui valide |
|---|---|---|---|---|---|---|---|
| 1 | **Affichage sous le NPU** | `main.cpp:254`, `:282`, `:301`, `:304-321` ; `DRV/ethosu_driver.c:234-250` | `ethosu_semaphore_take` forte dans `cpp/pipeline_dual/` : drapeau armé avant `invoke()`, puis `draw_frame(rgb, g_chain…)`, `draw_stats`, console, puis boucle `__WFE`. Un seul tampon suffit : `rgb` n'est pas modifié pendant le NPU | **−17 à −19 ms** (→ ~145 ms) | F, ~40 lignes, aucune mémoire | contention de bus CPU/NPU (NPU en SRAM1 et MRAM, blit en SRAM0) ; espèces affichées avec un tour de retard de plus quand le HE n'a pas répondu au début du tour | `lire_dual.py` : `loop_ms` ≤ 147, **`npu_ms` = 104 inchangé** (sinon contention), `hp_stalls`/`hp_dropped` 0 ; rejeu 48 : 58/58 |
| 2 | **Double tampon RGB + redimensionnement N+1 sous le NPU N** | `main.cpp:226-230` ; `SDK/runtime/board.cpp:63-70` ; `HAL/hal_camera_alif.c:149`, `:165-176`, `:214-229` ; fragment de liens comme `cpp/pipeline_dual/dual_shared.ld` | dans le crochet, après l'affichage : `camera_wait()` vers le tampon de l'image suivante (`hal_camera_set_buffer()` alterne DTCM / SRAM0), puis `camera_start()`. Le tampon courant reste intact pour le recadrage après le NPU | **−33 ms** de plus (→ ~112 ms, 8,9 img/s) | M | travail CPU sous le NPU 50 ms sur 104 : marge large ; tampons de vitesses différentes ; `verif_redim.py` et le point d'arrêt du rejeu (R0 = tampon courant, `main.cpp:248`) à adapter ; contention | `loop_ms` ≤ 115, `npu_ms` 104 ; `verif_redim.py` : 0 octet d'écart ; rejeu 48 : 58/58 décisions, codes 54/58 ; 0 stall sur 5 animaux (selftest) |
| 3 | **Recadrage des imagettes N sous le NPU N+1** | `cpp/pipeline_dual/dual_hp_publish.cpp:126-150` ; `main.cpp:271` | scinder `dual_publish` : file et décision après le décodage ; recadrage + `box.publish` en tête du crochet suivant, avant que le redimensionnement ne réécrive ce tampon (ordre : recadrage, affichage, redimensionnement = 74 ms sur 104) | **−24 ms avec 5 animaux** (tour ~134 → ~112) ; 0 sur scène vide | M, après la piste 2 | `e2e_us` +3 ms (le recadrage part après le prétraitement suivant) ; ordre des tampons à ne pas inverser | selftest 5 animaux : `loop_ms`, `e2e_us` ≤ 335, `hp_crop_us`, espèces identiques à la référence TOSA |
| 4 | **Hachage des imagettes hors du chemin nominal** | `dual_hp_publish.cpp:34-38`, `:139-140` ; `main_he.cpp:106` | FNV-1a gardé pour le rejeu et les essais (`g_dual_drain`, option), ou remplacé par une somme Helium | **−2,5 ms HP et −6 à −8 ms HE avec 5 animaux** (`e2e_us` −9 ms) ; 0 sur scène vide | F | perte du contrôle d'intégrité HP → HE en nominal (aucune erreur relevée à ce jour) | selftest 5 animaux : `hp_crop_us` 23,9 → ~21 ms, HE 88 → ~81 ms |
| 5 | **Trame fraîche** (latence, pas tour) | `main.cpp:230` ; crochet de la piste 2 | lancer la capture juste avant `invoke()` et redimensionner cette trame dans le même crochet (fin au pire à 66 + 33 = 99 ms sur 104) | tour 0 ; **âge de la trame 100-133 → 41-74 ms** | F après la piste 2 | marge de 5 ms : un dépassement allonge le tour d'autant ; durée réelle d'une capture non mesurée | mesurer d'abord `camera_start` → `image_received` (compteur lu par J-Link) ; puis `loop_ms` inchangé |

### Articulation avec les autres pistes

- **Capteur réduit** (−28 ms) : il vise les mêmes 33 ms que la piste 2. Après la piste 2, il ne rapporte plus rien
  sur le tour ; il garde son intérêt mémoire (1,3 Mo de SRAM0) et la piste 5 devient sans risque de marge. La
  piste 2 ne change aucun pixel et n'a donc aucun rappel à revalider : **la faire d'abord.**
- **Blit Helium** (−13 ms, note précédente) et redimensionnement plus rapide : 0 ms sur le tour une fois sous le
  NPU. Utiles seulement si le travail caché dépasse 104 ms, ce qui n'est pas le cas (74 ms au pire).
- **Recadrage Helium** (−17 ms avec 5 animaux, note précédente) : concurrent de la piste 3, plus simple si la
  piste 2 n'est pas faite.
- Ordre conseillé : 1 (essai d'un jour, qui mesure aussi la contention), puis 2, puis 4, puis 3 et 5.

## Écarté

- Mode asynchrone du pilote Ethos-U ; crochet `ethosu_inference_begin` ; affichage par DMA ou sur le HE (voir
  questions 1 et 3).
- Vidages de cache globaux : ≤ 0,2 ms par tour.
- Prétraitement de l'image N+1 sous le NPU : il faudrait un second tampon d'entrée et une copie, pour 3 ms.

## Limites de cet audit

- Aucune mesure nouvelle : les durées « sous le NPU » supposent que le M55 et le NPU ne se gênent pas sur le bus.
  La piste 1 est l'essai le moins cher pour le savoir.
- La durée d'une capture instantanée (33 à 66 ms) est déduite de la cadence du capteur, pas mesurée.
- Les coûts du hachage et du texte sont des décomptes de cycles, pas des mesures.
- Le tour à 5 animaux après les pistes 1 et 2 (~134 ms) est un calcul : 3 + 104 + 24 + 3, avec le recadrage
  mesuré en v2.
