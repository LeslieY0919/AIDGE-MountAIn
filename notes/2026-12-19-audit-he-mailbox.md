# Audit du côté HE et de la boîte aux lettres HP ↔ HE (cycle 82)

Agent 09, audit en **lecture seule** (aucun code, firmware ni modèle modifié ; carte non touchée). Tout gain est
**[POSÉ]** tant qu'il n'est pas mesuré sur la carte. Les mesures de départ sont MESURÉ (firmware v4, selftest à
5 animaux, `AGENTS.md` section bi-cœur) : classification HE 88 ms (`classify_us`, 5 imagettes × 2 inférences),
`rtt_us` 180 ms, `e2e_us` 320 / 331 ms, recadrage HP 23,9 ms, affichage des espèces décalé d'un tour.

Sources lues : `cpp/pipeline_dual/main_he.cpp`, `dual_hp_publish.cpp`, `dual_shared.hpp`, `dual_hp_boot.cpp`,
`cpp/dual_mailbox/dual_mailbox.hpp`, `dual_port.hpp`, `cpp/detector_runner/main.cpp` (boucle HP), pilote
`third_party/ethos-u-core-driver/src/ethosu_driver.c`, rappels de cache `third_party/mlek/npu/ethosu_cpu_cache.c`,
MPU `third_party/mlek/platform/source/platform_drivers.c` (SDK sous `external/organisateur/alif_aidge_sdk/`),
résumé Vela `exports/npu/fond12-2026-12-16-he/output/model_summary_RTSS_HE_SRAM_MRAM.csv`, ELF HE v2
(`artifacts/firmware/bicoeur-512-fond12-v2-2026-12-16/pipeline_dual_he.axf`, inchangé en v4).

## Constat central

1. **Le HE n'est pas sur le chemin critique de la cadence.** Il sert une image en ~94 ms [POSÉ] alors que le HP
   met 164 à 216 ms par tour (`hp_stalls` = 0). Accélérer le HE ne fait gagner ni tour ni img/s. Le gain ne compte
   que pour `e2e_us`, pour l'énergie (REQ-034) et surtout pour **ne pas ajouter un second tour de retard** quand
   l'affichage passera sous le NPU du HP (piste 1 de `notes/2026-12-19-audit-boucle-hp.md`).
2. **`rtt_us` = 180 ms reflète surtout l'attente du HP, pas le HE.** Le HP ne lit la boîte qu'en début de tour
   (`detector_runner/main.cpp:248`) et au début de `dual_publish` (`dual_hp_publish.cpp:88`). Une réponse prête
   environ 94 ms après la publication n'est lue qu'au `dual_publish` suivant. Ce délai vaut environ
   21 (affichage + reste) + 49 (capture) + 9 (prétraitement) + 105 (détecteur) ≈ 184 ms avec les temps v2 de la
   mesure. On retrouve bien 180 ms, et `e2e_us` ≈ 9 + 105 + 24 (recadrage) + 180 ≈ 318 ms.
3. **Deux défauts de robustesse sont plus importants que n'importe quel gain en ms** (R1, R2 ci-dessous). L'un
   fait perdre les espèces pour de bon après un redémarrage du HP seul. L'autre gèle le HP pour de bon si le HE
   ne répond plus. Les deux vont contre REQ-035 (reprise < 2 s) et contre la machine à états du §5 de CLAUDE.md.

## Q1 — Où passent les 88 ms (5 imagettes, 10 inférences)

`classify_us` (`main_he.cpp:110-126`) **exclut** le FNV-1a de contrôle (`:106`) et l'attente. Il couvre deux
inférences, la conversion directe, la conversion miroir, l'arg max et le softmax.

| Poste | Estimation par image | Comment c'est estimé |
|---|---|---|
| NPU-128, 10 inférences | **61,1 ms** (Vela) → **~69-71 ms** probables | Vela : 6,11 ms, *compute-bound* (`cycles_npu` 958 671 sur `cycles_total` 978 337 ; poids en MRAM 135 574 cycles, masqués). Le reste du bilan laisse 8 à 10 ms inexpliqués : le NPU du HE est sans doute 10-15 % plus lent que Vela (arène en SRAM1 hors du domaine HE, MRAM au débit réel). Sur le HP, la mesure collait à Vela. |
| Conversion RGB → codes, directe | 5 × 1,41 = **7,1 ms** | boucle scalaire `image_convert.cpp:14-17`. Coût mesuré sur le HP : 9 ms × 400 MHz / 786 432 o = 4,6 cycles/o, appliqué à 49 152 o à 160 MHz |
| Conversion miroir | 5 × ~1,6 = **~8 ms** | `main_he.cpp:75-84`, même table mais indice inversé, ~+15 % |
| Maintenance du cache | 20 × 0,1-0,2 = **2-4 ms** | `ethosu_cpu_cache.c:91` (`SCB_CleanDCache` du cache entier avant chaque inférence), `:114` (`SCB_CleanInvalidateDCache` entier après) ; 49 Ko d'entrée écrits juste avant |
| Arg max, softmax, `memcpy` | < 0,1 ms | 11 logits |
| **Total CPU dans `classify_us`** | **~17-19 ms** (20 %) | |
| Hors `classify_us` : FNV-1a HE | 5 × 1,07 = **5,4 ms** | `main_he.cpp:46-50`, chaîne série `eor` + `mul` à ~3,5 cycles/o |
| Hors `classify_us` : `take()` | ~0,15 ms | `dual_mailbox.hpp:131` invalide les 240 Kio des 5 imagettes, même quand une seule est remplie |
| Attente dans le service | **0** | le HE sert dès qu'une demande est là (scrutation `take`, 3,7 µs mesurés en T4) |
| **Service HE complet** | **~94 ms** | 88 + 5,4 + 0,2 |

**Mesure qui tranche** (piste P0) : quatre compteurs de cycles dans `serve()` (FNV, conversions, `invoke`,
total), écrits dans `g_dual.reserved0[0..3]`. Cette ligne de cache n'est écrite que par le HE (`dual_shared.hpp:179-185`) ;
la nettoyer après `serve()`. Ensuite, une lecture `lire_dual.py` (40 lectures) sur le selftest à 5 animaux.

## Q2 — Recouvrement, lot de 2, miroir conditionnel

- **Préparer l'imagette k+1 pendant l'inférence k : oui** (piste P5). `ethosu_semaphore_take` est `weak`
  (`ethosu_driver.c:234-250`), et l'attente d'inférence passe par elle (`:560`). La structure vaut
  `struct ethosu_semaphore_t { uint8_t count; }` (`:186-189`). **On ne peut pas écrire dans le tenseur d'entrée pendant
  l'inférence** : l'arène peut le réutiliser pour des activations. Il faut donc deux tampons de préparation de
  49 152 o en **DTCM du HE**. Elle est libre à ~190 Kio : l'ELF place DTCM à `0x20000000`, avec ~56 Kio
  occupés en données, bss et pile. Avant chaque `invoke`, un `memcpy` vers l'entrée coûte ~0,2-0,3 ms. Gain :
  le FNV et les conversions de k+1 (~4 ms par imagette) passent sous les 6-7 ms du NPU, soit **−15 à −18 ms**
  sur le service [POSÉ] (−8 ms si P3 et P4 sont déjà faits). Codes identiques à l'octet : aucun risque sur le
  58/58. Le même crochet sert à borner l'attente du NPU (R3).
