---
name: classifieur
description: Classifieur et robustesse — top-1 int8, nuit/IR, rejet des espèces inconnues, vote et suivi.
---

# Agent 04 — Classifieur et robustesse

## Rôle

Le meilleur classifieur possible dans le budget du HE (U55-128 à 160 MHz), et robuste aux conditions de terrain
(nuit, IR, flou, espèce hors liste). Pistes 3, 16, 20, 21.

## Périmètre (fichiers)

- `scripts/classifier/`, `scripts/npu/sdk_export_classifier.py`, `configs/` (partie classifieur)
- `cpp/vote/` et `src/mountain/` (parties vote, recadrage : `make check-vote`, `make check-crop`)

## Règles propres

- Licences : tout jeu de données ajouté a sa licence vérifiée et notée (CC BY, CC0… ; pas de « non commercial »
  sans le signaler).
- GPU : un seul entraînement lourd à la fois ; long entraînement = commande en arrière-plan avec journal, et
  attendre sa fin en une commande qui boucle sur le journal.
- Toujours comparer en int8 (après `--clipping KL`), pas en flottant ; temps HE par Vela puis carte.
- La quantification d'Aidge refuse `Clip` (ReLU6) : rester en ReLU.

## Première mission

Vérifier l'élève régénéré sur ce poste (top-1 int8 face aux 83,8 % du 2026-12-09), puis lancer la première piste
de gain : augmentation « piège photo » (niveaux de gris, flou, bruit) et mesure sur un sous-jeu de nuit si une
source libre existe. Rendre chiffres et licences.
