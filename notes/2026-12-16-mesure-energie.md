# Mesure de consommation (REQ-034, ≤ 150 mW) — préparation

> **Non mesurée — décision humaine du 2026-12-16 (aucun instrument de mesure du courant disponible) ; méthode prête ci-dessous.**

Date : 2026-12-16. Analyse seule : aucune commande sur la carte. **Aucune consommation n'a été mesurée** ; REQ-034
reste non évaluée. Étiquettes : [SOURCÉ] = lu dans un fichier cité ; [POSÉ] = hypothèse non mesurée.

## Ce que le dépôt apporte (et ne contient pas)

- Le guide Alif AUGD0020 (cavaliers, points de mesure de courant) **n'est pas dans le dépôt** : AGENTS.md ne le cite
  que pour le port série et J15. Aucun point ni cavalier de mesure de courant ne peut donc être cité ici.
- Recherche « INA », « shunt », « current sens » dans les sources du SDK : aucune mesure de courant intégrée à la
  carte n'apparaît (seuls des résultats sans rapport : télémètre ch201, cmsis-nn). Conclusion : [POSÉ] la mesure
  est **externe**.
- Les exemples d'Alif ne donnent pas de chiffre exploitable ici : `demo_pm.c` montre comment configurer des profils
  (`external/organisateur/alif_aidge_sdk/third_party/cmsis-alif/Boards/Templates/Baremetal/demo_pm.c:559-572` profil
  d'exécution ; `:751-789` profils d'arrêt, domaines et mémoires retenus), pas la puissance qu'ils donnent.

## Faits sur l'alimentation du firmware actuel

- Profil par défaut du SDK (cas général) : DC-DC en mode `DCDC_MODE_PWM`, mémoires SERAM/SRAM0/SRAM1/MRAM/FWRAM/
  BACKUP4K, MIPI, CDC200, caméra, NPU HE et HP allumés
  (`third_party/mlek/platform/source/platform_drivers.c:160-181`, branche `#else`). [SOURCÉ] Rien n'est coupé
  entre deux images.
- Pour la J-Link, nos firmwares ajoutent `PD_DBSS_MASK` au profil (`cpp/keep_debug/keep_debug.c:13-14`) ; AGENTS.md
  signale que le SDK le coupe sinon (« dbgtop OFF »). [SOURCÉ] Donc la consommation mesurée avec nos images de
  référence **inclut le sous-système de débogage**, absent d'un firmware de production.
- `cpp/extended_sram/extended_sram.cpp:46-55` allume SRAM6–9 en plus (seulement les builds qui l'utilisent). [SOURCÉ]
- Cadences : HP 400 MHz, HE 160 MHz (CLAUDE.md §2). Cadence mesurée : 5,4 img/s en 512 (AGENTS.md, bi-cœur) : la
  boucle tourne sans veille entre images. [SOURCÉ]

## Méthode recommandée [POSÉ]

Mesure externe du courant d'alimentation, moyennée sur une fenêtre longue (≥ 60 s, plusieurs tours de pipeline),
puis P = U × I.

1. Alimenter par J1 « SOC USB » seul, **J2 (PRG USB / J-Link) débranché** : la J-Link embarquée a sa propre
   consommation et fausserait le total (AGENTS.md : J1 n'alimente que la carte).
2. Intercaler un instrument de courant en série sur l'alimentation 5 V (câble USB) : analyseur USB de puissance ou
   multimètre/alimentation de laboratoire à intégration. **Matériel à fournir par l'équipe (achat ou prêt).**
3. Avant et après la fenêtre : relire `g_stats` et `g_chain` par J-Link (reconnecter J2 brièvement) pour vérifier la
   scène et le firmware (`carte.py statut`) ; une mesure sans firmware identifié ne vaut rien.
4. Limite : cette mesure donne la **carte entière** (écran, caméra, régulateurs, J-Link éventuelle), pas la puce
   seule. REQ-034 vise le système de MountainEdge : annoncer le périmètre mesuré, et ne retrancher l'écran qu'avec
   une mesure écran éteint.

**Gestes humains** : brancher l'instrument, débrancher J2 pendant la mesure, mettre la scène (écran avec images ou
scène vide). Une fois pour toutes, au lancement de la tâche avec carte.

## Scénarios

| Scénario | Firmware | État |
|---|---|---|
| Scène vide | images par défaut (HP `1c834a50`, HE `fab86c6b`) | faisable |
| 5 animaux | variante `selftest/` (HP `82fda458…`) | faisable (AGENTS.md) |
| HE seul en veille | firmware d'essai à écrire | **inexistant** |
| Écran éteint | firmware d'essai à écrire | **inexistant** |

Noter pour chaque scénario : cadence, `hp_stalls`, durée de fenêtre, tension et courant moyens.

## Leviers [POSÉ] — aucun mesuré

1. Cadence fixée (≥ 1 img/s suffit pour REQ-006, contre 5,4 mesurées) avec veille des cœurs entre images.
2. Profil d'exécution réduit : couper ce que la chaîne n'utilise pas (`default_runprof` modifiable, commentaire
   `platform_drivers.c:163-165`).
3. Mode DC-DC autre que `PWM` (`platform_drivers.c:167`, `aipm.h`) — effet à mesurer, non connu.
4. Retrait de `PD_DBSS_MASK` en production (`keep_debug.c`) : perd la lecture J-Link.
5. SRAM6–9 laissées éteintes si inutiles (`extended_sram.cpp:54`).
6. HE endormi tant qu'aucun animal n'est détecté (la scène vide est le cas fréquent, CLAUDE.md §5).
7. Écran et caméra coupés entre images ou en production (l'écran ne sert qu'à la démonstration).

## Reste à faire

- Obtenir l'instrument et le guide AUGD0020.
- Écrire les deux firmwares d'essai (HE en veille, écran éteint).
- Mesurer, enregistrer par `scripts/bench/mesures.py ajouter` (étiquette MESURÉ), comparer à 150 mW.
