# Plan d'implémentation : double tampon RGB (piste 2) puis recadrage sous le NPU (piste 3)

Agent 09 (audit code), cycle 82, 2026-12-19. Lecture seule : aucun code, firmware ni modèle modifié, carte non
touchée. Suite de [2026-12-19-audit-boucle-hp.md](2026-12-19-audit-boucle-hp.md) (pistes 2 et 3). Ce plan est écrit
pour être suivi **pas à pas, dans l'ordre**, par un agent qui ne refait pas l'architecture : toutes les décisions
sont prises au §1, il ne reste qu'à recopier, compiler, mesurer.

- Tous les gains sont **[POSÉ]** tant qu'ils ne sont pas mesurés sur la carte.
- `SDK` = `external/organisateur/alif_aidge_sdk` ; `HAL` = `SDK/third_party/mlek/camera/source/alif/source` ;
  `DRV` = `SDK/third_party/ethos-u-core-driver/src`.
- Les numéros de ligne sont ceux de `clean-main` au commit `9caa502`. La piste 1 (`exp/affichage-sous-npu`, pas
  encore fusionnée) décale `cpp/detector_runner/main.cpp` : chaque patch donne donc aussi une **ancre de texte** à
  chercher. Partir de la branche qui contient la piste 1 fusionnée.
- Base de mesure : v4, tour 164,1 ms (capture 34 dont redimensionnement 32,85, prétraitement 3, NPU 104,
  affichage 17, reste ~4), MESURÉ.

## 1. Décisions figées (ne pas les rediscuter en codant)

| Sujet | Décision | Raison |
|---|---|---|
| Tampon A | celui du HAL, inchangé : `rgb_image.image_data`, SRAM0, `0x021C2000` + `0xB0` (en-tête TIFF) = `0x021C20B0` | lu dans l'image v4 (`arm-none-eabi-nm`) ; rien à déplacer |
| Tampon B | nouveau `g_dual_rgb_b[786 432]`, **DTCM**, section NOLOAD `.bss.dual_rgb_b` | seule zone libre : DTCM 885 112 o libres en v4, SRAM0 10 048 o |
| `DUAL_RGB_DTCM` | doit rester **OFF** avec le double tampon | deux tampons en DTCM ne tiennent pas (1 573 040 o) |
| Alternance | sans toucher au SDK : `hal_camera_set_buffer()` est publique (`SDK/third_party/mlek/camera/include/hal_camera.h:75`) ; ni `--wrap` de plus ni copie locale | `HAL/hal_camera_alif.c:165-176` |
| Adresse de A | apprise à la première capture (valeur rendue par `board::camera_wait`) | `rgb_image` est `static` dans le HAL |
| Crochet | celui de la piste 1 (`cpp/pipeline_dual/npu_hook.c`, pointeur `g_dual_npu_work`), **corrigé à l'étape 0** | voir §2 |
| Ordre du travail sous le NPU | 1. recadrage de l'image N−1 (piste 3) → 2. capture de N+1 (attente, redimensionnement, relance) → 3. `dual_poll` (piste 3) → 4. affichage de N | le recadrage doit lire son tampon avant que la capture ne le réécrive ; l'affichage lit le tampon courant, jamais réécrit, et c'est la seule tâche que l'on peut sauter (étape 15) |
| Recadrage différé (piste 3) | on diffère **toute** la seconde moitié de `dual_publish` (test `he_ready`, emplacement, recadrage, publication), recopiée telle quelle | aucun emplacement tenu d'un tour à l'autre : le reset du HE seul se traite comme aujourd'hui |
| Outils J-Link | ils ne devinent pas la parité : ils écrivent et relisent **les deux** tampons, et choisissent d'après `R0` relu | une session J-Link est un script figé, elle ne peut pas lire `R0` avant d'écrire |
| Options CMake (toutes OFF) | `DUAL_DOUBLE_TAMPON`, `DUAL_CROP_UNDER_NPU`, `DUAL_DT_MESURE_CAPTURE`, `DUAL_DRAW_SKIP_LATE` | le build sans option reste la v4 à l'octet |

Fichiers créés : `cpp/pipeline_dual/rgb_b_dtcm.ld`, `double_tampon.hpp`, `double_tampon.cpp`,
`host_test_double_tampon/host_dt.cpp`, `tests/check_double_tampon_cpp.py`. Fichiers modifiés :
`cpp/pipeline_dual/{npu_hook.c, CMakeLists.txt, dual_hp_publish.cpp, dual_chain.hpp}`,
`cpp/detector_runner/main.cpp`, `scripts/board/{replay_chain.py, verif_redim.py, verif_preprocess.py, lire_dual.py}`.

## 2. Alerte : le crochet de la piste 1 travaille avant le NPU (étape 0, à faire d'abord)

Lu dans le worktree de l'agent 01 (`cpp/pipeline_dual/npu_hook.c`, non commité le 2026-12-19) : le travail part au
**premier** appel de `ethosu_semaphore_take` qui suit l'armement. Or ce premier appel est la **réservation du
pilote**, faite avant le lancement du NPU :

- `SDK/third_party/tflite-micro/tensorflow/lite/micro/kernels/ethos_u/ethosu.cc:151` : `ethosu_reserve_driver()` ;
- `DRV/ethosu_driver.c:752` : `ethosu_semaphore_take(ethosu_semaphore, …)` ← premier appel, NPU pas lancé ;
- `ethosu.cc:152` → `ethosu_invoke_v3` → `ethosu_dev_run_command_stream` (`:383`) → `ethosu_wait` (`:560`) :
  `ethosu_semaphore_take(drv->semaphore, …)` ← second appel, NPU en marche.

Symptôme attendu sur la carte si ce n'est pas corrigé : `loop_ms` inchangé (~164), `npu_ms` ≈ 121 (104 + 17). **Ce
n'est pas de la contention de bus** : ne pas conclure que la piste 1 échoue.

**Étape 0 — `cpp/pipeline_dual/npu_hook.c`**, corps de `ethosu_semaphore_take`.

Avant (piste 1) :
```c
    void (*work)(void) = g_dual_npu_work;
    if (work) {
        g_dual_npu_work = 0;
        work();
    }
    volatile struct ethosu_semaphore_t *s = (volatile struct ethosu_semaphore_t *)sem;
```
Après :
```c
    volatile struct ethosu_semaphore_t *s = (volatile struct ethosu_semaphore_t *)sem;
    void (*work)(void) = g_dual_npu_work;
    // count == 0 : seule l'attente de l'inférence peut se présenter ainsi (ethosu_driver.c:560). La réservation du
    // pilote (:752) passe avant le lancement du NPU avec count == 1 : sans boucle d'attente, à count == 0 elle
    // bloquerait pour toujours.
    if (work && s->count == 0) {
        g_dual_npu_work = 0;
        s_inference = s;
        work();
        s_inference = 0;
    }
```
Et, au-dessus de la fonction :
```c
static volatile struct ethosu_semaphore_t *volatile s_inference;   // sémaphore de l'inférence pendant work()
// 1 si le NPU a déjà fini alors que work() tourne encore (le travail déborde)
int dual_npu_fini(void) {
    volatile struct ethosu_semaphore_t *s = s_inference;
    return s && s->count != 0;
}
```
- Test : build `-DDUAL_DRAW_UNDER_NPU=ON`, flash, `lire_dual.py`. Seuils : `loop_ms` ≤ 149, `npu_ms` 103 à 106,
  `draw_ms` 17 à 19, rejeu 48 : 58/58.
- Échec (`npu_ms` ≥ 115 avec `loop_ms` ~164) : le travail passe encore avant le NPU ; vérifier que la condition
  `s->count == 0` est bien dans le binaire flashé (`carte.py statut`, date du build). Échec (`npu_ms` 107 à 114 **et** `loop_ms` en baisse) : contention réelle, noter les deux chiffres et
  continuer (le gain net reste positif).

