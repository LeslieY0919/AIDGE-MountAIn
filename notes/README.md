# Notes d'échange

Ce dossier sert à **se tenir au courant entre membres du groupe** : ce que chacun a essayé, mesuré ou
découvert, les pièges rencontrés et les questions à trancher ensemble.

Ce n'est pas de la documentation de référence. Le contexte du défi et les décisions sont dans
[CLAUDE.md](../CLAUDE.md), l'organisation du dépôt dans [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md),
l'outillage de la carte dans [AGENTS.md](../AGENTS.md). Ici, ce sont des notes de travail : elles peuvent être
incomplètes ou fausses, et elles sont faites pour être lues, discutées et corrigées.

## Comment s'en servir

- **Une note par sujet**, nommée `AAAA-MM-JJ-sujet.md`.
- Commencer par trois lignes : **auteur**, **date**, **état**. Pour l'état, reprendre les marques de CLAUDE.md
  et dire à quoi elles s'appliquent : **[MESURÉ]** (observé en exécutant quelque chose), **[SOURCÉ]** (lu dans
  une documentation ou dans du code), **[POSÉ]** (hypothèse, à confirmer).
- Rester court : ce qu'on a essayé, ce qu'on a observé, ce que ça change pour le projet, ce qui reste à
  vérifier, et comment reproduire.
- **Pour réagir** : compléter la note en signant son ajout, ou ouvrir une issue ou une PR. Une question
  posée dans [questions-ouvertes.md](questions-ouvertes.md) reste dans la liste jusqu'à ce que quelqu'un
  y réponde.
- Une note ne décide rien. Quand une conclusion est acquise, la reporter dans CLAUDE.md, le README ou
  AGENTS.md, et le signaler dans la note.

## Notes

| Date | Note | État |
|---|---|---|
| 2026-11-17 | [Aidge → TOSA → Vela : exporter les modèles pour l'Ethos-U55](2026-11-17-aidge-vers-npu.md) | mesuré sur PC avec les outils du porteur ; MobileNetV2 sur la carte depuis le 2026-11-18 |
| 2026-11-17 | [Carte, mémoire, kit d'Alif et SDK du porteur : ce qu'on a vérifié](2026-11-17-contraintes-carte-et-kit.md) | lu dans le code du kit et du SDK, estimations Vela |
| 2026-11-20 | [SRAM6 à SRAM9 et J-Link sur le cœur HP : journal de débogage](2026-11-20-sram6-9-et-jlink.md) | mesuré sur la carte ; conclusions reportées dans AGENTS.md |
| 2026-12-08 | [Classifieur MobileNetV2 et MegaDetector officiel : entraînement, quantification, première mesure sur la carte](2026-12-08-classifieur-mobilenetv2-npu.md) | précisions mesurées sur PC, estimations Vela ; cadence et temps NPU mesurés sur la carte (classifieur, puis détecteur avec son décodeur C++) ; reporté dans AGENTS.md et GUIDE_CARTE.md |
| 2026-12-08 | [Module crop et chaîne détecteur + classifieur : sur PC de bout en bout, puis sur la carte](2026-12-08-chaine-detecteur-classifieur.md) | chaîne int8 mesurée sur PC (modèle de référence TOSA, 288 images de test) ; temps et comparaison à l'hôte mesurés sur la carte, sur une image embarquée ; reporté dans AGENTS.md et GUIDE_CARTE.md |
| 2026-12-08 | [Détecteur int8 : sorties de classe resserrées, mesure sur le NPU par rejeu d'images, pièges photographiques](2026-12-08-detecteur-int8-sur-le-npu.md) | rappel mesuré sur PC et sur la carte (NPU, images rejouées par la J-Link) ; 1 006 images annotées à la main ; origine de l'écart NPU / TOSA localisée, pas expliquée |
| 2026-12-09 | [Écart entre le NPU et le modèle de référence TOSA : un changement d'échelle perdu dans le SPPF](2026-12-09-ecart-npu-tosa-sppf.md) | cause localisée par des sondes et contournée ; la carte rend les codes de la référence (essai au démarrage, 288 images rejouées) ; SiLU en une table : 31 ms ; reporté dans AGENTS.md et GUIDE_CARTE.md |
| 2026-12-09 | [Détecteur en 416 px, classifieur à dix espèces, imagette en miroir et vote : la chaîne sur la carte](2026-12-09-resolution-dix-especes-miroir-vote.md) | précisions mesurées sur PC (TOSA) ; essais au démarrage et 586 images rejouées sur la carte, identiques à la référence ; vote rejoué hors ligne ; reporté dans AGENTS.md et GUIDE_CARTE.md |
| 2026-12-16 | [Plan de la chaîne bi-cœur HP + HE : carte mémoire, synchronisation, build, tâches](2026-12-16-plan-bi-coeur.md) | étude sur papier (code du SDK, de la chaîne et des exemples lu) ; aucun flash ni mesure ; chiffres estimés à partir des mesures du 2026-12-09 et de Vela |
| 2026-12-31 | [Clôture des pistes ouvertes, sans la carte](2026-12-31-cloture-pistes.md) | simulé (les deux cœurs dans Renode, boucle du HP) et mesuré sur PC (Vela 5.3) ; deux options de robustesse OFF par défaut, à valider sur la carte |
| en continu | [Questions ouvertes](questions-ouvertes.md) | questions |
