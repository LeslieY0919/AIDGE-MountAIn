# Contention sous le NPU du HP (v6.6) : cause probable et modification proposée (cycle 135)

Audit en lecture seule, sans la carte. Placement relu dans les images de la v6.6 de l'agent 02 (`build/c133_hp_st/pipeline_dual_hp.axf`,
HE `build/pipeline_dual_he_robuste/pipeline_dual_he.axf`, par `arm-none-eabi-nm/readelf`) ; code relu sur `exp/recadrage-sous-npu`.
Les chiffres MESURÉ viennent de `artifacts/res/lire_c133_v66_st.json` et de `notes/2026-12-20-detecteur-selftest-118ms.md` ; les autres sont [POSÉ].

## 1. Qui touche quelle mémoire pendant `invoke()` du HP

| Acteur (pendant le NPU du HP) | Lit | Écrit | Mémoire |
|---|---|---|---|
| **NPU-256 du HP** (détecteur) | poids `g_model_data` (1,85 Mo), activations | activations | **MRAM** 0x800F2A10 ; **SRAM1** `g_arena` 0x08000000 (2 Mio) |
| M55-HP, recadrage N-1 (`dual_crop_pending`, 14,5 ms) | RGB N-1 (A ou B) | imagettes `g_dual` | A `rgb_image` SRAM0 0x021C2000 / B `g_dual_rgb_b` DTCM ; `g_dual` SRAM0 0x02340000 |
| M55-HP, capture + redimensionnement (34,7 ms) | `raw_image` (1,8 Mo) | RGB N+1 (A ou B) | SRAM0 0x02000000 ; A SRAM0 / B DTCM |
| M55-HP, affichage N-1 (19,5 ms) | RGB N-1 | `g_framebuffer` (768 000 o) | SRAM0 0x022820C0 |
| DMA caméra / DMA LCD (permanents) | – / framebuffer | `raw_image` / – | SRAM0 |
| **NPU-128 du HE** (10 inférences, ≈ 61 ms selon Vela) | poids (0,67 Mo/inférence) | activations | **MRAM** 0x8031F9D0 ; **SRAM1 `g_arena` HE 0x08200000** |
| M55-HE (copie + conversion des imagettes) | `g_dual` | tenseur d'entrée | SRAM0 → **SRAM1** |

Seul le HE partage avec le NPU du HP ses **deux** ressources : la SRAM1 (les deux arènes sont dans le même bloc, 0x0800_0000 et
0x0820_0000, section `.bss.NoInit.activation_buf_sram` du SDK) et la MRAM. Tout le travail du M55-HP reste en SRAM0, DTCM et ITCM.

## 2. Cause, par vraisemblance

1. **Les arènes HP et HE en SRAM1 (forte).** L'écart suit le recouvrement du HE avec le NPU du HP, et non la quantité de travail du M55-HP :
   scène vide avec 54 ms de travail sous le NPU, HE au repos : **+1 ms** ; selftest séquentiel (le HE classe surtout pendant la capture) : +2 ;
   v5 (recouvrement partiel) : +3,7 ; v6.3, où les 83 ms du HE tombent sous le NPU : +10,4 ; v6.6, où le recadrage passe sous le NPU et les
   85 ms du HE y tiennent entièrement : +14,6 (121,45 contre 106,85 ms). Ordre de grandeur (Vela) : le HP tire 2,27 Go/s de SRAM, et le HE
   ajoute 7,3 Mo × 10 / 85 ms ≈ 0,86 Go/s sur le même bloc. Vela juge le détecteur limité par le calcul (une SRAM 2 × plus lente ne coûterait
   que +1,3 ms), mais il ne modélise ni l'arbitrage ni la latence entre deux maîtres : le mécanisme reste [POSÉ].
2. **Les poids en MRAM (faible).** Vela : 0,92 M cycles de MRAM sur 40,5 M pour le détecteur (2 %), aucune couche limitée par la MRAM ;
   le HE n'y ajoute que ≈ 80 Mo/s.
3. **Le DMA du LCD (très faible).** Il lit en SRAM0, en permanence, y compris en scène vide (+1 ms) : il ne peut pas expliquer l'écart.
4. **Le cache (très faible).** Le travail du M55-HP salit quelques Kio en SRAM0 ; l'entretien du cache par le pilote coûte moins de 0,1 ms.

Résidu non expliqué : 4 ms de plus en v6.6 qu'en v6.3. Ils peuvent venir du recadrage (14,5 ms en SRAM0) qui s'ajoute au trafic du HE.