## 3. Budget de temps, et ce qui change si le NPU passe à 71 ms (Vela 5.2)

Travail caché sous le NPU (MESURÉ pour chaque poste, somme [POSÉ]) : recadrage 0 (scène vide) à 24 ms (5 animaux),
capture 34 ms (redimensionnement 32,85 + vidage du cache et relance ~1,2), affichage 17 à 19 ms.
Total : **53 ms** (scène vide), **77 ms** (5 animaux).

| Tour [POSÉ], ms | NPU 104 | NPU 71 |
|---|---|---|
| v4, tout en série | 164 (MESURÉ) | 131 |
| piste 1 | ~146 | ~113 |
| pistes 1 + 2, scène vide | **~112** | **~79** si la caméra suit, **~100** sinon (voir ci-dessous) |
| pistes 1 + 2, 5 animaux (recadrage après le NPU) | ~136 | ~103 |
| pistes 1 + 2 + 3, 5 animaux | ~112 (77 cachés < 104) | ~85 (77 cachés > 71 : débord de 6 ms), puis limité par le HE |

Verdict : **l'ordre reste rentable à 71 ms** dans tous les cas (−13 à −34 ms en scène vide, −18 ms à 5 animaux).
Mais à 71 ms le NPU n'est plus la seule borne ; trois nouvelles bornes apparaissent, à reconnaître par les
compteurs de `g_dt_stats` (étape 2) :

1. **La caméra.** Une seule trame brute (`raw_image`, 1,84 Mo) : la capture suivante ne peut être relancée qu'après
   le redimensionnement. Cycle de la caméra = durée d'une capture (33 à 67 ms [POSÉ, non mesuré]) + 34 ms. La
   caméra suit sans attente si `tour − 34 ≥ durée de capture` : vrai à 112 ms (78 ≥ 67), **faux à 79 ms**
   (45 < 67). Si le capteur tourne librement à 30 img/s, le tour se cale alors sur un multiple de 33,3 ms : 100 ms,
   car 34 ms > 33,3 ms font rater le début de trame suivant [POSÉ]. Signature : `attente_us` > 0 à presque tous
   les tours, `loop_ms` ≈ 100. **Quoi faire** : c'est le capteur réduit
   ([spec](2026-12-19-spec-capteur-reduit.md)) qui lève cette borne (34 → ~8 ms : la caméra tient 66,7 ms par
   trame, le NPU redevient la borne). À 104 ms le capteur réduit ne rapportait plus rien ; **à 71 ms il redevient
   la suite logique de la piste 2**. En attendant, garder la piste 2 : 100 ms reste mieux que 113.
2. **Le débord du travail** (5 animaux, 77 > 71). Signature : `depasse` > 0, `hook_us` > `npu_ms` − 2 ms.
   **Quoi faire** : étape 15 (`DUAL_DRAW_SKIP_LATE` : un affichage sur deux au plus est sauté quand le NPU a déjà
   fini ; reste caché 58 ms < 71). Le blit Helium de la note précédente (affichage 19 → ~6 ms) est l'autre remède.
3. **Le HE** (88 ms pour 5 imagettes > tour de 85 ms). Signature : `hp_stalls` > 0. Ce n'est pas un défaut : le
   tour se cale sur le HE (~88 ms). Remède : piste 4 de l'audit (hachage, −6 à −8 ms sur le HE).

Règle de décision après chaque mesure : une option est gardée si `loop_ms` baisse d'au moins 5 ms face au même
firmware sans elle ; sinon elle reste OFF et la mesure est enregistrée comme résultat négatif.

## 4. Chronogramme et invariants de propriété

Notations : `cur` = tampon de l'image N du tour ; `autre` = l'autre tampon ; `brute` = `raw_image`. Tour pair :
`cur` = A (SRAM0) ; tour impair : `cur` = B (DTCM).

