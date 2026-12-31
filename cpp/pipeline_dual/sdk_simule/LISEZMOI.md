# SDK simulé du bi-cœur

Ce dossier remplace le SDK du porteur pour faire tourner **les deux images du bi-cœur ensemble, sans carte**, dans
Renode (simulateur E7 Twin). Les sources de `cpp/pipeline_dual/` et leur `CMakeLists.txt` ne changent pas : on donne
seulement `-DALIF_SDK=<ce dossier>` et `-DALIF_SDK_REEL=<SDK du porteur>`. C'est `scripts/dev/simuler_bicoeur.py` qui
compile, lance les machines et vérifie :

```sh
source scripts/board/env.sh                 # arm-none-eabi-gcc
python3 scripts/dev/simuler_bicoeur.py      # 14 scénarios, 80 s environ
```

Il faut, dans `external/` (non versionné) : `E7-simu` (E7 Twin et son `.venv`), `organisateur/alif_aidge_sdk` et le
CMSIS 6 du kit d'Alif. Options `--simulateur`, `--sdk` et `--cmsis` pour d'autres emplacements.

**Étiquette de tout ce qui en sort : SIMULÉ.** Le banc juge la logique (qui attend qui, ce qui revient après une panne,
quelle espèce va à quelle image). Il ne dit rien des temps de la carte.

## Ce qui est vrai, imité, absent

| | |
|---|---|
| **Vrai** (mêmes sources que la carte) | tout `cpp/pipeline_dual/` ; `cpp/detector_runner/main.cpp` ; décodeur, recadrage, `cpp/dual_mailbox/` ; `pipeline_runner/tflm_model.cpp` ; fragments d'édition de liens (zone partagée NOLOAD, arène du HE en SRAM0) ; du SDK : `image_convert`, `model_runner`, `display_draw` |
| **Imité** | démarrage du cœur, horloge à 1 ms, appel au Secure Enclave, sémaphore du pilote Ethos-U, interpréteur TFLM (même interface), caméra en flux libre qui écrit ses lignes dans `raw_image`, écran (un tampon en mémoire) |
| **Absent** | **les caches** (un oubli de `clean` ou d'`invalidate` ne se voit pas ici), le vrai NPU et ses durées, la vraie caméra et sa lumière, le Secure Enclave |

Deux écarts de fonctionnement à connaître :

- `SYSRESETREQ` ne réinitialise que le HP sur la carte, mais toute la machine dans Renode. `dual_hp_defaut_reset()` est
  donc interceptée : elle lève un drapeau, et c'est le banc qui réinitialise le seul HP (cœur et NVIC), SRAM conservée.
- Les durées du NPU et la période de la caméra sont **imposées** par le banc (105 ms, 8 ms par inférence du HE, 40 ms),
  proches de celles de la carte. L'entrée du détecteur est en 320 pour aller plus vite ; la logique est la même en 512.

## Comment une erreur se voit

Chaque trame porte son numéro dans ses couleurs (`source/scene.hpp`), et les « réseaux » simulés en déduisent leur
réponse :

- le détecteur rend une boîte par tuile présente, avec un score qui code le numéro de la trame ;
- le classifieur rend l'espèce `(trame + tuile) mod 11`, la onzième classe étant « fond » (rejetée) ;
- `carte_hp.cpp` compare chaque résultat de `g_chain` à ce qu'on attend pour cette trame.

Une espèce rendue à la mauvaise image, un recadrage pris dans un tampon déjà réécrit ou une image faite de deux trames
donne donc une espèce ou une boîte fausse. L'entrée du NPU est lue au début **et** à la fin de l'inférence, comme le
ferait le vrai NPU : si quelqu'un la modifie entre les deux, c'est compté.

## Fichiers

| | |
|---|---|
| `cmake/`, `linker/` | `alif_toolchain.cmake`, `alif_add_runner()` et scripts de lien, mêmes noms et mêmes adresses que le SDK |
| `include/` | en-têtes minimaux (CMSIS sans cache, TFLM, pilotes) |
| `source/controle.h` | zone d'échange avec le banc en SRAM8 : réglages (durées, pannes) et relevé des compteurs |
| `source/demarrage.c`, `plateforme.c` | vecteurs, reset, horloge, contrat du sémaphore de l'Ethos-U |
| `source/npu_simule.cpp`, `scene.hpp` | interpréteur simulé et scène |
| `source/carte_hp.cpp` | caméra, écran, contrôle de chaque résultat |
| `modele_hp/`, `modele_he/` | descriptions des tenseurs (`model_io.hpp`), sans poids |

Résultats et conclusions : [notes/2026-12-31-cloture-pistes.md](../../../notes/2026-12-31-cloture-pistes.md).
