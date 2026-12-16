# Plan de la chaîne bi-cœur HP + HE (REQ-024, REQ-025, REQ-026 ; piste 10)

Étude sur papier, faite le 2026-12-16 : rien n'a été flashé ni compilé. Sources lues : `cpp/pipeline_runner/`, les
scripts d'édition de liens du SDK (`linker/AE722F80F55D5-RTSS-{HP,HE}.ld`, `eb35a81`), `MPU_Load_Regions()` et
`set_power_profiles()` (`third_party/mlek/platform/source/platform_drivers.c`), le pilote MHU du SDK,
`cpp/extended_sram/`, `cpp/keep_debug/`, `scripts/board/carte.py`, `replay_chain.py`, l'exemple Alif
`cmsis-alif/Boards/AppKit-e7-aiml/Examples/M55_HP_HE/DualCore` et `E7 Twin/examples/dual_core_mhu_{hp,he}`.
Sauf mention « mesuré », les chiffres sont des estimations **[POSÉ]**.

## 1. Ce que le bi-cœur peut rapporter, chiffré

Sur la carte, avec la chaîne HP seul (2026-12-09), un animal coûte 4,7 ms de recadrage et 7,1 ms de classifieur
(miroir compris), soit 11,8 ms mesurés. La boucle tourne à 7,8–8,3 img/s, soit environ 120 ms par image.
Sur le HE, on attend 2 × ~6,1 ms de classifieur (estimation Vela d'un MobileNetV2-0.5 en 128 sur U55-128) plus
~12 ms de recadrage (4,7 ms × 400/160), soit **~24 ms par animal**, deux fois plus que sur le HP.

- **Mode séquentiel** (le HP attend le HE) : plus lent que le HP seul dès qu'il y a un animal. Il ne sert qu'à la
  validation et au rejeu.
- **Mode pipeline** (piste 19 : le HE classe l'image N pendant que le HP détecte N+1) : la cadence devient
  max(HP, HE). Le gain vaut environ +10 % à 1 animal (132 → 120 ms) et +50 % à 5 animaux (179 → 120 ms) ; il est
  nul sur une image vide, le cas le plus fréquent. La latence d'une image augmente, à T_HP + 24 n ms.
- **Autre gain** : l'arène du classifieur (512 Kio) quitte SRAM1 côté HP, et le détecteur dispose des 2 Mio
  entiers au lieu de 1,5 Mio. C'est la marge pour monter à 480 px (piste résolution).

## 2. Carte mémoire des deux images

| Zone | HP (détecteur, caméra, LCD) | HE (classifieur) | Remarque |
|---|---|---|---|
| **MRAM** | `0x80008000`–`0x802FFFFF` (2,97 Mio) | `0x80300000`–`0x8046FFFF` (1,44 Mio) | `carte.py` borne à `0x80475C28` |
| contenu | détecteur 416 ≈ 1,6 Mio + code ≈ 0,35 Mio + image d'essai 507 Kio ≈ **2,4 Mio** | classifieur ≈ 0,67 Mio + code ≈ 0,3 Mio ≈ **1,0 Mio** | voir le calcul sous le tableau |
| **SRAM0** (4 Mio, `0x02000000`) | `0x02000000`–`0x0233FFFF` (3,25 Mio) | `0x02380000`–`0x023FFFFF` (512 Kio, réserve) | WT, mêmes adresses vues des deux cœurs |
| contenu HP | `raw_image` 1280×720×2 = 1 843 200 o, `rgb_image` 416²×3 = 519 168 o, LCD 480×800×2 = 768 000 o : 2,99 Mio, marge ≈ 270 Kio | rien en principe (pas de caméra, pas de LCD) | — |
| **Zone partagée** | `0x02340000`–`0x0237FFFF` (256 Kio), section `.bss.dual_shared` | (même zone) | NOLOAD, hors table de mise à zéro |
| **SRAM1** (2,5 Mio, `0x08000000`) | arène 2 Mio `0x08000000`–`0x081FFFFF` : détecteur 416 = **1 217 184 o mesurés** | arène 512 Kio `0x08200000`–`0x0827FFFF` : classifieur 264 592 o mesurés sur HP (5 espèces), à remesurer en HE | `ACTIVATION_BUF_SZ` = `0x200000` / `0x80000` |
| **ITCM** | 256 Kio (tout le `.text` hors MRAM) | 256 Kio | locales, `0x01000000` |
| **DTCM** | 1 Mio : `.bss`, pile 32 Kio, tas 92 Kio | 256 Kio : `.bss` (TFLM, imagette 49 152 o), pile 8 Kio, tas 32 Kio | — |
| **SRAM6–9** | inutile en v1 (lente : 160 MHz, 7 à 9 fois plus lente que SRAM1 en écriture) | idem | réserve pour > 480 px |

Calcul du contenu MRAM. Le binaire HP seul pèse 3,21 Mo ; on en retire le classifieur (683 Kio, Vela) pour
estimer la part HP. Les poids du détecteur ne dépendent pas de la résolution (1 645 Kio à 320).

La zone partagée de 256 Kio contient les deux créneaux de la boîte aux lettres (moins de 1 Kio). Elle peut aussi
recevoir 5 imagettes de 128 × 128 × 3 octets (240 Kio) : c'est le repli « recadrage sur le HP » (§5, risque 7).
Le HE recadre directement dans `rgb_image` du HP, dont l'adresse est globale et voyagée dans le créneau.
Contrainte : le HP ne doit pas rappeler `camera_wait()` (qui réécrit `rgb_image`) avant que le HE ait signalé
« image libérée ». Avec ≤ 5 animaux, les ~60 ms de recadrage côté HE tiennent dans les ~65 ms du détecteur.

## 3. Synchronisation retenue : boîte aux lettres en SRAM0, porte MHU ensuite

- **Données** : `struct DualShared` à adresse fixe (`0x02340000`), avec `magic`, `version`, `hp_boot`,
  `he_ready`, `sync_mode` et deux créneaux. Tous les champs font 4 octets (lisibles par la J-Link, comme
  `g_chain`). La demande est écrite par le HP (n° d'image, adresse de l'image, détections), la réponse par le HE
  (espèces, rectangles, empreintes, logits, `crop_us`, `classify_us`, statut), chacune sur ses propres lignes de
  32 octets.
- **Propriété** par compteurs à écrivain unique : `req_seq` (HP), `released_seq` puis `done_seq` (HE). Ni
  atomique ni verrou ; un créneau est libre quand `done_seq == req_seq`.
- **Caches du M55** : `MPU_Load_Regions()` déclare SRAM0 et SRAM1 en *Normal, write-through, read-allocate* sur
  les deux cœurs. Les écritures atteignent donc la SRAM sans nettoyage, mais le lecteur peut garder des lignes
  périmées. D'où cette règle :
  - écrivain : données, `__DSB()`, puis compteur ;
  - lecteur : `SCB_InvalidateDCache_by_Addr()` sur le créneau (aligné sur 32 octets) avant de lire ;
  - le HE invalide aussi `rgb_image` avant de recadrer (en write-through, invalider tout le cache ne perd rien) ;
  - `SCB_CleanDCache_by_Addr()` côté écrivain reste en place : il ne coûte rien et protège si les attributs
    changent.

  Une région MPU non cachable est écartée : la région `0x01000000`–`0x0FFFFFFF` du SDK couvre déjà SRAM0, et
  ARMv8-M interdit le recouvrement de régions. Il faudrait réécrire la table du SDK.
- **Notification** : étape 1, scrutation des compteurs (simple, suffit au rejeu) ; étape 2, porte MHU
  HP→HE et HE→HP (lien `MHU_M55HP_M55HE_0` / `MHU_M55HE_M55HP_0`, IRQ `MHU_RTSS_S_RX`), pour que le HE dorme
  en `__WFI()` (REQ-034).
  - **Ne pas reprendre le pilote MHU du SDK** comme le fait E7 Twin : `services_lib/drivers/src/mhu_sender.c`
    garde un état global unique (liste de trames et rappels) déjà initialisé pour le Secure Enclave. Un second
    `MHU_driver_initialize()` casserait les services SE.
  - À la place, quelques registres MHUv2 en accès direct (sonnette sur un canal), dans `cpp/dual_mailbox/`.

## 4. Build, sans modifier le SDK

1. Un projet `cpp/pipeline_dual/`, construit deux fois : `build/pipeline_dual_hp` (`-DALIF_SUBSYSTEM=HP`, détecteur
   `--target hp`) et `build/pipeline_dual_he` (`HE`, classifieur exporté par `sdk_export_classifier.py --target
   he`). Le contrôle de cible du SDK s'applique tel quel.
2. **Scripts d'édition de liens** : `alif_runner.cmake` les compile depuis un `OBJECT` nommé `<cible>_linkerfile`.
   Après `alif_add_runner()`, on fait :

   ```cmake
   set_property(TARGET <cible>_linkerfile PROPERTY SOURCES <nôtre>.ld)
   ```

   Le script est généré à la configuration par `file(READ)` + `string(REPLACE)` du `.ld` du SDK :
   - HP : SRAM0 réduite à 3,25 Mio, `__ROM_SIZE` = `0x2F8000` ;
   - HE : `__ROM_BASE` = `0x80300000`, `__ROM_SIZE` = `0x170000`, SRAM0 = `0x02380000`/512 Kio,
     SRAM1 = `0x08200000`/512 Kio.

   La génération échoue si un motif manque, même méthode que `classifier_model_io.hpp` dans
   `cpp/pipeline_runner`. Un second `-T` ne suffirait pas : il ne peut pas redéfinir `MEMORY` ni `__ROM_BASE`.
3. **Zone partagée** : script complémentaire `dual_shared.ld`, lié dans les deux images, comme
   `extended_sram.ld` (`INSERT AFTER .bss.sram1`, NOLOAD, `ASSERT` sur la taille). Il n'est pas dans la table de
   mise à zéro du SDK : le HP l'initialise au démarrage (`magic` en dernier).
4. `keep_debug_enable()` sur **les deux** cibles ; HE sans caméra ni LCD ni `printf`.
5. Flash : `carte.py flasher --hp build/pipeline_dual_hp/<x>.mram.bin --he build/pipeline_dual_he/<y>.mram.bin@0x80300000`.
   La TOC à deux entrées `HP_APP` / `HE_APP`, `flags: ["boot"]`, est déjà écrite par `carte.py` ; elle n'a jamais
   servi sur la carte.

## 5. Risques et parades

1. **Qui démarre le HE** : le Secure Enclave, d'après l'entrée `HE_APP` de la TOC (`boot`), comme dans l'exemple
   DualCore d'Alif. L'ordre de démarrage n'est pas garanti. Parade : poignée de main à la mise en route.
   - Le HP écrit `magic`/`version`, puis attend `he_ready` pendant 3 s au plus.
   - Le HE attend `magic`.
   - Sans HE, `g_dual.status` passe en erreur et le LCD l'affiche.
2. **Mise à zéro croisée** : chaque image remet à zéro ses `.bss.sram0`/`.bss.sram1` au démarrage. Un recouvrement
   efface en silence le tampon caméra ou l'arène de l'autre. Parade : régions disjointes dans les deux `.ld`, plus
   un contrôle des deux ELF (`dual_mem_check.py`, tâche T2). Si le HE embarquait par erreur les tampons
   caméra/LCD, son SRAM0 de 512 Kio déborderait et l'édition de liens échouerait.
3. **Profil d'alimentation et PD_DBSS** : chaque cœur appelle `SERVICES_set_run_cfg()` dans `platform_init()`.
   On ne sait pas si le SE cumule les demandes des deux cœurs ou si la dernière l'emporte. Parade :
   - le même habillage `keep_debug` (`--wrap=SERVICES_set_run_cfg`, ajout de `PD_DBSS`) dans les deux images,
     pour que les deux demandes soient identiques ;
   - après le premier flash, lire `maintenance -opt getpower` (lecture seule) : `dbtop`, SRAM0 et SRAM1 doivent
     être sous tension ;
   - si SRAM6–9 sert un jour, le HE doit aussi les demander.
4. **Rejeu par J-Link sur deux cœurs** : on ne pilote que le HP. En mode séquentiel (`sync_mode = 1`, forcé à la
   compilation ou écrit par la J-Link), `run_chain` attend la réponse du HE et la recopie dans `g_chain`, sans
   changer sa disposition. `replay_chain.py` et `selftest_chain.py` restent donc valables avec l'ELF du HP.
   - Un arrêt du HP sur point d'arrêt ne gêne pas le HE, qui attend sans délai maximal.
   - Le délai d'attente du HP se compte en cycles du HP, qui s'arrêtent avec lui.
   - Pour déboguer le HE : session séparée `AE722F80F55D5_HE`.
5. **UART2 partagée** : seul le HP écrit sur la console ; le HE publie dans la zone partagée.
6. **Résultats identiques au HP seul** : le classifieur compilé pour U55-128 doit rendre les mêmes codes que pour
   U55-256. C'est attendu, les deux suivant la référence TOSA ; à prouver par `selftest_chain.py` (T6). En cas
   d'écart, sonder comme le 2026-12-09 (`probe_npu.py`).
7. **Lenteur du recadrage sur le HE** (160 MHz, SRAM0 vue par le bus) : à mesurer. Repli : recadrer sur le HP
   dans la zone partagée (+4,7 ms par animal sur le HP), le HE ne fait plus que classer.
8. **Contention mémoire** : le NPU-128 et le NPU-256 travaillent en même temps sur SRAM1. Le détecteur peut
   ralentir : relever `detect_us` en pipeline, à comparer aux 59,0 ms.
9. **Affichage** : en pipeline, les espèces de l'image N arrivent pendant N+1. On affiche avec une image de
   retard, en s'appuyant sur le vote (`cpp/vote`), qui reste sur le HP.
10. **Le simulateur E7 Twin** ne fait tourner ni les services SE ni l'Ethos-U : il valide au mieux la boîte aux
    lettres seule (étiquette SIMULÉ), jamais le firmware du SDK. Tâche facultative.

## 6. Suite de tâches (chacune ≤ 60 appels)

| # | Tâche | Modèle | Critère de fin |
|---|---|---|---|
| T0 | Exporter `alpes10_…_kd_g0` en `--target he --clipping KL` ; relever Vela HE (ms, SRAM, MRAM) et vérifier le top-1 int8 | haiku | `mesures.py ajouter --etiquette PC` : ms HE, arène, MRAM ; top-1 = 83,8 % |
| T1 | Squelette `cpp/pipeline_dual/` : deux builds, `.ld` générés (§4.2), `dual_shared.ld`, `main_hp`/`main_he` qui incrémentent un compteur partagé | sonnet | les deux `.mram.bin` se construisent ; tailles et adresses relevées dans les `.map` ; rien de flashé |
| T2 | `scripts/board/dual_mem_check.py` : sections ALLOC des deux ELF disjointes sauf `.bss.dual_shared` (même adresse), MRAM dans les bornes de `carte.py` ; test pytest sur listes synthétiques | haiku | pytest vert ; passe sur T1, échoue sur un recouvrement provoqué |
| T3 | `cpp/dual_mailbox/` : structure, compteurs, barrières, invalidations, délais ; test hôte à deux fils d'exécution | sonnet | test hôte vert, branché dans `verifier.py` |
| T4 | Premier flash bi-cœur : aller-retour par scrutation, 1 000 fois, compteurs relus par la J-Link ; `getcpustatus`/`getpower` en lecture seule | sonnet | deux cœurs actifs, 0 erreur, latence aller-retour en µs (`MESURÉ`), J-Link connectée au HP et au HE |
| T5 | Sonnette MHUv2 par registres, HE en `__WFI()` | sonnet | test de T4 repassé avec MHU, latence `MESURÉ` |
| T6 | Chaîne en mode séquentiel : `main_hp` = `pipeline_runner` sans classifieur, `main_he` = recadrage + miroir + classifieur, réponse fusionnée dans `g_chain` | sonnet | `selftest_chain.py` identique à la référence ; `crop_us`/`classify_us` HE `MESURÉ` |
| T7 | Rejeu des 586 images (`replay_chain.py --reference`) | sonnet | mêmes détections et mêmes espèces que le HP seul, image par image (critère de la fiche) |
| T8 | Pipeline (piste 19) : deux créneaux, « image libérée », affichage avec une image de retard | sonnet | img/s et latence `MESURÉ` sur scène vide et avec animaux ; T7 toujours identique en mode séquentiel |
| T9 | GUIDE_CARTE + AGENTS.md : marche à suivre bi-cœur et faits mesurés | haiku | documents à jour, liens valides |

Ordre conseillé : T0, T2 et T3 en parallèle (sur PC) ; puis T1 et T4 (premier flash à deux entrées, avec des
images minuscules ; repli : reflasher l'image HP seule par `carte.py --hp`) ; puis T6, T7, T8. T5 peut glisser
après T7.

## 7. Tâche T1 faite : les deux images se construisent (2026-12-16, rien de flashé)

Code dans `cpp/pipeline_dual/` : `dual.cmake` (`dual_enable()` : script d'édition de liens du SDK relu et découpé selon
le §2, la génération échoue si un motif manque ; `dual_shared.ld` : zone partagée de 256 Kio à `0x02340000`),
`dual_shared.{hpp,cpp}`, `dual_hp_boot.cpp` (le HP initialise la zone avant `main()`), `main_he.cpp`. Un seul
`CMakeLists.txt`, deux builds (`build/pipeline_dual_hp`, `build/pipeline_dual_he`) ; l'en-tête du fichier donne les
commandes. Le classifieur HE est généré dans `exports/npu/orch-02-2026-12-16-dual-he-classifieur-generated`
(`python -m alif_aidge_sdk.gen_model --export-dir exports/npu/exp-classifieur-2026-12-16-he`).

Écarts avec l'estimation :

- **Le HP ne peut pas être `pipeline_runner` tel quel** : avec le classifieur il pèse 3,21 Mo, pour 2,97 Mio de MRAM
  côté HP. L'image HP de T1 est donc `cpp/detector_runner` (détecteur 416 seul, caméra, LCD) ; la chaîne HP
  sans classifieur, avec recadrage et mailbox, vient avec T6.
- **Le HE n'appelle pas `board.cpp` du SDK** : cet objet réserve aussi le tampon LCD (768 000 o en SRAM0), plus que
  les 512 Kio du HE. `main_he.cpp` appelle `platform_init()` et garde sa propre arène.

Tailles réelles (ELF et `.map`), contre l'estimation du §2 :

| Zone | HP estimé | HP réel | HE estimé | HE réel |
|---|---|---|---|---|
| MRAM (image) | ≈ 2,4 Mio avec image d'essai de 507 Kio, donc ≈ 1,95 Mio sans | 1 979 360 o (1,89 Mio), `0x80008000`–`0x801EB3E0` ; avec l'image d'essai : 2 498 528 o (2,38 Mio) | ≈ 1,0 Mio | 834 320 o (0,80 Mio), `0x80300000`–`0x803CBB10` |
| MRAM disponible | 2,97 Mio | 2,97 Mio (`0x2F8000`) | 1,44 Mio | 1,44 Mio (`0x170000`) |
| ITCM (code) | – | 49 648 o sur 256 Kio | – | 39 760 o sur 256 Kio |
| DTCM (données, bss, tas, pile) | – | 21 208 o + tas 92 Kio + pile 32 Kio sur 1 Mio | – | 19 128 o + tas 32 Kio + pile 8 Kio sur 256 Kio |
| SRAM0 | 2,99 Mio | 3 130 560 o (2,985 Mio) sur 3,25 Mio, reste 277 312 o | rien | 0 o sur 512 Kio |
| Zone partagée | 256 Kio | 32 o utilisés (`g_dual`), `0x02340000` | idem | idem |
| SRAM1 (arène) | 2 Mio | 2 Mio (`0x08000000`) | 512 Kio | 512 Kio (`0x08200000`) ; occupation à relever avec T4 |

Contrôles : les `.map` donnent `MRAM 0x80008000/0x2F8000`, `SRAM0 0x02000000/0x340000`, `SRAM1 0x08000000/0x200000`
(HP) et `MRAM 0x80300000/0x170000`, `SRAM0 0x02380000/0x80000`, `SRAM1 0x08200000/0x80000` (HE). Aucun recouvrement
entre les sections des deux ELF, en MRAM comme en SRAM globale (hors `.bss.dual_shared`, volontairement commun) ; les
deux images tiennent sous `MRAM_FIN` de `carte.py` (`0x80475C28`) et ne se recouvrent pas selon sa règle (HP finit
à `0x801EB3E0`, HE commence à `0x80300000`). `carte.py flasher` n'a pas de mode à blanc : il n'a pas été lancé, sa
règle a été rejouée à la main. Le contrôle systématique des deux ELF est la tâche T2.