| Instant du tour N | Code | `cur` (image N) | `autre` | `brute` | CPI (caméra) | NPU |
|---|---|---|---|---|---|---|
| P0 début | `dt_image_courante()` : rend `cur`, bascule l'indice | lecture seule | image N−1, morte (piste 2) ou à recadrer (piste 3) | trame N+1 en cours d'écriture ou finie | capture N+1 | repos |
| P1 | `dual_poll`, `dual_run_chain` (arrêt J-Link), prétraitement | **lu** (J-Link et `DUAL_SELFTEST_FEED` peuvent l'écrire ici, et seulement ici) | intact | idem | idem | repos |
| P2a `invoke()`, crochet | piste 3 : `dual_crop_pending()` | intact | **lu** (imagettes N−1) | idem | idem | calcule N |
| P2b crochet | `dt_capturer_suivante()` : attente de la trame, `SCB_CleanInvalidateDCache`, redimensionnement | intact | **écrit** (image N+1) | **lue** par le CPU | **au repos** | calcule N |
| P2c crochet | `board::camera_start()` | intact | image N+1 complète | rendue au CPI | capture N+2 | calcule N |
| P2d crochet | piste 3 : `dual_poll()` ; puis `draw_under_npu()` | **lu** (affichage) | intact | CPI | capture N+2 | calcule N |
| P2e | `__WFE` jusqu'à l'interruption du NPU | intact | intact | CPI | capture N+2 | finit N |
| P3 | décodage ; `dual_publish` : piste 2 = recadrage **lu** dans `cur` ; piste 3 = pointeur sur `cur` mémorisé | lu | intact | CPI | capture N+2 | repos |

Invariants (à recopier en commentaire dans `double_tampon.cpp`) :

- **I1** — `board::camera_start()` n'est appelée qu'après la fin du redimensionnement, dans la même fonction : le
  CPI n'écrit jamais `raw_image` pendant que le CPU la lit.
- **I2** — un tampon RGB n'est écrit que par le redimensionnement, et c'est toujours `g_buf[g_w]` avec
  `g_pret == false`.
- **I3** — le tampon rendu par `dt_image_courante()` n'est jamais écrit avant l'appel suivant de
  `dt_image_courante()` (hors J-Link et `DUAL_SELFTEST_FEED` en P1).
- **I4** (piste 3) — `dual_crop_pending()` est appelée **avant** toute écriture de `g_buf[g_w]` : en tête du
  crochet, en tête de `dual_drain`, en tête de `dual_publish`, et avant la capture synchrone de repli.
- **I5** — premier tour et échec de capture sous le NPU : `g_pret == false`, `dt_image_courante()` refait la
  capture synchrone d'avant. `g_dt_stats.sync` vaut 1 en régime normal.

## 5. Piste 2 — étapes de patch

### Étape 1 — fragment de liens `cpp/pipeline_dual/rgb_b_dtcm.ld` (nouveau)

```ld
/*
 * HP, DUAL_DOUBLE_TAMPON : second tampon RGB du détecteur (.bss.dual_rgb_b, 786 432 o) en DTCM. Le premier reste
 * celui du HAL (rgb_image, SRAM0 0x021C2000). Même mécanisme que rgb_dtcm.ld : INSERT BEFORE .bss.sram0, avant le
 * motif *(.bss.*) du SDK. Section NOLOAD, hors table de mise à zéro : entièrement écrite avant d'être lue.
 */
SECTIONS
{
  .bss.rgb_b_dtcm (NOLOAD) : ALIGN(32)
  {
    KEEP(*(.bss.dual_rgb_b))
  } > DTCM
}
INSERT BEFORE .bss.sram0;
```
- Test (après l'étape 4) : `arm-none-eabi-nm -S -n build/pipeline_dual_hp_dt/pipeline_dual_hp.axf | grep -E
  "g_dual_rgb_b|rgb_image|__HeapLimit|__StackLimit"`. Attendu : `g_dual_rgb_b` en `0x2000xxxx`, taille `000c0000` ;
  `rgb_image` toujours en `021c2000` ; `__HeapLimit` ≈ `0x200DFEA0`, inférieur à `__StackLimit` `0x200F8000`
  (~98 Ko de marge). Puis `python scripts/board/dual_mem_check.py --hp build/pipeline_dual_hp_dt/pipeline_dual_hp.axf`
  → `OK` (les TCM sont exemptées, `dual_mem_check.py:24`).
- Échec « section .stack overlaps » ou `g_dual_rgb_b` en `0x2000xxxx` absent : `DUAL_RGB_DTCM` est resté ON, ou le
  nom de section diffère entre le `.ld` et l'attribut de l'étape 2.

### Étape 2 — `cpp/pipeline_dual/double_tampon.hpp` et `.cpp` (nouveaux)

`double_tampon.hpp` :
```cpp
// Double tampon RGB du HP (DUAL_DOUBLE_TAMPON) : l'image N+1 est redimensionnée pendant que le NPU calcule l'image N.
// Plan et invariants I1 à I5 : notes/2026-12-19-plan-double-tampon.md §4.
#pragma once
#include <cstdint>

struct DtStats {                       // lisible par la J-Link (g_dt_stats), 14 mots
    volatile uint32_t tours;           // images rendues par dt_image_courante()
    volatile uint32_t sync;            // dont captures synchrones : 1 au démarrage ; plus = replis
    volatile uint32_t echecs;          // captures en échec sous le NPU
    volatile uint32_t hook_us;         // dernier travail sous le NPU, complet
    volatile uint32_t hook_us_max;
    volatile uint32_t attente_us;      // dernière attente de la trame sous le NPU (0 = la caméra est en avance)
    volatile uint32_t attente_us_max;
    volatile uint32_t cam_us;          // attente + vidage du cache + redimensionnement + relance
    volatile uint32_t depasse;         // tours où le travail a fini après le NPU
    volatile uint32_t draw_sautes;     // affichages sautés (DUAL_DRAW_SKIP_LATE)
    volatile uint32_t capture_us;      // DUAL_DT_MESURE_CAPTURE : de camera_start à la trame reçue
    volatile uint32_t capture_us_min;
    volatile uint32_t capture_us_max;
    volatile uint32_t tampon_courant;  // adresse de l'image du tour
};
extern "C" DtStats g_dt_stats;

// Début du tour : l'image N (capture synchrone si aucune n'est prête). nullptr = pas d'image ce tour ;
// *fatal = la caméra ne redémarre pas (main.cpp rend alors 1, comme avant).
uint8_t* dt_image_courante(bool* fatal);
bool dt_image_prete();
// Sous le NPU : attend la trame, la redimensionne dans l'autre tampon, relance la capture.
void dt_capturer_suivante();
// Fin du travail sous le NPU : durées et débord.
void dt_fin_travail(uint64_t debut_cycles, bool npu_fini);
```

`double_tampon.cpp` :
```cpp
#include "double_tampon.hpp"

#ifdef DT_HOTE   // test hôte : cpp/pipeline_dual/host_test_double_tampon/
constexpr uint32_t kOctets = 64;
#define DT_SECTION
static void attendre_evenement() {}
#else
#include "model_io.hpp"
constexpr uint32_t kOctets = model::kInputWidth * model::kInputHeight * 3;
#define DT_SECTION __attribute__((aligned(32), section(".bss.dual_rgb_b"), used))
static void attendre_evenement() { __asm volatile("wfe" ::: "memory"); }
#endif

namespace board {   // SDK/runtime/board.hpp, mêmes signatures (redéclarées pour que le test hôte les simule)
uint8_t* camera_wait(uint32_t* bytes);
bool camera_start();
uint64_t cycles();
uint32_t core_clock_hz();
}
extern "C" {
bool hal_camera_set_buffer(uint8_t* buffer, const uint32_t size);   // SDK : mlek/camera/include/hal_camera.h:75
bool camera_image_ready(void);                                      // HAL/camera.c:371, sans effet de bord
DT_SECTION uint8_t g_dual_rgb_b[kOctets];
DtStats g_dt_stats;
}

namespace {
uint8_t* g_buf[2] = {nullptr, g_dual_rgb_b};   // [0] = tampon du HAL (SRAM0), appris à la première capture
int g_w = 0;            // indice du tampon que la prochaine capture écrira
bool g_pret = false;    // g_buf[g_w] porte une image complète, pas encore rendue
bool g_lancee = true;   // une capture est en cours ou finie (main() en lance une avant la boucle)

uint32_t us(uint64_t c) { return static_cast<uint32_t>(c * 1000000u / board::core_clock_hz()); }
}  // namespace

bool dt_image_prete() { return g_pret; }

uint8_t* dt_image_courante(bool* fatal) {
    *fatal = false;
    if (!g_pret) {   // I5 : premier tour ou échec sous le NPU, capture synchrone d'avant
        if (g_buf[0] && !hal_camera_set_buffer(g_buf[g_w], kOctets)) return nullptr;
        uint32_t octets = 0;
        uint8_t* p = board::camera_wait(&octets);
        g_lancee = board::camera_start();
        if (!g_lancee) { *fatal = true; return nullptr; }
        if (!p || octets != kOctets) return nullptr;
        if (!g_buf[0]) g_buf[0] = p;          // première capture : le HAL a écrit dans son propre tampon
        if (p != g_buf[g_w]) return nullptr;
        g_dt_stats.sync = g_dt_stats.sync + 1;
    }
    uint8_t* image = g_buf[g_w];
    g_w ^= 1;          // I3 : la prochaine capture écrira l'autre tampon
    g_pret = false;
    g_dt_stats.tours = g_dt_stats.tours + 1;
    g_dt_stats.tampon_courant = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(image));
    return image;
}

void dt_capturer_suivante() {
    const uint64_t a = board::cycles();
    g_pret = false;
    if (!g_buf[0] || !g_lancee || !hal_camera_set_buffer(g_buf[g_w], kOctets)) {
        g_dt_stats.echecs = g_dt_stats.echecs + 1;
        return;
    }
    while (!camera_image_ready()) attendre_evenement();   // même attente que wait_for_capture() du HAL, mais mesurée
    const uint64_t b = board::cycles();
    uint32_t octets = 0;
    uint8_t* p = board::camera_wait(&octets);   // I2 : vidage du cache, redimensionnement raw_image -> g_buf[g_w]
    g_lancee = board::camera_start();           // I1 : capture suivante seulement après le redimensionnement
    g_pret = g_lancee && p == g_buf[g_w] && octets == kOctets;
    if (!g_pret) g_dt_stats.echecs = g_dt_stats.echecs + 1;
#ifdef DUAL_DT_MESURE_CAPTURE   // mesure seulement : allonge le travail d'une capture entière
    if (g_lancee) {
        const uint64_t c0 = board::cycles();
        while (!camera_image_ready()) attendre_evenement();
        const uint32_t d = us(board::cycles() - c0);
        g_dt_stats.capture_us = d;
        if (d > g_dt_stats.capture_us_max) g_dt_stats.capture_us_max = d;
        if (g_dt_stats.capture_us_min == 0 || d < g_dt_stats.capture_us_min) g_dt_stats.capture_us_min = d;
    }
#endif
    const uint32_t attente = us(b - a);
    g_dt_stats.attente_us = attente;
    if (attente > g_dt_stats.attente_us_max) g_dt_stats.attente_us_max = attente;
    g_dt_stats.cam_us = us(board::cycles() - a);
}

void dt_fin_travail(uint64_t debut_cycles, bool npu_fini) {
    const uint32_t d = us(board::cycles() - debut_cycles);
    g_dt_stats.hook_us = d;
    if (d > g_dt_stats.hook_us_max) g_dt_stats.hook_us_max = d;
    if (npu_fini) g_dt_stats.depasse = g_dt_stats.depasse + 1;
}
```
Ne **jamais** appeler `hal_camera_get_status()` ici : elle passe l'état du HAL à « arrêté » dès que la trame est
là (`HAL/hal_camera_alif.c:240-249`), et `hal_camera_get_captured_frame` rend alors `NULL` (`:218`).
`camera_image_ready()` n'a pas cet effet.

### Étape 3 — test hôte de l'alternance (nouveau)

`cpp/pipeline_dual/host_test_double_tampon/host_dt.cpp`, compilé avec `-DDT_HOTE` et `double_tampon.cpp`. Il
simule les six fonctions redéclarées à l'étape 2 :

- `hal_camera_set_buffer(b, n)` mémorise `b` ; `board::camera_start()` passe « capture en cours », échoue si
  demandé ; `camera_image_ready()` rend vrai ; `board::cycles()` rend un compteur croissant,
  `core_clock_hz()` 1 000 000 ;
- `board::camera_wait(&n)` : si aucune capture n'est en cours rend `nullptr` ; sinon écrit le **numéro de la
  capture** dans les 4 premiers octets du tampon mémorisé (tampon interne « A » de 64 octets tant que
  `set_buffer` n'a pas été appelée), rend ce tampon et `n = 64` ; peut échouer sur commande (rend `nullptr`).

Boucle de 1 000 tours : `p = dt_image_courante(&fatal)` ; lire le numéro `k` dans `p` ; `dt_capturer_suivante()` ;
relire `p`. Assertions (code de sortie 1 et message au premier échec) :

1. `p` alterne strictement entre deux adresses (A interne, `g_dual_rgb_b`) tant qu'il n'y a pas d'échec ;
2. le numéro lu dans `p` est le même avant et après `dt_capturer_suivante()` (I3) ;
3. les numéros `k` croissent strictement de 1 par tour (aucune image rendue deux fois, aucune perdue) ;
4. avec un échec injecté de `camera_wait` au tour 100 (sous le NPU) puis au tour 200 (voie synchrone) :
   `dt_image_courante` rend `nullptr` au plus une fois par échec synchrone, `fatal` reste faux, la suite repart et
   les assertions 2 et 3 tiennent ; `g_dt_stats.sync` = 1 + nombre de replis ;
5. avec un échec de `camera_start` : `fatal` vrai.

`tests/check_double_tampon_cpp.py` : calqué sur `tests/check_mailbox_cpp.py` (même compilateur hôte, même façon
de sauter le test s'il manque), compile et lance le binaire, attend le code 0.

- Test : `python scripts/dev/verifier.py --rapide` verte, puis `pytest tests/check_double_tampon_cpp.py`.
- Échec de l'assertion 2 ou 3 : l'indice `g_w` est basculé au mauvais endroit ; revenir au code de l'étape 2 sans
  l'adapter.

### Étape 4 — `cpp/pipeline_dual/CMakeLists.txt`

Ancre : le bloc `option(DUAL_DRAW_UNDER_NPU …)` de la piste 1 (après la ligne 171 de `clean-main`). Ajouter
**après** ce bloc et **après** la ligne `option(DUAL_RGB_DTCM …)` (`:173`) :
```cmake
    # Double tampon RGB et travail sous le NPU (notes/2026-12-19-plan-double-tampon.md)
    option(DUAL_DOUBLE_TAMPON "HP : second tampon RGB (DTCM), image suivante redimensionnée sous le NPU" OFF)
    option(DUAL_CROP_UNDER_NPU "HP : imagettes de l'image N recadrées sous le NPU de l'image N+1" OFF)
    option(DUAL_DT_MESURE_CAPTURE "HP : mesure la durée d'une capture (allonge le tour ; mesure seulement)" OFF)
    option(DUAL_DRAW_SKIP_LATE "HP : saute au plus un affichage sur deux quand le NPU a fini avant lui" OFF)
    set(DUAL_DT_SOURCES "")
    set(DUAL_DT_DEFINES "")
    if (DUAL_DOUBLE_TAMPON)
        if (NOT DUAL_DRAW_UNDER_NPU OR NOT DUAL_FAST_RESIZE OR DUAL_RGB_DTCM)
            message(FATAL_ERROR "DUAL_DOUBLE_TAMPON demande DUAL_DRAW_UNDER_NPU=ON, DUAL_FAST_RESIZE=ON et DUAL_RGB_DTCM=OFF")
        endif()
        set(DUAL_DT_SOURCES double_tampon.cpp)
        set(DUAL_DT_DEFINES DUAL_DOUBLE_TAMPON=1)
        foreach(OPT DUAL_CROP_UNDER_NPU DUAL_DT_MESURE_CAPTURE DUAL_DRAW_SKIP_LATE)
            if (${OPT})
                list(APPEND DUAL_DT_DEFINES ${OPT}=1)
            endif()
        endforeach()
    elseif (DUAL_CROP_UNDER_NPU OR DUAL_DT_MESURE_CAPTURE OR DUAL_DRAW_SKIP_LATE)
        message(FATAL_ERROR "DUAL_CROP_UNDER_NPU, DUAL_DT_MESURE_CAPTURE et DUAL_DRAW_SKIP_LATE demandent DUAL_DOUBLE_TAMPON=ON")
    endif()
```
Dans `alif_add_runner(pipeline_dual_hp …)` (`:174-181`) : ajouter `${DUAL_DT_SOURCES}` à la fin de `SOURCES` et
`${DUAL_DT_DEFINES}` à la fin de `DEFINES`. Après le bloc `if (DUAL_RGB_DTCM) … endif()` (`:183-186`) :
```cmake
    if (DUAL_DOUBLE_TAMPON)
        target_link_options(pipeline_dual_hp BEFORE PRIVATE "SHELL:-T ${CMAKE_CURRENT_LIST_DIR}/rgb_b_dtcm.ld")
        set_property(TARGET pipeline_dual_hp APPEND PROPERTY LINK_DEPENDS ${CMAKE_CURRENT_LIST_DIR}/rgb_b_dtcm.ld)
    endif()
```
- Test : (a) build sans option nouvelle → `sha256sum` de `pipeline_dual_hp.mram.bin` identique à celui du build
  d'avant le patch (même commit de base, mêmes options) ; (b) build
  `-DDUAL_DRAW_UNDER_NPU=ON -DDUAL_DOUBLE_TAMPON=ON` dans `build/pipeline_dual_hp_dt` (autres options :
  `docs/GUIDE_CARTE.md` §5) → édition de liens sans erreur, puis les contrôles de l'étape 1.
- Échec (a) : une ligne a été ajoutée hors d'un `#ifdef` ou d'un `if()` ; la retrouver par `git diff`.

### Étape 5 — `cpp/detector_runner/main.cpp`

**5a. En-têtes** — ancre : `#include "preprocess_helium.h"` puis `#endif` (`:25-27`). Ajouter juste après :
```cpp
#ifdef DUAL_DOUBLE_TAMPON
#include "double_tampon.hpp"
extern "C" int dual_npu_fini(void);   // cpp/pipeline_dual/npu_hook.c
#endif
```

**5b. Travail sous le NPU** — ancre : la fin de `draw_under_npu()` (piste 1), avant son `#endif`. Ajouter après
ce `#endif`, toujours dans l'espace de noms anonyme :
```cpp
#ifdef DUAL_DOUBLE_TAMPON
// Travail du tour N pendant que le NPU calcule l'image N. Ordre imposé : invariants I3 et I4 du plan.
void travail_sous_npu() {
    const uint64_t a = board::cycles();
    dt_capturer_suivante();   // image N+1 -> l'autre tampon, puis relance de la capture
    draw_under_npu();         // image N (tampon courant, jamais réécrit pendant ce tour) + g_chain
    dt_fin_travail(a, dual_npu_fini() != 0);
}
#endif
```

**5c. Début de boucle** — ancre : `uint8_t* rgb = board::camera_wait(&frame_bytes);` (`:229-237`).

Avant :
```cpp
        const uint64_t tc = board::cycles();
        uint32_t frame_bytes = 0;
        uint8_t* rgb = board::camera_wait(&frame_bytes);
        const bool frame_ok = rgb && frame_bytes == static_cast<uint32_t>(kImg * kImg * 3);
        if (!board::camera_start()) return 1;
        if (!frame_ok) {
            printf("capture en échec (%" PRIu32 " octets)\n", frame_bytes);
            continue;
        }
```
Après :
```cpp
        const uint64_t tc = board::cycles();
#ifdef DUAL_DOUBLE_TAMPON
        // Image N, redimensionnée pendant le NPU du tour précédent (capture synchrone au premier tour)
        bool fatal = false;
        uint8_t* rgb = dt_image_courante(&fatal);
        if (fatal) return 1;
        if (!rgb) {
            printf("capture en échec\n");
            continue;
        }
#else
        uint32_t frame_bytes = 0;
        uint8_t* rgb = board::camera_wait(&frame_bytes);
        const bool frame_ok = rgb && frame_bytes == static_cast<uint32_t>(kImg * kImg * 3);
        if (!board::camera_start()) return 1;
        if (!frame_ok) {
            printf("capture en échec (%" PRIu32 " octets)\n", frame_bytes);
            continue;
        }
#endif
```
Ne pas toucher au `board::camera_start()` d'avant la boucle (`:225`), ni au bloc `DUAL_SELFTEST_FEED`
(`:239-244`), ni à `dual_run_chain(rgb, …)` (`:251`) : `rgb` y désigne toujours l'image du tour.

**5d. Armement** — ancre : `g_dual_npu_work = draw_under_npu;` (piste 1, juste avant `g_runner.invoke()`, `:261`).

Avant :
```cpp
        g_dual_npu_work = draw_under_npu;
```
Après :
```cpp
#ifdef DUAL_DOUBLE_TAMPON
        g_dual_npu_work = travail_sous_npu;
#else
        g_dual_npu_work = draw_under_npu;
#endif
```
Rien d'autre ne change : `dual_publish(rgb, …)` (`:278`) recadre toujours dans `rgb`, intact (I3).

- Test : les deux builds de l'étape 4 ; `python scripts/dev/verifier.py --rapide`.
- Piège : `g_stats.capture_ms` (`:301`) mesure désormais le début de tour, **~0 ms** ; le temps de capture se lit
  dans `g_dt_stats.cam_us`. Ne pas lire ce 0 comme un gain de 34 ms : le gain se lit sur `loop_ms`.

### Étape 6 — `scripts/board/lire_dual.py`

Ancre : `zones = [("dual", …), ("stats", …), ("chain", …)]` (`:58`). Ajouter après :
```python
    DT = ("tours sync echecs hook_us hook_us_max attente_us attente_us_max cam_us depasse draw_sautes "
          "capture_us capture_us_min capture_us_max tampon_courant").split()
    if "g_dt_stats" in s:
        zones += [("dt", s["g_dt_stats"][0], 4 * len(DT))]
```
et, là où chaque lecture devient une ligne (`:70`, après `row.update(dict(zip(STATS, …)))`) :
```python
        if "dt" in r:
            row.update({"dt_" + k: v for k, v in zip(DT, struct.unpack(f"<{len(DT)}I", r["dt"]))})
```
Dans le résumé (`:94-100`), ajouter pour `dt_hook_us`, `dt_attente_us`, `dt_cam_us`, `dt_capture_us` un
`resume([...])` s'ils existent, et la **dernière** valeur de `dt_sync`, `dt_echecs`, `dt_depasse`,
`dt_draw_sautes`, `dt_attente_us_max`, `dt_hook_us_max`, plus le nombre de valeurs distinctes de
`dt_tampon_courant` (attendu : 2).

- Test : sur la v4 (symbole absent), la sortie est inchangée ; sur le build de l'étape 4, les champs `dt_*`
  apparaissent.

## 6. Adaptation des outils de vérification

Règle commune : les deux tampons sont `A = symboles["rgb_image"] + 0xB0` et `B = symboles["g_dual_rgb_b"]` ; sans
`g_dual_rgb_b` dans l'`.axf`, les scripts gardent leur comportement d'aujourd'hui (un tampon).

### Étape 7 — `scripts/board/replay_chain.py` (point d'arrêt et registre R0)

Le point d'arrêt reste `dual_run_chain` et `R0` reste « le tampon de l'image du tour », mais `R0` **alterne** :
le contrôle `R0 == tampon` (`:104`) échouerait une fois sur deux. À cet arrêt (P1 du §4), `cur` est l'image du
tour et `autre` est mort (piste 2) ou déjà recadré par `dual_drain` (piste 3, étape 15) : **écrire l'image de test
dans les deux tampons est donc sans effet de bord**, et dispense de connaître la parité.

`rejouer()` — signature (`:68`) : ajouter le paramètre `tampons=None`.

Avant (`:81`, `:86-87`) :
```python
    tampon, resultat = lus[0]["R0"], lus[0]["R2"]
    …
    if tampon >= MRAM or tampon + octets > MRAM:
        sys.exit(f"tampon d'image en 0x{tampon:08X} : hors de la SRAM, rien n'est écrit")
```
Après :
```python
    tampon, resultat = lus[0]["R0"], lus[0]["R2"]
    cibles = sorted(tampons) if tampons else [tampon]   # double tampon : l'image est écrite dans les deux
    if tampon not in cibles:
        sys.exit(f"R0 = 0x{tampon:08X} n'est aucun des tampons attendus {[hex(c) for c in cibles]}")
    …
    if any(c >= MRAM or c + octets > MRAM for c in cibles):
        sys.exit(f"tampon d'image hors de la SRAM ({[hex(c) for c in cibles]}), rien n'est écrit")
```
Avant (`:96-98`) :
```python
        commandes += [f"loadbin {dossier}/vue_{i}.bin, 0x{tampon:08X} noreset"]
        if i == 0:   # relecture de la première image écrite : l'écriture en SRAM passe bien
            commandes += [f"savebin {dossier}/relu.bin, 0x{tampon:08X}, 0x{octets:X}"]
```
Après :
```python
        commandes += [f"loadbin {dossier}/vue_{i}.bin, 0x{c:08X} noreset" for c in cibles]
        if i == 0:   # relecture de la première image écrite, dans chaque tampon
            commandes += [f"savebin {dossier}/relu_{k}.bin, 0x{c:08X}, 0x{octets:X}" for k, c in enumerate(cibles)]
```
Avant (`:104-109`, puis `:110`) :
```python
    attendu = {"PC": arret, "R0": tampon, "R2": adresse_resultat}
    arrets = [registres(texte) for commande, texte in blocs if commande == "regs"]
    bons = sum(all(lu.get(nom) == valeur for nom, valeur in attendu.items()) for lu in arrets)
    if len(arrets) != len(vues) + 1 or bons != len(arrets):
    …
    if (dossier / "relu.bin").read_bytes() != vues[0].tobytes():
```
Après :
```python
    arrets = [registres(texte) for commande, texte in blocs if commande == "regs"]
    bons = sum(lu.get("PC") == arret and lu.get("R2") == adresse_resultat and lu.get("R0") in cibles for lu in arrets)
    # double tampon : R0 change à chaque image (invariant I3 vérifié sur la carte, sans coût)
    alterne = len(cibles) == 1 or all(a["R0"] != b["R0"] for a, b in zip(arrets, arrets[1:]))
    if len(arrets) != len(vues) + 1 or bons != len(arrets) or not alterne:
    …
    if any((dossier / f"relu_{k}.bin").read_bytes() != vues[0].tobytes() for k in range(len(cibles))):
```
`main()` (`:228-229`), appel de `rejouer` : ajouter
`tampons=[table["rgb_image"][0] + 0xB0, table["g_dual_rgb_b"][0]] if "g_dual_rgb_b" in table else None`.

- Test hôte : `python -m compileall scripts/board/replay_chain.py` ; `verifier.py --rapide`.
- Test carte : étape 10. Coût : une écriture J-Link de plus par image (~1 à 2 s [POSÉ]).
- Échec « R0 n'alterne pas » : une capture a échoué pendant la session (`dt_echecs` > 0) ou l'étape 5c est fausse.

### Étape 8 — `scripts/board/verif_redim.py` et `verif_preprocess.py`

`verif_redim.py`. Le premier arrêt (`__wrap_get_image_data`) tombe maintenant **dans le crochet, NPU en marche** :
sans conséquence (le NPU finit seul, son interruption attend). Le second arrêt (`dual_run_chain` du tour suivant)
a pour `R0` le tampon que ce redimensionnement vient d'écrire.

Avant (`:30`, `:42-43`, `:45-47`) :
```python
    raw, rgb = t["raw_image"], (t["rgb_image"][0] + 0xB0,)   # +0xB0 : en-tête TIFF de rgb_image
    …
                    "g", "WaitHalt 5000", "regs", f"savebin {tmp}/rgb_{i}.bin, 0x{rgb[0]:08X}, 0x{octets_rgb:X}"]
    …
        session("AE722F80F55D5_HP", cmd)
        for i in range(a.n):
            r = subprocess.run([a.hote, f"{tmp}/raw_{i}.bin", f"{tmp}/rgb_{i}.bin", str(a.largeur), str(a.largeur)],
```
Après :
```python
    raw = t["raw_image"]
    tampons = [t["rgb_image"][0] + 0xB0] + ([t["g_dual_rgb_b"][0]] if "g_dual_rgb_b" in t else [])
    …
                    "g", "WaitHalt 5000", "regs"]
            cmd += [f"savebin {tmp}/rgb_{i}_{k}.bin, 0x{adr:08X}, 0x{octets_rgb:X}" for k, adr in enumerate(tampons)]
    …
        blocs, _ = session("AE722F80F55D5_HP", cmd)
        r0 = [registres(x)["R0"] for c, x in blocs if c == "regs"]
        if len(r0) != a.n or any(v not in tampons for v in r0):
            sys.exit(f"arrêts inattendus : R0 = {[hex(v) for v in r0]}")
        for i in range(a.n):
            k = tampons.index(r0[i])
            r = subprocess.run([a.hote, f"{tmp}/raw_{i}.bin", f"{tmp}/rgb_{i}_{k}.bin", str(a.largeur), str(a.largeur)],
```
Importer `registres` (`from replay_chain import registres, session`). À la fin : si `len(tampons) == 2` et
`len(set(r0)) < 2`, sortir en erreur « un seul tampon vérifié » ; lancer avec `--n 4`.

`verif_preprocess.py`. `R0` de l'arrêt d'entrée (`rgb888_to_codes_mve`) alterne ; l'adresse « fixe » de la sonde
(`:39`) ne vaut plus que pour la table et le tenseur.

- `:39` : garder `table, tenseur = r["R2"], r["R3"]` ; calculer `tampons` comme ci-dessus.
- `:48` : après le premier `"g", "WaitHalt 5000"`, ajouter `"regs"` (c'est lui qui donne `R0` = tampon du tour).
- `:50` : injection dans **chaque** tampon :
  `cmd += [f"loadbin {d}/inj_{i - a.n}.bin, 0x{adr:08X}, noreset" for adr in tampons]`.
- `:51` : remplacer le `savebin … rgb_{i}.bin` par un `savebin {d}/rgb_{i}_{k}.bin` par tampon.
- `:54` : `blocs, _ = session(…)` ; `regs = [registres(x) for c, x in blocs if c == "regs"]` ; il y a deux `regs`
  par trame : `r0 = [x["R0"] for x in regs[0::2]]`.
- `:58` : lire `rgb_{i}_{tampons.index(r0[i])}.bin`. Même contrôle final « les deux tampons ont été vus », lancer
  avec `--n 4 --inj 2`.
- Avec la piste 3, l'injection dans l'autre tampon abîme les imagettes de l'image précédente si elle portait des
  animaux : sans effet sur cette vérification (elle ne compare que RGB → codes), à faire sur scène vide.

### Étape 9 — selftest

Aucun changement de code : `DUAL_SELFTEST_FEED` recopie l'image d'essai dans `rgb` en début de tour
(`main.cpp:239-244`), donc dans le tampon courant, les deux tours. `selftest_chain.py` et `lire_dual.py` ne lisent
que `g_chain`, `g_dual`, `g_stats`. Construire la variante selftest avec
`-DDUAL_SELFTEST_FEED=ON -DDUAL_SELFTEST_IMAGE=$PWD/exports/npu/exp-resolution-2026-12-16-selftest512/selftest_512.rgb`
(celle des mesures « 5 animaux » d'AGENTS.md) plus `-DDUAL_DRAW_UNDER_NPU=ON -DDUAL_DOUBLE_TAMPON=ON`
(dossier `build/pipeline_dual_hp_dt_st`).

**Référence d'identité** : avant de flasher la variante, flasher le selftest **sans** les options nouvelles (même
commit) et relever `g_chain` : boîtes, espèces, `logits`, et surtout **`patch_hash[0..4]`** (FNV-1a de chaque
imagette, `dual_hp_publish.cpp:139`). Des `patch_hash` égaux prouvent des imagettes identiques à l'octet.

## 7. Étape 10 — validation de la piste 2 sur la carte

Sous le verrou (`carte.py`), firmware `build/pipeline_dual_hp_dt` + HE v2
(`artifacts/firmware/bicoeur-512-fond12-v4-helium-2026-12-19/pipeline_dual_he.mram.bin@0x80300000`). Enregistrer
chaque série par `scripts/bench/mesures.py ajouter … --etiquette MESURÉ`.

| Contrôle | Commande | Seuil (NPU 104 ms) |
|---|---|---|
| Mémoire | `dual_mem_check.py --hp …` | `OK` |
| Tour, scène vide | `lire_dual.py --axf … --n 40` | `loop_ms` ≤ 115 (visé 112) ; `npu_ms` 103 à 106 ; `hp_stalls` = `hp_dropped` = 0 |
| Alternance | idem | `dt_sync` = 1 ; `dt_echecs` = 0 ; 2 valeurs de `dt_tampon_courant` |
| Travail caché | idem | `dt_hook_us` 50 à 56 ms ; `dt_depasse` = 0 ; `dt_attente_us_max` = 0 ; `dt_cam_us` 33 à 36 ms |
| Parité des tampons | idem, `redim_cam_ms` | écart min–max ≤ 2 ms (SRAM0 en écriture immédiate contre DTCM) |
| Redimensionnement | `verif_redim.py --n 4` | 0 octet différent sur 4 trames, les deux tampons vus |
| Prétraitement | `verif_preprocess.py --n 4 --inj 2` | 0 octet différent sur 6 trames |
| Rejeu 48 images | `replay_chain.py --axf pipeline_dual_hp.axf …` (commande de la v4) | 58/58 décisions et espèces, codes 54/58, `R0` alterne |
| 5 animaux | variante selftest, `lire_dual.py` | `g_chain` et `patch_hash` identiques à la référence de l'étape 9 ; `loop_ms` ≤ 142 ; `e2e_us` moyen ≤ 335 ; stalls et drops 0 |
| Durée d'une capture (une fois) | build `-DDUAL_DT_MESURE_CAPTURE=ON`, `lire_dual.py` | pas de seuil : relever `dt_capture_us` min, moyenne, max. C'est la donnée qui manque au §3 et à la piste 5 |

Si le NPU est à ~71 ms (Vela 5.2 adopté) : mêmes contrôles, seuils `loop_ms` ≤ 83 si `dt_attente_us_max` = 0,
sinon appliquer le §3 (borne caméra : `loop_ms` ~100 attendu, à enregistrer tel quel).

En cas d'échec :

| Symptôme | Cause probable | Action |
|---|---|---|
| `npu_ms` ≈ `dt_hook_us` + ε, `loop_ms` ~164 | étape 0 non faite : travail avant le NPU | refaire l'étape 0 |
| `npu_ms` > 106, `dt_depasse` = 0 | contention de bus (redimensionnement en SRAM0 contre NPU) | garder si `loop_ms` ≤ 125 ; noter `npu_ms` avec et sans l'option ; ne rien « corriger » |
| `dt_sync` croît, `dt_echecs` > 0 | capture en échec sous le NPU | lire la console (`hal_camera_start failed`, `Error reported`) ; vérifier I1 (un `camera_start` mal placé) |
| `verif_redim` : octets différents sur un seul des deux tampons | `raw_image` réécrite pendant la lecture (I1) ou injection J-Link dans le mauvais tampon | relire l'étape 2 ; ne pas adapter le test hôte pour le faire passer |
| rejeu : codes < 54/58 ou décisions < 58/58 | l'image vue par le NPU n'est pas celle écrite : I3 violé | `git diff` de l'étape 5c ; le rejeu de la v4 sur le même poste doit, lui, passer |
| blocage au démarrage (LCD figé) | boucle d'attente `camera_image_ready` sans capture lancée | vérifier que `board::camera_start()` d'avant la boucle (`main.cpp:225`) existe toujours |
| tout échoue | — | repasser `-DDUAL_DOUBLE_TAMPON=OFF`, reflasher la v4, rendre la main avec les chiffres |

## 8. Piste 3 — recadrage de l'image N sous le NPU de l'image N+1

À faire **après** l'étape 10 validée. Gain visé [POSÉ] : −24 ms avec 5 animaux (~136 → ~112 ms), 0 en scène vide.

### Étape 11 — `cpp/pipeline_dual/dual_hp_publish.cpp` : file d'attente

Ancre : `struct Pending` (`:20-28`). Ajouter trois champs (le `memset` de `:91` les met à zéro) :
```cpp
    bool deferred;          // DUAL_CROP_UNDER_NPU : recadrage et publication pas encore faits
    const uint8_t* rgb;     // tampon de l'image, valable jusqu'à dual_crop_pending() (invariant I4)
    int side, animal_class;
```
Ancre : `Pending& p = g_queue[g_head];` dans `pump()` (`:50`). Ajouter juste après :
```cpp
        if (p.deferred) return;   // imagettes pas encore recadrées : rien à rendre, l'ordre des images est gardé
```
Sans cette ligne, `pump` rendrait l'image comme « vide » (`!p.has_slot`, `:51-54`) et la réponse du HE arriverait
ensuite sur la mauvaise image.

### Étape 12 — même fichier : couper `dual_publish` en deux

Déplacer **tel quel** le bloc `:109-152` (de `dual::port::invalidate(&g_dual, 64);` à `return true;`) dans une
nouvelle fonction placée **à la fin de l'espace de noms anonyme existant**, juste avant sa fermeture
`}  // namespace` (`:78`), donc après `pump()` qu'elle appelle :
```cpp
// Seconde moitié de dual_publish : HE prêt ?, emplacement, recadrage, empreinte, publication. `p` doit être la
// DERNIÈRE entrée de la file (le --g_count de l'attente d'emplacement la cache à pump).
bool publier_imagettes(Pending& p, const uint8_t* rgb, int side, int animal_class) {
    DualChain& c = p.chain;
    const int count = c.detections;
    const yolov10::Detection* dets = c.dets;
    const uint32_t frame = p.frame;
    // … bloc :109-152 recopié sans autre changement …
}
Pending* g_deferred = nullptr;
```
(`c.dets[i]` vaut `dets[i]` pour `i < count`, recopié en `:102` : le bloc déplacé lit donc les mêmes boîtes.)

Fin de `dual_publish` — avant (`:106-109`) :
```cpp
    ++g_count;
    if (animals == 0) return true;   // image vide : cas nominal fréquent, le HE n'est pas dérangé

    dual::port::invalidate(&g_dual, 64);   // … début du bloc déplacé
```
Après :
```cpp
    ++g_count;
    if (animals == 0) return true;   // image vide : cas nominal fréquent, le HE n'est pas dérangé
#ifdef DUAL_CROP_UNDER_NPU
    // Piste 3 : le recadrage attend le NPU de l'image suivante (dual_crop_pending, en tête du crochet)
    p.deferred = true;
    p.rgb = rgb;
    p.side = side;
    p.animal_class = animal_class;
    g_deferred = &p;
    return true;
#else
    return publier_imagettes(p, rgb, side, animal_class);
#endif
}
```
Début de `dual_publish` — ancre : `pump(false);` (`:88`). Ajouter **avant** : `dual_crop_pending();` (I4 : si le
crochet n'a pas tourné, l'image précédente est recadrée ici, son tampon n'a pas encore été réécrit).

Nouvelle fonction publique, juste après `dual_drain` (`:84`), donc avant `dual_publish` qui l'appelle :
```cpp
void dual_crop_pending() {
#ifdef DUAL_CROP_UNDER_NPU
    Pending* p = g_deferred;
    if (!p) return;
    g_deferred = nullptr;
    p->deferred = false;   // avant l'attente d'emplacement : pump ne doit jamais s'arrêter dessus pour toujours
    publier_imagettes(*p, p->rgb, p->side, p->animal_class);
#endif
}
```
`dual_drain()` — avant (`:82-84`) : `while (g_count > 0) pump(true);` ; après :
```cpp
    dual_crop_pending();   // rejeu : l'image précédente est recadrée ici, avant l'arrêt de la J-Link (I4)
    while (g_count > 0) pump(true);
```
`cpp/pipeline_dual/dual_chain.hpp` — après `void dual_drain();` (`:47`) :
```cpp
// DUAL_CROP_UNDER_NPU : recadre et publie les imagettes de la dernière image différée (sans effet sinon).
void dual_crop_pending();
```
- Test : build **sans** `DUAL_CROP_UNDER_NPU` (pistes 1 + 2 seules) → rejeu 48 et selftest identiques à l'étape
  10 : la coupe seule ne doit rien changer. Ne passer à l'étape 13 qu'ensuite.

### Étape 13 — `cpp/detector_runner/main.cpp`

`travail_sous_npu()` (étape 5b) devient :
```cpp
void travail_sous_npu() {
    const uint64_t a = board::cycles();
#ifdef DUAL_CROP_UNDER_NPU
    dual_crop_pending();      // 1. imagettes de l'image N-1 : AVANT que la capture ne réécrive son tampon (I4)
#endif
    dt_capturer_suivante();   // 2. image N+1 -> l'autre tampon, puis relance de la capture
#ifdef DUAL_CROP_UNDER_NPU
    dual_poll();              // 3. espèces rendues par le HE depuis le début du tour
#endif
    draw_under_npu();         // 4. image N (tampon courant, jamais réécrit pendant ce tour) + g_chain
    dt_fin_travail(a, dual_npu_fini() != 0);
}
```
Début de boucle (étape 5c) — ajouter juste **avant** `bool fatal = false;` :
```cpp
#ifdef DUAL_CROP_UNDER_NPU
        if (!dt_image_prete()) dual_crop_pending();   // repli synchrone : recadrer avant que la capture n'écrive (I4)
#endif
```
Ne pas déplacer `dual_poll(); if (g_dual_drain) dual_drain();` (`:248-249`) : en rejeu, `dual_drain` recadre
l'image précédente (étape 12) puis attend le HE ; `g_chain` est complet à l'arrêt de la J-Link, comme aujourd'hui.

### Étape 14 — validation de la piste 3 sur la carte

Builds : `build/pipeline_dual_hp_dt3` (`… -DDUAL_DOUBLE_TAMPON=ON -DDUAL_CROP_UNDER_NPU=ON`) et sa variante
selftest. Pas de test hôte : `dual_hp_publish.cpp` dépend de `board.hpp` ; la preuve est l'égalité des
`patch_hash` et le rejeu.

| Contrôle | Seuil (NPU 104 ms) |
|---|---|
| Scène vide, `lire_dual.py` | `loop_ms` égal à l'étape 10 (± 2 ms) : la piste 3 ne coûte rien sans animal |
| Selftest 5 animaux : identité | boîtes, espèces, `logits` et **`patch_hash`** identiques à la référence de l'étape 9 |
| Selftest : tour | `loop_ms` ≤ 118 (contre ~136 à l'étape 10) ; `npu_ms` 103 à 106 |
| Selftest : travail caché | `dt_hook_us` 74 à 82 ms ; `dt_depasse` = 0 ; `hp_crop_us` 22 à 26 ms (inchangé, sinon contention) |
| Selftest : bi-cœur | `hp_stalls` = `hp_dropped` = 0 ; `hp_posted` − `hp_collected` ≤ 2 ; `e2e_us` moyen ≤ 345 (attendu ~290 [POSÉ]) |
| Rejeu 48 images | 58/58 décisions et espèces, codes 54/58 |
| Reset du HE seul | `scripts/board/reset_dual.py --mode he-seul` pendant le selftest : pas de blocage, `hp_dropped` peut croître pendant le redémarrage, puis `hp_posted` et `hp_collected` repartent ensemble, `loop_ms` revient à sa valeur |

En cas d'échec :

| Symptôme | Cause probable | Action |
|---|---|---|
| `patch_hash` différents de la référence | imagettes lues après réécriture du tampon (I4) | vérifier que `dual_crop_pending()` est la **première** ligne de `travail_sous_npu` et précède la capture de repli |
| espèces décalées d'une image, ou `he_classified` sans rapport avec `hp_posted` | ligne `if (p.deferred) return;` absente de `pump` | étape 11 |
| blocage (LCD figé), HP dans `pump` | entrée différée en tête de file pendant `while (g_count >= kQueue) pump(true)` ou `dual_drain` | vérifier les appels de `dual_crop_pending()` en tête de `dual_publish` et de `dual_drain` |
| `hp_stalls` > 0 avec NPU 104 | le HE (88 ms) ne suit plus le tour | attendu seulement si `loop_ms` < 90 (NPU à 71 ms) : §3, point 3 |
| `dt_depasse` > 0 | travail caché > NPU | étape 15 |
| `e2e_us` > 345 | réponse lue un tour trop tard | vérifier le `dual_poll()` de `travail_sous_npu` |

## 9. Étape 15 (conditionnelle) — affichage sautable, `DUAL_DRAW_SKIP_LATE`

À faire **seulement si** `dt_depasse` > 0 est mesuré (attendu avec un NPU à ~71 ms et 5 animaux, pas à 104 ms).
Dans `travail_sous_npu()`, remplacer `draw_under_npu();` par :
```cpp
#ifdef DUAL_DRAW_SKIP_LATE
    static bool saute = false;   // jamais deux affichages sautés de suite
    if (dual_npu_fini() && !saute) {
        saute = true;
        g_dt_stats.draw_sautes = g_dt_stats.draw_sautes + 1;
    } else {
        saute = false;
        draw_under_npu();
    }
#else
    draw_under_npu();
#endif
```
- Test carte (selftest 5 animaux, NPU 71 ms) : `loop_ms` baisse d'au moins 5 ms face au même firmware sans
  l'option ; `dt_draw_sautes` ≤ `dt_tours` / 2 ; l'écran reste vivant (au moins 5 affichages par seconde).
- Échec (aucun gain) : laisser OFF ; le remède suivant est le blit Helium (note `2026-12-19-audit-chemin-hp.md`)
  ou le capteur réduit, qui ramènent le travail caché sous 71 ms.

## 10. Pièges, en un tableau

| Piège | Ce qu'il faut savoir | Où il est traité |
|---|---|---|
| Crochet appelé à la réservation du pilote | le travail passerait avant le NPU, gain nul | étape 0 |
| SRAM0 en cache *write-through* | A (SRAM0) est écrit octet par octet sur le bus, B (DTCM) non : tours pairs et impairs peuvent différer de 1 à 2 ms (MESURÉ en v4 : affichage 17 contre 18,25 ms selon le placement). Aucune invalidation à ajouter : aucun DMA ne lit A ni B | étape 10, ligne « parité » |
| `SCB_CleanInvalidateDCache` du HAL (`hal_camera_alif.c:224`) désormais sous le NPU | sans danger : le HP n'a aucune ligne sale (SRAM0 et SRAM1 en écriture immédiate, DTCM hors cache), et TFLM invalide l'arène après l'inférence (`SDK/third_party/mlek/npu/ethosu_cpu_cache.c:114`). Preuve attendue : rejeu 58/58, codes 54/58 | étape 10 |
| Contention de bus | redimensionnement (lecture de 1,84 Mo en SRAM0) pendant que le NPU lit la MRAM et l'arène : [POSÉ] nulle ; se voit par `npu_ms` > 106 avec `dt_depasse` = 0 | étapes 0 et 10 |
| `npu_ms` gonflé | si le travail déborde, `npu_ms` = durée du travail, pas celle du NPU : toujours lire `dt_depasse` avec `npu_ms` | §3, étape 10 |
| Premier tour sans image précédente | `g_pret` faux : capture synchrone ; B n'est jamais lu avant d'être écrit (section NOLOAD, non mise à zéro) ; rien de différé à recadrer | I5, étapes 2 et 13 |
| Échec de capture sous le NPU | même repli synchrone au tour suivant, `dt_sync` + 1 ; l'alternance se décale d'un cran, d'où le contrôle « `R0` alterne » des outils | étapes 2, 7 |
| Reset du HE seul | piste 2 : rien n'est tenu d'un tour à l'autre. Piste 3 : aucun emplacement tenu pendant le différé ; `he_ready` est relu (avec invalidation) au moment du recadrage, comme aujourd'hui | étapes 12, 14 |
| `hal_camera_get_status()` | change l'état du HAL : à ne jamais appeler hors du HAL | étape 2 |
| `capture_ms` de `g_stats` | ~0 avec le double tampon : lire `dt_cam_us` | étape 5 |
| Arrêt J-Link dans le crochet | le NPU continue seul ; les temps de la session ne valent rien, les octets si | étape 8 |
| `DUAL_RGB_DTCM=ON` | incompatible (refusé par CMake) | étape 4 |
| Âge de la trame | inchangé par ce plan (~106 à 140 ms au départ du NPU [POSÉ]) ; c'est la piste 5, après la mesure `dt_capture_us` | étape 10 |

## 11. Limites de ce plan

- Rien n'a été compilé ni mesuré : les extraits « après » sont écrits d'après la lecture du code, les numéros de
  ligne d'après `clean-main` `9caa502` et l'état non commité de `exp/affichage-sous-npu` du 2026-12-19.
- Le défaut du crochet (§2) est lu dans le code, pas observé sur la carte ; le symptôme annoncé le confirmera.
- La durée d'une capture (33 à 67 ms) et le calage à 100 ms du §3 sont [POSÉ] : `DUAL_DT_MESURE_CAPTURE` les
  mesure (étape 10).
- Le NPU à 71 ms est une hypothèse (mesure Vela 5.2 en cours) : les seuils du plan sont donnés pour 104 ms, avec
  la règle de lecture du §3 pour 71 ms.
