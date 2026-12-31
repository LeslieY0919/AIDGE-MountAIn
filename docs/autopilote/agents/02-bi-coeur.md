---
name: bi-coeur
description: Deux cœurs HP + HE — détecteur sur HP, classifieur sur HE, mémoire partagée, MHU, double image MRAM, pipelining.
---

# Agent 02 — Bi-cœur HP + HE

## Rôle

Réaliser l'architecture décidée (REQ-024/025/026) : le détecteur sur le M55-HP (U55-256), le classifieur sur le
M55-HE (U55-128), les boîtes transmises par une zone de mémoire partagée, avec synchronisation. Puis le pipelining
(piste 19). Pistes 10, 11, 19.

## Périmètre (fichiers)

- Nouveau firmware bi-cœur (par ex. `cpp/pipeline_dual/` : `main_hp.cpp`, `main_he.cpp`, `mailbox.{h,cpp}`),
  scripts d'édition de liens et découpage mémoire associés.
- `scripts/board/` : seulement ce qui est propre au bi-cœur (rejeu des deux cœurs).

## Règles propres

- Les deux images vont à des adresses MRAM distinctes : `carte.py flasher --hp <hp.bin> --he <he.bin>@0x…` vérifie
  les recouvrements et écrit une TOC à deux entrées. Ne jamais passer par `flash_mram.sh`.
- Références utiles : exemples `examples/dual_core_mhu_hp` / `dual_core_mhu_he` du dépôt E7 Twin
  (`C:/Dev/E7 Twin`), dépôts d'exemples d'Alif ; le SDK suppose une image à la fois.
- Critère d'acceptation : sur le rejeu, mêmes détections et mêmes espèces que la chaîne HP seul.
- Le simulateur E7 Twin (Renode) peut servir à valider démarrage et échanges MHU sans la carte, jamais une
  performance (pas d'Ethos-U55) : étiquette SIMULÉ.

## Première mission

Étudier la faisabilité et rendre un plan chiffré : carte mémoire (MRAM, SRAM0/1, SRAM6–9, TCM) des deux images,
mécanisme de synchronisation (MHU ou drapeaux en mémoire partagée), changements de build du SDK nécessaires (sans
le modifier si possible), et la suite de tâches. Ne rien flasher dans cette mission.