- **Lot de 2 (imagette et miroir dans un seul appel) : à écarter.** Le modèle est limité par le calcul : les
  poids lus en MRAM (135 574 cycles) sont déjà masqués sous 958 671 cycles de NPU. Un lot de 2 ne ferait
  gagner que le surcoût fixe d'un `invoke` (~0,1-0,3 ms × 5) [POSÉ], au prix d'un ré-export en lot de 2 que
  Vela gère mal (plusieurs opérateurs exigent un lot de 1).
- **Miroir seulement si le score est ambigu** (piste P7). On sauterait la 2e inférence quand la marge entre le
  premier et le second code dépasse un seuil T, et que le rejet du fond est loin de −8. Gain : f × 5 × ~8 ms,
  soit **−20 à −30 ms** pour f = 50 à 75 % d'imagettes nettes [POSÉ]. **Risque : les décisions changent par
  construction**, et le 58/58 actuel ne vaut plus. Il faut d'abord une étude sur PC (agent 04) : top-1 et taux
  de rejet sur les 1 054 imagettes de test et les 586 images rejouées, en fonction de T. Ensuite, une nouvelle
  référence TOSA « miroir conditionnel », puis le rejeu des 48 images à 58/58 contre **cette** référence. À ne
  faire que si l'audit HP retient l'affichage sous le NPU et que P3 + P4 + P5 ne suffisent pas.

## Q3 — `e2e_us` et le tour de retard à l'affichage

- **Le tour de retard des espèces est structurel.** Le dessin suit immédiatement la publication
  (`main.cpp:278` puis `:289`), et le HE a besoin de ~94 ms. Afficher l'espèce de l'image N sur l'image N
  demanderait de faire attendre le HP ~94 ms par tour (−35 % de cadence), ou de garder l'image N
  (786 Ko de plus) pour la redessiner. **Pas rentable.**
- **`e2e_us` peut baisser de ~85 ms** (piste P2) : appeler `dual_poll()` dans le crochet `ethosu_semaphore_take`
  du **HP**, pendant les 104 ms du détecteur. La réponse de N est alors lue dès qu'elle arrive (~95 ms après la
  publication) au lieu du `dual_publish` suivant : `rtt_us` passe de ~180 à ~100 ms, `e2e_us` de 320 à **~235 ms**
  [POSÉ]. **La latence visible ne change pas** : l'espèce reste dessinée au tour N+1. Il faut le dire dans le
  rapport.
- **Point de vigilance avec la piste 1 de l'audit HP** (dessin sous le NPU). Si le dessin est lancé **au début**
  du crochet, environ 58 ms après la publication (v4 : 21 + 34 + 3), la réponse du HE (~94 ms) n'est pas encore
  là : les espèces seraient **systématiquement à deux tours** dès qu'il y a des animaux. Recommandation : dans le
  crochet, **scruter d'abord la boîte** (`dual_poll()`) jusqu'à la réponse ou jusqu'à une échéance, par exemple
  NPU estimé − 17 ms (dessin) − 5 ms de marge ≈ 80 ms après l'entrée dans le crochet. Ensuite seulement,
  dessiner. Le tour garde ses −17 ms et l'espèce reste à un tour. P3 à P5, qui raccourcissent le HE, élargissent
  cette marge.
- **Publication au fil de l'eau** (P8 : un compteur d'imagettes prêtes par demande). Le HE commencerait
  l'imagette 0 environ 19 ms plus tôt (recadrage de 4,8 ms par imagette). C'est utile seulement avec P2 ou avec
  l'échéance ci-dessus ; le protocole se complique. À garder en réserve.

## Q4 — Robustesse du protocole (en regard de REQ-035)

Ce qui est sain :

- L'ordre écrivain/lecteur est respecté. `store()` fait une libération (DMB), un nettoyage par adresse et un
  `DSB` (`dual_mailbox.hpp:146-150`). `load()` invalide avant la lecture avec acquisition (`:142-145`). La
  publication nettoie les données avant le compteur (`:95-100`). `SCB_*_by_Addr` contient lui-même `DSB`/`ISB`.
- Les compteurs ont un écrivain unique, chacun sur sa ligne de 32 octets. Le `boot_id` a sa ligne dédiée. Le
  redémarrage du HE seul est couvert (testé au cycle 61).

Défauts trouvés :

| Id | Emplacement | Défaut | Conséquence |
|---|---|---|---|
| **R1** | `main_he.cpp:184-186` | `boot_id` est contrôlé **avant** `serve()` (~94 ms), mais pas avant `box.complete()`. Si le HP redémarre seul pendant le service, son constructeur remet `done_seq` à 0 (`dual_hp_boot.cpp:285`). Ensuite le HE écrit `done_seq = D+1` depuis son ancienne valeur (`dual_mailbox.hpp:138`). À la poignée de main, il relit `D+1` en SRAM (`main_he.cpp:179`). `take()` voit alors `req_seq (0..) ≠ done_seq` en permanence. | **Service fantôme perpétuel**, le symptôme du cycle 61 (« 2 695 classifiées pour 0 demande ») : le HE tourne à vide et le HP lit des réponses dont le `frame` ne correspond pas. Plus aucune espèce n'arrive jusqu'à un reset du HE. Probabilité ≈ part du temps où le HE sert, soit ~94/216 ≈ **45 % des redémarrages du HP seul en scène chargée** [POSÉ] ; 0 en scène vide. C'est pourquoi le test du cycle 61, sur scène vide, ne l'a pas vu. |
| **R2** | `dual_hp_publish.cpp:17`, `:55`, `:83`, `:89`, `:121` | Les attentes du HP ne sont pas bornées dans les faits. `kSpins` = 4·10⁸ itérations de `poll_response()`, chacune avec une invalidation par adresse (`DSB` + `ISB`, ≥ 20 cycles) : **≥ 20 s, pas « ~2 s »**. Surtout, `while (!(slot = box.try_acquire())) pump(true);` (`:121`) et `while (g_count >= kQueue) pump(true);` (`:89`) **reprennent l'attente indéfiniment**. | Si le HE se fige (faute matérielle, NPU bloqué, cf. R3), le HP **gèle pour de bon** dès que deux images avec animaux sont en vol : plus de détection, plus d'affichage. REQ-035 et REQ-006 ne sont plus tenues. |
| **R3** | `ethosu_driver.c:234-250`, `:560` ; `ethosu_driver.h:46-47` | `ETHOSU_SEMAPHORE_WAIT_INFERENCE` vaut « pour toujours », et le `take` faible ignore le délai. Un NPU qui ne lève pas son interruption bloque le cœur dans `__WFE` sans retour. Une erreur signalée est gérée : réinitialisation logicielle (`:600`), `invoke()` faux, puis `status = 1`. | Le HE se fige pour de bon, ce qui mène à R2 sur le HP. Pas de reprise en < 2 s. |
| **R4** | `dual_shared.hpp:172-179` ; `main_he.cpp:187` ; `ethosu_cpu_cache.c:91` | Faux partage de la ligne 0 de `g_dual` : le HE y écrit `he_ready`, `he_arena`, `he_served` ; le HP y écrit `magic`, `hp_boot`, `rtt_us`. Le HE est observé en write-back (cycle 61), alors que la MPU du SDK déclare SRAM0/SRAM1 en WT (`platform_drivers.c:714-716`) : écart à éclaircir. Dans ce cas, `SCB_CleanDCache` sur le cache entier, au premier `invoke` de chaque service, réécrit la ligne 0 telle que le HE l'a lue au `he_served++` précédent. | `rtt_us` lu en SRAM retarde d'une réponse (biais sur `lire_dual.py`). Si le HP redémarre dans la fenêtre d'environ 1 ms entre le contrôle `:184` et le premier `invoke`, `hp_boot` revient en arrière : le redémarrage suivant reproduit le même `boot_id`, que le HE ne voit pas, et l'on retombe dans R1. Rare, mais même famille. |
| R5 | `dual_hp_publish.cpp:60-69` | Une réponse au `frame` différent, ou avec `status ≠ 0`, est acquittée sans être comptée. | Une désynchronisation (R1) passe inaperçue dans `lire_dual.py`. |
| R6 | `main_he.cpp:162`, `:174` | Si `g_classifier.init()` échoue, `he_ready` n'est jamais levé et l'initialisation n'est jamais retentée. | La transition « Défaut → Démarrage après 2 s » n'existe pas côté HE. |