## 3. Modification proposée : arène du HE en SRAM0, `-DDUAL_HE_ARENA_SRAM0=ON` (build du HE seul, agent 02)

- **Place libre** : le HE déclare SRAM0 de 0x02380000 à 0x023FFFFF, mais `g_dual` en occupe le début jusqu'à 0x023B82A0, et la section
  `.bss.sram0` du HE est vide. De **0x023B8400 à 0x02400000**, il reste 293 888 o, pour une arène occupée de **264 592 o** (MESURÉ, cycle 62).
- **Fragment `he_arena_sram0.ld`**, même mécanisme que `rgb_b_dtcm.ld` : `MEMORY { HE_ARENA0 (rw) : ORIGIN = 0x023B8400, LENGTH = 0x47C00 }`,
  section `.bss.he_arena (NOLOAD)` qui contient `KEEP(*(.bss.NoInit.activation_buf_sram))` et va dans `HE_ARENA0`, puis
  `INSERT BEFORE .bss.sram1`. Côté HE : `ACTIVATION_BUF_SZ=0x47C00` (au lieu de 0x80000). Dans `dual_shared.ld` : ajouter
  `ASSERT(ADDR(.bss.dual_shared) + SIZEOF(.bss.dual_shared) <= 0x023B8400)`, et mettre à jour `dual_mem_check.py`.
  Avec `=OFF`, on retrouve l'image actuelle à l'octet ; le HP n'est pas modifié.
- **Gain attendu [POSÉ]** : détecteur 121,45 → **≈ 107 à 117 ms** ; tour 131,8 → **≈ 117 à 127 ms** (le tour vaut le détecteur
  + 6 ms), soit **−10 ms ± 5**, dans une fourchette de 0 à −14 ms. Source : écart v6.6 / séquentiel (+14,6), dont on retire la part MRAM du HE et le résidu (§2). Le HE passe en SRAM0, que le
  NPU du HP n'utilise pas. Il y croise le DMA caméra, le LCD et le M55-HP, mais il n'est pas sur le chemin critique (un HE plus lent de
  quelques ms se verrait sur `e2e_us`, pas sur le tour).
- **Risques** : la marge d'arène tombe à 29 Kio (il faut la refaire à chaque nouveau classifieur) ; l'arène n'est plus mise à zéro au
  démarrage (TFLM n'en a pas besoin, et le rejeu le vérifie) ; une zone partagée plus grande la recouvrirait (l'`ASSERT` l'empêche).
- **Test préalable, sans build (5 min)** : en selftest v6.6, arrêter le HE par la J-Link et relire `npu_ms` avec `lire_dual.py`.
  Si l'on revient à ≈ 107 ms, la cause est confirmée. Réserve : le recadrage s'arrête aussi quand le HE ne consomme plus.
- **Protocole** : HE ON + HP v6.6 selftest, puis HE ON + HP v6.6 par défaut. À chaque fois, 40 lectures `lire_dual.py` (`npu_ms`, tour,
  `e2e_us`, HE, `dt.hook_us`, `hp_stalls`/`hp_dropped`). Le tout dans **une seule** commande `carte.py executer`, avec le sha des images
  contrôlé au début du script. Puis rejeu 48 (logits identiques à `rejeu_v65.json`) et `dual_mem_check.py`. Critère : `npu_ms` du selftest
  ≤ 112 ms, scène vide inchangée (105 ± 1), `e2e_us` sans régression de plus de 10 ms.

**Piste 34 (affichage LCD en Helium)** : pas de gain sur le tour aujourd'hui. L'affichage s'exécute sous le NPU, le travail total (69 ms)
reste en dessous du détecteur (`depasse` = 0), et il touche la SRAM0, pas la SRAM1. Il ne nuit pas non plus au NPU : un affichage plus court
mais plus dense ne charge que la SRAM0. Il deviendrait utile en « Rapide 416 » (NPU 70 ms contre 68,7 ms de travail sous le NPU, à la limite
du débordement) ou après ce correctif, si le détecteur passe sous le travail du M55.

**Conclusion actionnable** : l'agent 02 code `-DDUAL_HE_ARENA_SRAM0` (le fragment `.ld` et deux lignes de CMake, environ 1 h). Avant cela,
faire le test « HE arrêté » (5 min de carte), qui confirme ou écarte la cause. Gain attendu : −10 ± 5 ms sur le tour avec animaux, rien en
scène vide. Confiance dans la cause : environ 60 %.
