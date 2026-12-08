# SRAM6 à SRAM9 et J-Link sur le cœur HP : journal de débogage

- **Auteur** : LeslieY0919
- **Date** : 2026-11-20
- **État** :
  - [MESURÉ] sur la carte (AppKit E7, puce rev B4) : sorties de la J-Link, `maintenance -opt getpower` et
    résultats de la sonde `cpp/sram_probe/`, en versions 1 et 2.
  - [SOURCÉ] pour les domaines d'alimentation (FAQ d'Alif), les horloges (livre blanc AWPR0003, fichier Conductor
    de cmsis-alif) et le code du SDK du porteur.
  - Les conclusions sont reportées dans [AGENTS.md](../AGENTS.md) et dans
    [cpp/sram_probe/README.md](../cpp/sram_probe/README.md).

## En bref

1. **SRAM6 à SRAM9 (5,25 Mio) sont utilisables depuis le cœur HP, sans modifier le SDK.** Il faut trois choses :
   - les mettre sous tension par le Secure Enclave : bits de `memory_blocks` **et** domaines
     `PD_SRAM_CTRL_AON | PD_SRAMS` ;
   - leur ouvrir une région MPU ;
   - les déclarer à l'édition de liens.

   Le module `cpp/extended_sram/` fait les trois. La sonde a écrit puis relu un motif dans les cinq blocs : aucune
   erreur.
2. **Ils sont lents.** Ils sont cadencés à 160 MHz, contre 400 MHz pour SRAM0 et SRAM1. Vus du CPU, ils écrivent à
   153-204 Mo/s, contre 1 421 pour SRAM1, et lisent à 73-188 Mo/s, contre 687.
3. **La J-Link fonctionne sur le cœur HP si le firmware garde `PD_DBSS` sous tension.** Le profil d'exécution du
   SDK coupe ce domaine, ce qui explique que la J-Link ne trouvait pas les cœurs.
4. **Piège.** Avec les seuls bits de `memory_blocks`, le Secure Enclave accepte le profil, mais les blocs restent
   éteints. Le premier accès bloque alors le cœur, sans erreur de bus : aucune protection par BusFault ne le
   rattrape.

## Point de départ

- En dehors des TCM, le SDK n'utilise que SRAM0 (tampons caméra et LCD, 2,78 Mio) et SRAM1 (l'arène). Les
  5,25 Mio de SRAM6 à SRAM9, qui complètent les 13,5 Mo de la puce, restent inutilisés pour deux raisons, relevées
  dans `third_party/mlek/platform/source/platform_drivers.c` :
  - ils ne figurent pas dans le profil d'exécution (`memory_blocks` = SERAM, SRAM0, SRAM1, MRAM, FWRAM, BACKUP4K) ;
  - ils manquent dans la MPU, que le SDK active sans `PRIVDEFENA`.
- **J-Link.** La sonde lisait le DP (DPIDR 0x4C013477, DPv3), mais pas les cœurs : « Could not find core in
  Coresight setup ». Le balayage ne montrait que trois AP, et `getpower` donnait `dbgtop` OFF.
- **Piste du porteur** (CLAUDE.md §7, point 2) : « activer les mémoires, configurer la compilation avec le fichier
  de link ».

## Ce qui a été essayé

1. **Le module et la sonde.**
   - `cpp/extended_sram/` : mise sous tension, région MPU (0x60000000-0x633FFFFF, attribut du SDK pour SRAM0 et
     SRAM1), lecture protégée contre les erreurs de bus, et script d'édition de liens complémentaire.
   - `cpp/sram_probe/` : firmware HP sans modèle. Il teste les blocs, mesure les débits, affiche à l'écran et
     recopie ses résultats au début de SRAM1.
   - Le script complémentaire se termine par `INSERT AFTER .bss.sram1`. Pour que ld l'accepte, il doit être lu
     **avant** celui du SDK (`target_link_options(... BEFORE ...)`). Sinon, ld s'arrête sur
     `.bss.sram1 not found for insert`.
   - Placement vérifié dans le `.map` avec des variables de test : elles tombent sur 0x60000000, 0x62000000,
     0x62400000, 0x63000000 et 0x63200000. Les sections du SDK et l'image MRAM ne changent pas.
2. **Version 1** : bits de `memory_blocks` plus `PD_DBSS`.
   - Profil accepté (`memory_blocks` = 0x1CFF03) ; `dbgtop` passe à ON ; MPU en région 8.
   - Le cœur se bloque à la première lecture de SRAM9 : l'écran reste sur `SRAM9 768K LECTURE...`.
   - La J-Link trouve maintenant le cœur (« AP[3]: Core found »), mais échoue en lisant AIRCR (« DAP error »), puis
     sur « Failed to power up DAP ». Le CTRL/STAT du DP vaut pourtant 0xF0000000 (`SWDReadDP 1`). Explication
     [POSÉ] : le cœur reste bloqué sur l'accès en cours.
   - `getpower` : `modem_ppu` et `modem_aon` OFF.
3. **Diagnostic** [SOURCÉ].
   - Dans le fichier Conductor de cmsis-alif (`Boards/DevKit-e7/Layers/M55_HP/ConductorTool/DevKit-E7.alif`),
     SRAM6_A à SRAM9_B sont associés à `MODEM_MAIN_CLK` (160 MHz).
   - La FAQ d'Alif (« How do I enable SRAM6 through SRAM9 in an application? ») exige
     `runp.power_domains |= PD_SRAM_CTRL_AON_MASK | PD_SRAMS_MASK`. Elle précise que, sinon, « the memory blocks
     will remain powered off ».