## Pistes classées (gain rapporté au coût)

Coût : XS < 20 lignes, S < 60, M > 60 ou plusieurs agents. Tous les gains sont [POSÉ].

| # | Piste | Emplacement | Mécanisme | Gain [POSÉ] | Coût | Risque | Mesure qui valide | Agent |
|---|---|---|---|---|---|---|---|---|
| 1 | **R1 : pas de `complete()` après un redémarrage du HP, et resynchronisation des compteurs** | `main_he.cpp:179-186`, `dual_mailbox.hpp:123-139` | revérifier `boot_id` avant `complete()` ; `resync()` à la poignée de main et dans `take()` si `req_seq − done_seq > kSlots` | évite la perte définitive des espèces après ~45 % des redémarrages du HP seul en scène chargée ; 0 ms | XS | faible (chemin nominal inchangé) | test hôte, puis 20 resets du HP seul sur le selftest, avant et après (étapes ci-dessous) | 02 |
| 2 | **R2 : attentes du HP bornées dans le temps + mode « HE suspect »** | `dual_hp_publish.cpp:17-125` | échéance en cycles (300 ms), image sans espèce au-delà, plus d'attente tant que le HE reste muet, purge des réponses orphelines | le HP ne gèle plus (REQ-035, REQ-006) ; 0 ms en nominal | S | ordre des réponses (orphelins) : à tester | HE arrêté par la J-Link : `g_stats.frame` continue d'avancer ; reprise des espèces en < 2 s après `go` ; rejeu des 48 images à 58/58 | 02 |
| 3 | **P2 : scrutation du HE dans le crochet NPU du HP, puis dessin tardif** | `detector_runner/main.cpp:248`, `:278`, `:289` ; crochet de la piste 1 HP | `dual_poll()` en boucle dans `ethosu_semaphore_take`, dessin à l'échéance | `e2e_us` 320 → ~235 ms ; évite le 2e tour de retard que causerait la piste 1 HP | S (dans le crochet de la piste 1 HP) | aucun sur les décisions ; `npu_ms` à surveiller (contention) | `lire_dual.py` : `rtt_us` ≈ 100 ms, `e2e_us` ≈ 235, `npu_ms` = 104 ; rejeu des 48 images à 58/58 | 02 |
| 4 | **P3 : conversions Helium sur le HE** | `main_he.cpp:75-84`, `:111` | réutiliser `dualpre::rgb888_to_codes_mve` (`preprocess_helium.cpp`, déjà vérifié à l'octet) ; variante miroir par *gather* à décalages décroissants | −9 à −10 ms de service (15 → ~5 ms) | S | nul si identique à l'octet | `host_test_preprocess` étendu au miroir ; `lire_dual.py` (`classify_us`) ; rejeu des 48 images à 58/58, codes 54/58 | 02 |
| 5 | **P4 : FNV-1a moins cher, ou désactivable** | `main_he.cpp:106` ; `dual_hp_publish.cpp:139` | aucun script Python ne lit `patch_hash` (vérifié par grep) : option `DUAL_CHECK_HASH` (ON par défaut), ou hachage par mots de 32 bits des deux côtés | HE −5,4 ms ; **HP −2,1 ms sur le tour à 5 animaux** (chemin critique) | XS | moins de contrôle d'intégrité (le garder pour les essais) | `lire_dual.py` : `hp_crop_us` 23,9 → ~21,8 ms ; rejeu des 48 images à 58/58 | 02 |
| 6 | **P0 : instrumenter `serve()`** | `main_he.cpp:102-131` ; `dual_shared.hpp:184` | 4 compteurs de cycles dans `reserved0[0..3]`, puis `clean` | 0 ms, mais confirme Q1 avant P3 à P5 | XS | aucun | `lire_dual.py` étendu | 02, avec 01 pour `lire_dual.py` |
| 7 | **P5 + R3 : crochet `ethosu_semaphore_take` sur le HE** | `main_he.cpp:104-130` ; `ethosu_driver.c:234-250` | travail de k+1 dans deux tampons DTCM pendant l'inférence k ; échéance par DWT (~50 ms) → −1 → réinitialisation du NPU par le pilote | −15 à −18 ms de service (−8 ms après P3 et P4) ; NPU bloqué → reprise en ~50 ms | M | crochet aussi appelé pour la réservation du pilote (`:309`, `:752`) : drapeau armé seulement autour d'`invoke` | rejeu des 48 images à 58/58 ; `classify_us` ; faute NPU simulée hors cible | 02 |
| 8 | **R4 : séparer les écrivains de la ligne 0** | `dual_shared.hpp:172-185` ; `main_he.cpp:169-187` | déplacer `he_ready`, `he_arena`, `he_served` sur la ligne 1 (déjà propre au HE) et `rtt_us` dans les statistiques du HP ; `clean` après chaque écriture du HE | `rtt_us` exact ; ferme la voie « `hp_boot` qui revient en arrière » | S | décalages relus par `lire_dual.py` et `dual_mem_check.py` | `dual_mem_check.py` OK ; `reset_dual.py` dans les deux modes | 02, avec 01 pour les scripts |
| 9 | P7 : miroir conditionnel | `main_he.cpp:118-124` | 2e inférence seulement si la marge est < T | −20 à −30 ms de service | M | **décisions modifiées** : nouvelle référence TOSA obligatoire | étude sur PC (top-1, rejet) puis rejeu des 48 images à 58/58 contre la nouvelle référence | 04 puis 02 |
| 10 | P8 : publication au fil de l'eau | `dual_mailbox.hpp:34-41`, `:95-100` ; `dual_hp_publish.cpp:131-150` | compteur d'imagettes prêtes, scruté par imagette | HE fini ~19 ms plus tôt (utile seulement avec la piste 3) | M | protocole | test hôte ; `rtt_us` | 02 |
| 11 | R5, R6, `take()` partiel | `dual_hp_publish.cpp:60-69` ; `main_he.cpp:162` ; `dual_mailbox.hpp:131` | compteur `hp_mismatch` ; nouvel essai d'`init` toutes les 2 s ; invalider `n_boxes × side² × 3` | diagnostic ; ~0,1 ms | XS | aucun | `lire_dual.py` | 02 |
| — | Lot de 2 | — | — | ≈ 0 (modèle limité par le calcul) | M | ré-export | — | écarté |

## Étapes de patch — piste 1 (R1)

À suivre telles quelles, sans l'auditeur. Agent 02, branche du bi-cœur.

1. `cpp/dual_mailbox/dual_mailbox.hpp`, section `// ---- HE ----` : ajouter avant `take()` :
   ```cpp
   // HE : relit req_seq et done_seq en SRAM. Un écart hors de [0, kSlots] signifie que les deux compteurs viennent
   // de démarrages différents du HP (complete() d'un service commencé avant son redémarrage) : repartir de req_seq,
   // les demandes de l'ancien démarrage sont perdues. Rend vrai si une resynchronisation a eu lieu.
   bool resync() {
       const uint32_t req = load(m_->req_seq);
       const uint32_t done = load(m_->done_seq);
       if (req - done <= kSlots) return false;
       store(m_->done_seq, req);
       return true;
   }
   ```
2. Dans `take()`, mémoriser la valeur lue et contrôler l'écart :
   ```cpp
   Slot* take(uint32_t spins = 0) {
       const uint32_t seq = m_->done_seq.value;   // écrit par nous seuls
       uint32_t n = 0, req;
       while ((req = load(m_->req_seq)) == seq) {
           if (spins && ++n >= spins) return nullptr;
       }
       if (req - seq > kSlots) {   // compteurs incohérents : ne pas servir d'emplacement fantôme
           store(m_->done_seq, req);
           return nullptr;
       }
       ... (inchangé : invalidations, return s)
   ```
3. `cpp/pipeline_dual/main_he.cpp:177-180` : remplacer l'invalidation de `done_seq` par une resynchronisation,
   après la construction de `box` :
   ```cpp
   dual::DualMailbox box(&g_dual.box);
   if (box.resync()) g_dual.reserved0[3] = g_dual.reserved0[3] + 1;   // compteur he_resync (ligne du HE)
   ```
   Garder le commentaire qui explique pourquoi `done_seq` doit être relu en SRAM.
4. `main_he.cpp:185-186` : contrôler le démarrage du HP entre le service et la publication :
   ```cpp
   serve(slot, ok);
   if (!hp_same_boot(boot)) break;   // le HP a redémarré pendant le service : ne rien écrire dans ses compteurs neufs
   box.complete(slot);
   ```
5. `cpp/pipeline_dual/dual_shared.hpp:185` : documenter `reserved0[3]` comme `he_resync` (écrit par le HE seul,
   remis à 0 par le HP). `dual_hp_boot.cpp` : ajouter `g_dual.reserved0[3] = 0;` à côté de `he_classified = 0`.
   Le HE nettoie la ligne 1 après l'incrément : `dual::port::clean(&g_dual.patch_side, 32);`.
6. `scripts/board/lire_dual.py:25` : après `he_classified`, ajouter `r0 r1 r2 he_resync` à la liste `DUAL`. Les
   champs sont relus dans l'ordre, et `reserved0[0..3]` suit `he_classified` à l'octet 48. Vérifier aux lignes
   26 à 45 que le décodage s'arrête bien avant `hp_posted` (octet 64), puis afficher `he_resync` dans le résumé.
7. Test hôte, `cpp/dual_mailbox/host_test/host_mailbox.cpp` : ajouter un cas.
   1. HP : `reset()`, puis publier 1. HE : `take`, puis `complete`. On a `done = 1`.
   2. Simuler le redémarrage du HP (`reset()`), puis la `complete()` tardive du HE : écrire
      `mem.done_seq.value = 2`.
   3. Vérifier que `resync()` rend vrai et `done_seq == req_seq == 0`.
   4. Vérifier que `take(10)` rend nul tant que le HP n'a rien publié, puis rend l'emplacement 0 après une
      publication.
   5. Construire et lancer selon le `CMakeLists.txt` du dossier ; `python scripts/dev/verifier.py --rapide`.
8. `scripts/board/reset_dual.py:29` : ajouter `--mode hp-seul` (reset J-Link du seul cœur HP, sur le modèle du
   mode `he-seul`).
9. Validation sur la carte (verrou `carte.py`), images selftest à 5 animaux (`-DDUAL_SELFTEST_FEED=ON`) :
   1. **Avant le correctif**, sur la v4 : faire 20 fois `reset_dual.py --mode hp-seul --lire`, en attendant 5 s
      à chaque fois. Relever le nombre de cas où `he_served` dépasse `hp_posted` de plus de 2. Attendu : environ
      45 % [POSÉ], ce qui prouve le défaut. Enregistrer avec `mesures.py --etiquette MESURÉ`.
   2. **Après** : 0 cas sur 20 ; `he_resync` ≥ 1 sur une partie des resets ; espèces présentes dans `g_chain`
      dans les 2 s.
   3. Puis reflasher les images par défaut et rejouer les 48 images : 58/58, codes 54/58.

## Étapes de patch — piste 2 (R2)

Agent 02. Fichier `cpp/pipeline_dual/dual_hp_publish.cpp` seulement, sans changement de `g_dual` (compteur exposé
par un symbole).

1. Remplacer `kSpins` (`:17`) par :
   ```cpp
   constexpr uint32_t kWaitMs = 300;   // attente maximale d'une réponse du HE (service mesuré ~94 ms, REQ-035 < 2 s)
   bool g_he_suspect = false;          // le HE n'a pas répondu dans le délai : ne plus l'attendre tant qu'il est muet
   uint32_t g_orphans = 0;             // emplacements abandonnés dont la réponse, si elle vient, sera jetée
   ```
   et dans `extern "C"` (`:11-14`) : `volatile uint32_t g_dual_timeouts = 0;`, lisible par la J-Link via le
   symbole.
2. Ajouter dans l'espace anonyme une attente bornée dans le temps (DWT, `board::cycles()` est sur 64 bits) :
   ```cpp
   const dual::Slot* wait_response_ms(dual::DualMailbox& box, uint32_t ms) {
       const uint64_t t0 = board::cycles(), lim = static_cast<uint64_t>(ms) * board::core_clock_hz() / 1000u;
       for (;;) {
           if (const dual::Slot* s = box.poll_response()) return s;
           if (board::cycles() - t0 >= lim) return nullptr;
       }
   }
   ```
3. Au début de `pump()`, après la construction de `box`, purger les orphelins :
   ```cpp
   while (g_orphans > 0) {
       if (!box.poll_response()) break;
       box.ack();
       --g_orphans;
       g_he_suspect = false;   // le HE répond de nouveau
   }
   ```
   Remplacer ensuite `:55` par :
   ```cpp
   if (g_orphans > 0) return;   // des réponses abandonnées doivent passer avant celles des images en attente
   const dual::Slot* s = (wait_for_one && !g_he_suspect) ? wait_response_ms(box, kWaitMs) : box.poll_response();
   if (!s) {
       if (wait_for_one) {   // HE muet : abandonner l'image de tête, sans espèce, sans bloquer le HP
           g_dual_timeouts = g_dual_timeouts + 1;
           g_he_suspect = true;
           ++g_orphans;      // son emplacement reste au HE ; sa réponse éventuelle sera jetée
           finish_front();
       }
       return;
   }
   g_he_suspect = false;
   ```
4. Chemin de blocage `:117-125` : borner la boucle.
   ```cpp
   if (!slot) {
       const uint64_t w0 = board::cycles();
       g_dual.hp_stalls = g_dual.hp_stalls + 1;
       --g_count;
       if (!g_he_suspect) pump(true);   // une seule attente bornée (elle peut abandonner une image)
       ++g_count;
       slot = box.try_acquire();
       ... (mise à jour de hp_stall_us_max inchangée)
       if (!slot) {   // toujours plein : cette image part sans espèce
           g_dual.hp_dropped = g_dual.hp_dropped + 1;
           return false;
       }
   }
   ```
   Attention : un emplacement abandonné compte encore dans `in_flight()` tant que son orphelin n'est pas acquitté.
   C'est voulu, car le HE peut encore y écrire.
5. `:89` : remplacer la boucle par `if (g_count >= kQueue) pump(true); if (g_count >= kQueue) finish_front();`.
   Le cas est déjà borné par l'étape 3, qui abandonne la tête après 300 ms.
6. `dual_drain()` (`:82-84`, rejeu seulement) : `for (int n = 0; g_count > 0 && n < kQueue; ++n) pump(true);`.
7. Commentaires : retirer la mention « ~ 2 s » et citer REQ-035.
8. Validation :
   1. Compilation des deux images, `dual_mem_check.py`, `verifier.py --rapide`.
   2. Sur la carte (verrou), images selftest à 5 animaux : arrêter le HE par la J-Link
      (`carte.py executer -- <JLink> -device AE722F80F55D5_HE`, puis `halt`).
   3. Attendu : `g_stats.frame` continue d'avancer ; un seul tour de ~300 ms de plus ; ensuite le tour à vide,
      sans attente ; `g_dual_timeouts` = 1 ; `hp_dropped` qui augmente.
   4. `go` sur le HE : espèces de retour dans `g_chain` en moins de 2 s, `g_orphans` revenu à 0 (relu par son
      symbole).
   5. Avant le correctif, le même essai doit montrer `g_stats.frame` figé, ce qui prouve le défaut.
   6. Puis images par défaut et rejeu des 48 images : 58/58.

## Pour la piste 3 (P2), en bref

Elle dépend de la piste 1 de l'audit HP (crochet fort `ethosu_semaphore_take` dans `cpp/pipeline_dual/`). Dans ce
crochet, quand le drapeau « inférence du détecteur » est armé :

1. `t0 = board::cycles()` ;
2. tant que `g_count` montre une image en attente avec emplacement, et que `cycles − t0` < échéance
   (`npu_ms` précédent − 22 ms), appeler `dual_poll()` ;
3. dessiner ;
4. revenir à la boucle `__WFE`.

`dual_poll()` ne touche ni l'arène ni `rgb`.

## Ce qui reste ouvert

- L'écart entre la MPU (WT, `platform_drivers.c:714-716`) et le write-back observé au cycle 61 sur le HE.
  Vérification : relire par la J-Link le registre `MPU_MAIR0` et les régions du HE (`0xE000EDC0`…).
  Conséquence : R4 n'existe que si le HE est réellement en write-back.
- La ventilation de Q1 est une estimation : P0 la mesure (les 8 à 10 ms attribués au NPU au-delà de Vela sont
  la part la moins sûre).

## Preuve sur la carte (cycle 85, MESURÉ)

Firmware : v5 en variante selftest (image sanglier 512, 2 boîtes rejetées par le HE à chaque image, donc le HE
sert à chaque tour), HP `build/pipeline_dual_hp_st_f12`, HE v5 `fd378a57…`. Scripts : `scripts/board/r1_hp_seul.py`,
`scripts/board/r2_he_fige.py`, `reset_dual.py --mode hp-seul` ; données `artifacts/res/r1_hp_seul*.json`, `r2_he_fige.json`.
Carte remise sur les images v5 de référence à la fin (tour 142 ms, `hp_stalls` et `hp_dropped` à 0).

**Découverte préalable (nouveau défaut, R6).** Un reset J-Link du seul cœur HP **ne remet pas le NPU à zéro** : si le
NPU a une interruption en attente, le HP fait une faute dans `ethosu_irq_handler` (`ethosu_driver.c:402`) avant
d'avoir initialisé le pilote, et reste dans `FaultDump`. Reproduit 14 fois sur 14 en reset simple (y compris la
séquence « HE puis HP »). Le mode `hp-seul` écrit donc d'abord `CMD` du NPU (`0x400E1008`) et efface le NVIC en attente
(`jlink/reset_hp_npu_calme.jlink`). Même ainsi, le HP ne repart qu'un reset sur deux environ (5 sains sur 12 ; puis
essais suivants presque tous en faute) : la remise à zéro du NPU n'est pas complète. Cela vaut aussi pour le terrain
(reprise après faute, REQ-035) : le HP n'a pas de reset du NPU au démarrage.

> **Mise à jour du 2026-12-31 (SIMULÉ, `notes/2026-12-31-cloture-pistes.md`)** : R1 est reproduit au simulateur, 10 fois sur 10 quand le HE
> classe au moment du reset, 0 sur 8 quand il est au repos. Corrigé par `-DDUAL_HE_RESYNC=ON` (0 sur 10), OFF par défaut, à valider sur la
> carte. L'essai ci-dessous ne pouvait presque pas le montrer : la J-Link arrête le HP avant de le relancer, et le HE finit pendant ce temps
> (0 sur 8 au simulateur avec ce geste ; 12 sur 12 en gelant le HE). Il n'arrive pas non plus par l'état Défaut de la v6.4, qui attend 2 s.

**R1 : non reproduit (non prouvé).** 5 redémarrages du HP seul sains, avec le HE en plein service : reprise en
3,5 à 3,8 s, `hp_posted`/`hp_collected` avancent à 6,6/s, `he_classified` = 2 × `hp_posted` (± 2), `hp_dropped` 0, aucun
service fantôme (0 sur tous les essais). Le résultat n'est pas probant : à ≈ 45 % attendu, 5 essais sains donnent ≈ 2,5
cas, et l'instrument (reset J-Link, avec fautes NPU un coup sur deux) a limité l'échantillon à 5 utiles. La fenêtre
n'est pas contrôlée non plus (reset à un instant aléatoire de 0 à 0,4 s). **À refaire avec un reset du HP qui calme
vraiment le NPU** (correctif R6) ou en déclenchant le reset par le HP lui-même à un instant choisi dans le service HE.