4. **Version 2** : ajout des deux domaines.
   - Chaque bloc s'affiche dès qu'il est testé, et le cœur ne s'endort plus à la fin.
   - Tout passe. `getpower` donne `modem_aon` ON et `modem_ppu` 0x100.
   - La J-Link se connecte (« Found Cortex-M55 r1p0 ») et lit les résultats avec `mem32`.

## Résultats (version 2)

Cœur HP à 400 MHz, attribut MPU « normal, write-through, read-allocate », accès séquentiels de 32 bits, une seule
passe. Valeurs lues par la J-Link.

| Bloc | Adresse | Taille | Mots faux | Écriture (Mo/s) | Lecture (Mo/s) |
|---|---|---|---|---|---|
| SRAM9 | 0x60000000 | 768 Kio | 0 | 184 | 88 |
| SRAM6A | 0x62000000 | 1 Mio | 0 | 153 | 73 |
| SRAM6B | 0x62400000 | 1 Mio | 0 | 204 | 97 |
| SRAM7 | 0x63000000 | 512 Kio | 0 | 175 | 188 |
| SRAM8 | 0x63200000 | 2 Mio | 0 | 175 | 188 |
| *DTCM* | | 128 Kio | | 1 420 | 710 |
| *SRAM1* | 0x08000000 | 1 Mio | | 1 421 | 687 |
| *MRAM* | 0x80008000 | 512 Kio | | – | 206 |

Pour la DTCM et SRAM1, c'est la boucle de mesure qui limite : ces chiffres sont des minorants.

## Ce qu'il faut savoir

- **Ordre d'utilisation** : `extended_sram::power_on()`, puis `map_in_mpu()`, puis seulement les accès. Un accès
  plus tôt bloque le cœur.
- **Pas d'initialisation au démarrage.** Les sections `.bss.sram6a` à `.bss.sram9` ne sont pas mises à zéro : y
  placer uniquement des tableaux sans constructeur ni initialiseur.
- **Un cœur bloqué n'empêche pas de reflasher** : l'écriture de la MRAM passe par le Secure Enclave.
- **D'après la FAQ d'Alif**, retirer les deux domaines efface le contenu des blocs. Le profil d'exécution n'est pas
  conservé après un réveil du mode STOP : il faut alors rappeler `power_on()`.
- **Adresse de SRAM8.** `global_map.h`, le pdsc d'Alif et AUGD0005 la placent à 0x63200000. La table générique
  « Gen 2 » d'AWPR0003 dit 0x63100000. C'est la première qui a été testée, et elle fonctionne.

## Ce que ça change pour le projet

- **Mémoire.** Le budget de CLAUDE.md (REQ-004, ≤ 8 Mo de SRAM) laisse de côté ces 5,25 Mio. Une piste, à
  discuter : déplacer les tampons caméra et LCD (2,78 Mio) dans SRAM6 à SRAM9, pour libérer SRAM0, à 400 MHz,
  au profit de l'arène du détecteur, donc d'une entrée plus grande.
- **Débogage.** Un firmware qui garde `PD_DBSS` sous tension se débogue à la J-Link : arrêt, registres, lecture
  de la mémoire, sans passer par la console.

## À vérifier

- Le débit vu par le NPU dans SRAM6 à SRAM9 : configuration de Vela, puis mesure sur la carte.
- L'attribut write-back, celui de l'exemple MPU d'AWPR0003.
- Pourquoi SRAM6 et SRAM9 lisent deux fois moins vite que SRAM7 et SRAM8.
- Le cœur HE, qui a sa propre MPU et son propre profil d'exécution.
- La consommation des blocs allumés (REQ-034).
- Le LCD ou la caméra lisant leurs tampons dans ces blocs. Le LCD à 480 × 800 en RGB565 demande environ 46 Mo/s à
  60 Hz ; la fréquence de rafraîchissement est [POSÉ].

## Reproduire

```sh
source scripts/board/env.sh
cmake -S cpp/sram_probe -B build/sram_probe -DALIF_SUBSYSTEM=HP -DTARGET_BOARD=AppKit-e7 -DALIF_CAMERA_MODULE=MT9M114
cmake --build build/sram_probe -j8

# Écriture de la MRAM : opération à faire valider (AGENTS.md)
SETOOLS="$ALIF_SETOOLS_ROOT" SE_PORT="$ALIF_SEUART_PORT" \
    bash external/organisateur/alif_aidge_sdk/tools/flash_mram.sh --cpu HP build/sram_probe/sram_probe.mram.bin

# Lecture seule : domaines allumés, puis résultats de la sonde (structure décrite dans le README de la sonde)
(cd "$ALIF_SETOOLS_ROOT" && ./maintenance -c "$ALIF_SEUART_PORT" -opt getpower)
printf 'connect\nmem32 0x08000000 35\nexit\n' > /tmp/sonde.jlink
JLinkExe -NoGui 1 -device AE722F80F55D5_HP -if SWD -speed 4000 -autoconnect 1 -CommandFile /tmp/sonde.jlink
```

Sans les sous-modules du SDK, ajouter à `cmake` les variables de dépendances de
[GUIDE_CARTE.md](../docs/GUIDE_CARTE.md) §1. Pour revenir à la démonstration MobileNetV2, reflasher son
`.mram.bin`.

## Sources

- FAQ d'Alif, « How do I enable SRAM6 through SRAM9 in an application? » : https://alifsemi.com/support/faqs/
- Livre blanc AWPR0003, *Alif MCU RAM Regions and Linker Files* : https://alifsemi.com/download/AWPR0003
- AUGD0005, *Alif Security Toolkit User Guide* (fourni avec SETOOLS) : table « Valid LoadAddress Regions ».
- SDK du porteur : `third_party/mlek/platform/source/platform_drivers.c`, `services_lib/include/aipm.h`.