**R2 : reproduit, avec un blocage supérieur à 12 s.** Le gel du HE par J-Link n'a pas tenu (`exit` du Commander relance
le cœur : les compteurs ont avancé pendant 20 s). Test retenu : reset du HE seul pendant le service (t = 20,8 s) :
`hp_posted` figé à 175 pendant ≈ 14 s (22 → 36 s), `hp_stalls` 1, puis le HP repart à zéro (compteurs à 0,
`hp_dropped` croît à 6,6/s) et le HE n'a pas repris le service au bout de 72 s (0 classification) : **reprise < 2 s non
tenue** (REQ-035). Réserve : cette dernière phase n'a pas été isolée entre « HE bloqué après reset » et « HP redémarré »;
la cause du retour des compteurs à 0 (redémarrage du HP, vraisemblablement par la même faute NPU que R6) n'est pas
établie.

**À suivre** : (1) calmer le NPU au démarrage du HP (R6) avant toute autre preuve ; (2) refaire R1 avec un gel du HE
tenu (`h` sans `exit`, ou un point d'arrêt) et un reset du HP calé dans `serve()`.

## Correctifs R6 et R2 (cycle 89, branche `exp/robustesse-he`, NON validés sur la carte)

**Builds** (`build/pipeline_dual_hp_robuste`, `build/pipeline_dual_he_robuste`, options par défaut v5 + fond12) :
HP 2 029 824 o, sha `c7cf89e55cf58eb5…` (v5 : 2 028 928 o, +896 o) ; HE 838 064 o, sha `fd378a57…` **identique à la v5**
(aucun changement côté HE). `dual_mem_check.py` OK. Aucun avertissement nouveau (les 103 viennent du SDK ; aucun dans
`dual_hp_boot.cpp`, `dual_hp_publish.cpp`). Test hôte : `build/host_mailbox/host_he_watch` OK, `host_mailbox` OK.

**R6.** `dual_hp_boot.cpp` définit `__wrap_arm_ethosu_npu_init` (option d'édition de liens `--wrap=arm_ethosu_npu_init`,
**une ligne ajoutée à `cpp/pipeline_dual/CMakeLists.txt`**, fichier aussi touché par 01 : conflit trivial possible).
Avant le vrai `arm_ethosu_npu_init()` (qui active l'IRQ puis appelle `ethosu_init`), on écrit `CMD` = 0x0E (arrêt, clear_irq)
et on efface l'IRQ 55 en attente dans le NVIC : la séquence de `reset_hp_npu_calme.jlink`. Choix du point d'accroche :
ce wrap tourne après l'alimentation du domaine NPU par la carte (dans `platform_drivers.c`), alors qu'un constructeur
précoce pourrait toucher un NPU hors tension. Réserve : le soft reset du pilote (`ethosu_init`) reste fait par le SDK ;
si des fautes subsistent un reset sur deux, ajouter une attente de `STATUS` (état « stopped ») avant l'activation.

**R2.** `cpp/dual_mailbox/he_watch.hpp` (logique pure) + `dual_hp_publish.cpp` :
- toute demande sans réponse après 300 ms (`kDeadlineMs`, mesurée en cycles depuis la publication) est abandonnée avec les
  suivantes ; leurs images sortent sans espèce ; le HE devient « suspect » (`g_dual_he_suspect`) ;
- en mode suspect plus aucune attente : si les deux emplacements sont pris, l'image est rendue sans espèce et
  `hp_dropped` augmente ; les demandes continuent d'être publiées dès qu'un emplacement est libre (sonde de reprise) ;
- les réponses des demandes abandonnées sont acquittées dans l'ordre, sans usage (`g_dual_orphans`) ; la première réponse
  reçue lève le soupçon. Les `kSpins` (≥ 20 s) et les boucles infinies de `dual_hp_publish.cpp` ont disparu ;
- chemin nominal : une lecture de `board::cycles()` en plus quand aucune réponse n'est prête, rien sinon.
  Compteurs lisibles par J-Link avec le `.axf` : `g_dual_he_suspect`, `g_dual_timeouts`, `g_dual_orphans`, `g_dual_abandoned`.

**Côté HE.** Relu `main_he.cpp` : après un reset du HE seul il lit `boot_id`, initialise, relit `done_seq` en SRAM et
sert les demandes en attente (qui deviennent des orphelines côté HP, purgées). La poignée de main ne dépend donc pas
d'un reset du HP. **Retour des compteurs à 0 (cycle 85)** : `dual_hp_boot.cpp` est le seul code qui remet `hp_posted` etc. à
0, et il ne tourne qu'au démarrage du HP. Le HE ne les touche pas. Donc **le HP a redémarré** pendant l'essai : soit le
`r` de J-Link sur le HE a provoqué un reset plus large (à vérifier : lire `hp_boot` avant/après), soit le HP s'est
relancé de lui-même. Cause non établie ; à lever par la validation ci-dessous (lire `g_dual.hp_boot`).

### Protocole de validation sur la carte (tâche suivante, carte libre)
Flasher `build/pipeline_dual_hp_robuste/…mram.bin` + HE v5 (`@0x80300000`) ; pour R1/R2 utiliser la variante selftest
(`-DDUAL_SELFTEST_FEED=ON -DDUAL_SELFTEST_IMAGE=exports/npu/c59-rejet-selftest/sanglier_512.rgb`, dossier de build dédié).
1. **R6** : `r1_hp_seul.py --n 20` (ajouter au script le critère « pas de FaultDump » : PC ≠ `FaultDump`). Attendu : 20/20
   reprises en ≈ 3,6 s (contre 1 sur 2). Lire aussi `hp_boot` avant/après chaque reset.
2. **R1** : mêmes essais, `fantome` doit rester à 0 ; retenir ceux où le HE servait au moment du reset.
3. **R2** : `r2_he_fige.py` après avoir remplacé l'arrêt par un vrai gel (`h` sans `exit`, ou point d'arrêt) : attendu
   `g_dual_he_suspect` = 1 en ≤ 0,35 s, `g_stats.frame` qui avance sans gel (≥ 6 img/s), `hp_dropped` croît ; à la reprise du HE
   (`go`) espèces de retour en < 2 s, `g_dual_orphans` > 0 puis constant, `g_dual_he_suspect` = 0. Puis reset du HE seul :
   mêmes critères, et `hp_boot` inchangé.
4. **Non-régression** : `lire_dual.py --n 40` sur scène vide (tour ≈ 145,5 ms, `hp_stalls`/`hp_dropped` 0), selftest (`e2e_us`
   ≈ 320–331 ms, `g_dual_timeouts` = 0) et `replay_chain.py` 48 images : 58/58 décisions et espèces (`artifacts/res/rejeu_fond12_c84_v5.json`).

## Validation carte (cycle 93, branche `exp/robustesse-he` recalée sur la v6)

Images : HP `8b5d0e8e78e55a8b…` 2 030 528 o, HE `a30ece3101bd0664…` 837 920 o (build sans option, `dual_mem_check.py` OK).
- Tour (scène vide, 20 lectures) : 109,6 ms (v6 : 109,9 à 111,6), détecteur 105 ms, stalls et drops 0. Tenu.
- **R6 : 10 resets du HP seul, 10 reprises sur 10, aucune faute** (`scripts/board/r6_hp_seul.py`, images qui avancent
  6 s puis 8 s après). Le correctif `--wrap` suffit, sans attente de l'état « stopped ». **Validé.**
- **R2 : 6 resets du HE seul** (firmware selftest sanglier, `r2_reset_he.py` puis `r2_he_ready.py`) : première
  classification 2,35 / 3,17 / 4,31 s puis 1,23 / 3,33 / 4,09 s après le reset ; `hp_collected` rejoint `hp_posted`,
  `hp_dropped` 0, aucun gel du HP. Le service reprend toujours, mais **REQ-035 (< 2 s) n'est tenue qu'une fois sur six** ;
  le délai (mesure à ~0,3 s près) mêle le démarrage du HE et le rythme de republication du HP, non séparés
  (`he_ready` reste à 1 après le reset du HE, donc inutilisable comme repère). **Non validé.**
- Rejeu 48 images : 58/58 décisions et espèces, codes 54/58, comme la v6.
- Reste : repère de démarrage du HE (compteur écrit par le HE au boot) pour séparer ses 2 composantes ; réduire le
  délai si la republication du HP en est la cause.
- Scripts ajoutés : `r6_hp_seul.py`, `r2_reset_he.py`, `r2_he_ready.py`.

## R2 — correctif (cycle 107, branche `exp/reprise-he`, tests hôte verts, NON validé sur la carte)

Tâche sur PC seulement (la carte était prise). Aucune mesure carte ici : tout ce qui suit sur le matériel est une
**hypothèse classée**, à départager par les repères ajoutés au HE.

### Causes, classées par vraisemblance

| # | Hypothèse | Scénario précis | Ce qui plaide pour / contre |
|---|---|---|---|
| **H1** | **NPU du HE laissé en vol par le reset** (même mécanisme que R6 sur le HP) | Le reset J-Link du HE tombe pendant une inférence (le HE sert ~75 % du temps en selftest). Le reset du cœur ne remet pas l'Ethos-U à zéro : l'inférence finit pendant le redémarrage, l'IRQ reste levée. `arm_ethosu_npu_init()` active l'IRQ **avant** `ethosu_init()` : le HE entre dans `ethosu_irq_handler` avec un pilote non initialisé et reste dans `FaultDump`. Aucune classification, jamais (donc pas de `he_boot_ms`, pas de `he_ready_boot`). | Pour : « le suivant pas du tout en 15 s » (cycle 102), « 72 s sans classification » (cycle 85) ; le HP faisait 14 fautes sur 14 sans le calme (R6), et **le HE n'a pas le `--wrap`** (il est dans `dual_hp_boot.cpp`, lié au HP seul). Contre : 6 reprises sur 6 au cycle 93 (le NPU n'est occupé qu'une partie du service : ~20 % → 6/6 sains arrive 26 % du temps). Non prouvé sur le HE. |
| **H2** | **Démarrage du HE long et variable** (plateforme) | `platform_init()` du HE passe par `services_init`, `SERVICES_synchronize_with_se`, `SERVICES_set_run_cfg` (profil d'alimentation, 160 MHz), l'attente du `HWSEM` puis `arm_ethosu_npu_init`, avant `g_classifier.init()`. Ces échanges avec le Secure Enclave ne sont pas bornés par notre code ; un reset du HE seul les rejoue alors que le HP tourne. | Pour : 1,23 à 4,31 s sur 6 essais, variable, bien au-delà de la republication. Contre : aucune durée mesurée ; rien d'autre ne l'explique côté HE. **Hors de portée sans mesure** : seules les nouvelles mesures `plateforme_s` / `modele_s` tranchent (un contournement par `--wrap` d'un appel SE n'est pas justifié avant). |
| **H3** | **`he_ready` hérité et demandes périmées** | `he_ready` vaut 1 depuis l'ancien démarrage (zone NOLOAD). Pendant le démarrage du HE (≥ 1 s), le HP publie deux demandes, remplit les deux emplacements, attend 300 ms, les abandonne, devient « suspect » et jette les images. Au retour, le HE **classe d'abord ces deux demandes périmées** (~90 ms chacune), puis le HP, qui purge les orphelines, republie à l'image suivante. Si le chargement du modèle échoue (`ok` faux), `he_ready` reste à 1 par héritage. | Surcoût de republication modélisé : **330 ms** contre **110 ms** après correctif (test S6). Ne suffit pas à lui seul à expliquer 4,3 s. |
| **H4** | **Cache write-back du HE : compteurs et `done_seq` vus trop tard ou périmés** | `he_classified` / `he_served` sont écrits dans le cache du HE (observé en write-back, R4) et ne partent vers la SRAM qu'au prochain nettoyage global (premier `invoke` du service suivant) : la première classification n'est **vue** qu'une image plus tard (+0,1 à 0,2 s) et la mesure du script s'arrête sur ce signal. Après un reset, `done_seq` lu par `take()` sans invalidation peut aussi être périmé. | Surtout un artefact de mesure, plus un défaut de reprise ; `done_seq` est toutefois relu en SRAM par la poignée de main (cycle 61). |
| **H5** | Réponse à moitié écrite, `done_seq` non avancé | Reset pendant `serve()` : la demande reste en attente ; le HE la reclasse en entier au retour (~90 ms perdus) alors que le HP l'a abandonnée. | Même famille que H3 ; pas de blocage, seulement du temps. |

Écartées par lecture du code : `boot_id` (ligne de cache propre, jamais écrite par le HE : l'invalidation ne perd rien) ;
démarrage du HP (le reset du HE seul ne touche pas `dual_hp_boot.cpp` ; **à confirmer** : le script lit `hp_boot` avant/après,
question laissée ouverte au cycle 85) ; échéance de 300 ms du HP (bornée, purge des orphelines FIFO correcte, testée par `host_he_watch`).

### Correctifs (HP inchangé : sha identique à la v6.2)

1. **Repères de démarrage écrits par le HE** (`DualShared`, mêmes octets qu'`reserved0[4]`, ligne 1, nettoyés vers la SRAM) :
   `he_boot` (+1 à l'entrée de `main()`), `he_boot_ms` (bits 0-15 : constructeur → `main()` = plateforme ; bits 16-31 :
   `main()` → prêt = modèle, via le DWT lancé par un constructeur de `dual_he_boot.cpp` avant `platform_init()`),
   `he_ready_boot` (= `he_boot` quand ce démarrage-ci est prêt), `he_stale` (demandes périmées refermées). `lire_dual.py` les expose.
2. **`he_ready = 0` dès l'entrée de `main()`** (`he_enter_main`) : le HP cesse de publier dans le vide (image sans espèce,
   `hp_dropped`, comme pour tout HE absent). Plus de remplissage des emplacements ni de 300 ms de blocage (H3).
3. **Demandes périmées refermées avant `he_ready = 1`** (`drain_stale` : réponse d'état 4, sans imagette lue ni classification) ;
   le HP les acquitte déjà (orphelines, ou réponse d'état ≠ 0 sans espèce) : **aucun changement HP** (H3, H5). `he_ready_boot`
   puis `he_ready` en dernier ; jamais « prêt » par héritage si le classifieur a échoué.
4. **NPU du HE calmé avant l'activation de son IRQ** (`dual_he_boot.cpp`, `--wrap=arm_ethosu_npu_init`, option CMake
   `DUAL_HE_NPU_CALM` ON ; séquence de `npu_calm.hpp` : `CMD = 0x0E` puis effacement du NVIC en attente, la même que le HP) (H1).
   Vérifié dans le `.axf` : `__wrap_arm_ethosu_npu_init` appelé par `platform_init`, écrit `0x400E1008` et `ICPR1` bit 23.
5. **Compteurs du HE nettoyés vers la SRAM après chaque service** (ligne 1 seule, jamais la ligne 0 du HP ; omis si le HP a
   redémarré) et `done_seq` relu en SRAM par `take_pending()` (H4).

### Tests (`tests/check_mailbox_cpp.py`, dans `verifier.py`)

`build/host_mailbox/host_he_resume` (nouveau ; `host_he_watch` et `host_he_resume` sont désormais exécutés, `host_he_watch` n'était que compilé) :

| Test | Scénario |
|---|---|
| S1 | deux demandes en vol au reset : refermées en état 4 dans l'ordre, `in_flight` à 0, la demande suivante est servie (état 0) |
| S2 | demandes déjà abandonnées par le HP : deux orphelines purgées, soupçon levé, publication de nouveau possible |
| S3 | réponse à moitié écrite, `done_seq` non avancé : réponse remplacée par l'état 4, `frame` conservé |
| S4 | reset après `complete()`, avant la lecture par le HP : réponse intacte, rien refermé (`he_stale` 0) |
| S5 | repères : `he_ready` 0 à l'entrée, `he_ready_boot` ≠ `he_boot` jusqu'au prêt, bornes 16 bits, classifieur en échec → jamais prêt |
| S6 | chronologie à la milliseconde (vraie boîte, vrai `HeWatch`, HP à 110 ms par image, service 90 ms) : reprise **1 310 ms** après correctif contre **1 530 ms** avant pour un démarrage de 1,2 s ; borne démarrage + 310 ms, vérifiée aussi pour un démarrage de 2,5 s et trois instants de reset |
| S7 | NPU en vol (maquette de H1) : faute sans calme, aucune faute avec calme, que l'inférence finisse avant ou après |
| `test_r2_phases.py` | analyse des phases du script (HE bloqué avant `main()`, `he_ready` hérité non pris pour « prêt ») |

Limites : l'hôte ne modélise pas le cache (S4/H4) ni la durée réelle de `platform_init` ; S7 est une maquette de l'hypothèse, pas une preuve sur le HE.

### Images (sans option)

HP `0183bb0d0516b562…` 2 030 800 o (**identique** à la v6.2) ; HE `4c812b8d704823a3…` 839 040 o (v6.2 : `8d29792725894c6a…`, 838 400 o).
`dual_mem_check.py` OK ; archive `artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/`. `verifier.py` vert (7/7).

### Protocole carte (prêt, à lancer par l'orchestrateur quand la carte est libre)

1. `python scripts/board/carte.py statut`, puis flasher HP selftest + HE correctif : le HP de test existe (`build/pipeline_dual_hp_st_he`, code HP
   identique) :
   `python scripts/board/carte.py flasher --hp build/pipeline_dual_hp_st_he/pipeline_dual_hp.mram.bin --he build/pipeline_dual_he/pipeline_dual_he.mram.bin@0x80300000 --note "R2 : HE v6.3 + HP selftest"`
2. **10 resets du HE seul** (≈ 3 min) :
   `python scripts/board/r2_reset_he.py --axf build/pipeline_dual_hp_st_he/pipeline_dual_hp.axf --n 10 --sortie artifacts/res/r2_reset_he_c108.json`
   Critère : **10/10 repris en moins de 2 s** (reset → `he_classified` augmente), `hp_boot` inchangé, `he_boot` +1 à chaque reset.
   Le script sépare `plateforme_s`, `modele_s`, `republication_s` ; biais : le chrono part à la fin de la commande J-Link (reset un peu avant, ≤ ~0,3 s).
3. **Lecture du résultat** : (a) un essai « bloqué avant main() » = H1 non traitée (regarder le PC par J-Link, `FaultDump`) ;
   (b) `plateforme_s` > 1,5 s = H2, le démarrage seul dépasse le budget (décider alors d'un contournement des services SE, avec mesure) ;
   (c) `republication_s` > 0,3 s = revoir le HP. Enregistrer par `mesures.py ajouter --sujet bi-coeur --etiquette MESURÉ`.
4. Si 10/10 : remettre la scène vide (images HP/HE de la v6.3 sans selftest, `carte.py flasher`), `lire_dual.py --n 40` (tour ≈ 109 ms, `hp_stalls`/`hp_dropped` 0, `he_boot_ms` lisible),
   puis **rejeu 48 images** `replay_chain.py` : **58/58** contre `artifacts/res/rejeu_fond12_c61.json` (HE modifié : mêmes boîtes, espèces et logits exigés).
5. Si le critère est tenu et le rejeu identique, adopter la v6.3 comme référence ; sinon la v6.2 reste en place (`carte.py flasher` des images archivées).

### Verdict carte (cycle 108, MESURÉ, carte laissée sur la v6.3)

- **10 resets du HE seul** (HP selftest `st_he` + HE v6.3 `4c812b8d`, `artifacts/res/r2_reset_he_c108.json`) : **10/10 repris**, reprise 0,43 / 0,485 / 0,64 s (min / moy / max). `hp_boot` inchangé (+0) et `he_boot` +1 à chaque reset ; `he_stale` +1 ou +2 (demandes périmées refermées), `hp_dropped` +1 sur 2 essais seulement. **REQ-035 tenue** (critère 2 s).
- Phases : `plateforme_s` 0,43–0,64 s (≪ 1,5 s : le démarrage de la plateforme ne dépasse pas le budget) ; `modele_s` et `republication_s` mesurés à 0,0 s, sous la résolution de scrutation du script. Le HE donne lui-même `he_boot_ms` : plateforme 7 ms, modèle 4 ms. Le délai mesuré inclut donc surtout le reset J-Link et la latence de lecture, et non le démarrage lui-même. Biais connu : le chrono part à la fin de la commande J-Link.
- Cause de l'ancien 1,2–4,3 s : non isolée. Les correctifs (`he_ready = 0` tôt, demandes périmées refermées, NPU calmé) suppriment le mal ; je n'ai pas mesuré lequel y contribue (pas de build par correctif).
- Les valeurs absolues de `he_boot`, `he_stale` lues sur scène vide sont aléatoires (zone NOLOAD, jamais remise à zéro) : seuls les écarts comptent.
- **Images v6.3 sans option** (HP `0183bb0d`, HE `4c812b8d`) : rejeu 48 images (`artifacts/res/rejeu_v63.json`) : 58 boîtes, boîtes, espèces et logits **identiques** à `rejeu_fond12_c61.json` (0 ligne différente hors temps). Scène vide (`lire_v63_vide.json`, 40 lectures) : tour 109,65 ms (9,06 img/s), détecteur 105 ms, `hp_stalls` 0, `hp_dropped` 0.
- **Décision proposée : adopter la v6.3** comme référence de la carte (carte laissée dessus). AGENTS.md pas modifié.
