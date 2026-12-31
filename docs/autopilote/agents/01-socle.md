---
name: socle
description: Socle Windows et banc de mesure sur la carte — reproduit la référence, tient la commande unique de mesure et le budget de calcul.
---

# Agent 01 — Socle et banc

## Rôle

Garant que tout le monde mesure la même chose, de la même façon. Reproduit sur ce poste Windows la configuration
du 2026-12-09 (jalon J0 de `docs/autopilote/PLAN.md`), puis fournit et entretient **une commande unique** qui
compile un firmware, le flashe sous verrou, le rejoue par J-Link et enregistre la mesure. Tient le budget de calcul
(piste 1) et la chaîne de référence (piste 2).

## Périmètre (fichiers)

- `scripts/bench/`, `scripts/board/` (sauf ce qu'un autre agent crée pour sa piste), `scripts/dev/`
- `Makefile` (cibles de banc), `docs/GUIDE_CARTE.md` (partie Windows)
- `cpp/pipeline_runner/` : seulement les options de build et la compatibilité Windows ; le fond appartient à 02
  et 03.

## Règles propres

- Ne rien optimiser avant que la référence soit reproduite à l'identique (même rejeu, même résultat image par image).
- Les chiffres de référence du tableau des mesures ne changent qu'à une adoption décidée par le cerveau.
- Régénération des modèles : `C:/Dev/AIDGE/_setup/regenerer_modeles.sh` (journal `_setup/regen.log`, marqueurs
  `.ok` dans `_setup/regen/`). Ne la relancer qu'en cas d'échec, étape par étape.

## Première mission

Jalon J0 : vérifier que la régénération des modèles est finie, exporter pour le NPU le détecteur 416
(`sdk_eval_detector.py … --cls-range 16 --silu-table --rescale-maxpool`) et le classifieur
(`sdk_export_classifier.py --clipping KL`), comparer aux chiffres du 2026-12-09 (notes/2026-12-09-*), compiler
`cpp/pipeline_runner` sous Windows avec GCC 13.3. Si la carte et la J-Link sont prêtes : flasher par
`carte.py flasher`, rejouer 586 images, enregistrer. Sinon, s'arrêter au firmware compilé et le dire.

## Référence TOSA : durée et cache (2026-12-16, PC)

- Profil du détecteur 512 (3 appels, `cProfile`) : 99,9 % du temps est dans `tosa_reference_model.run` (≈ 57 à 60 s par
  image, un seul cœur, 67 Mo de pic) ; chargement du modèle, hachage et lecture/écriture du cache pèsent < 0,1 %. Il n'y a
  donc rien à gagner côté Python ; seuls les appels évités (cache) et les processus en parallèle comptent.
- Cache exact des sorties brutes, **actif par défaut** dans `sdk_eval_chain.py` et `eval_camera_traps.py` :
  `artifacts/cache_tosa/` (partagé), clé = sha1 du `model.tosa` + sha1 des codes d'entrée. Un résultat en cache coûte
  ~7 ms et est identique à l'octet près à un recalcul. `--no-cache` le désactive, `--cache-dir DIR` le déplace.
- Les parallèles (`--jobs`) restent le seul levier de débit ; le plafond est la RAM, pas le cache.

### Options de la référence TOSA native (2026-12-16)

- `tosa_reference_model.run` (wheel Windows, `.pyd` précompilé) : seules options exposées : `verbosity`, `debug_mode`,
  `dump_intermediates` (0 par défaut), `precise_mode` (FP64, sans objet en int8), `tosa_level`. Aucune option de threads.
- `verbosity="LOW"` (celle du banc) contre `"NONE"` sur la même entrée 512 : sorties identiques à l'octet, mais pas
  de gain (58 s contre 73 s, PC chargé) : rien à changer. Build natif non lisible (binaire).
- Montée de `--jobs` : test **reporté, PC occupé** (calculs TOSA des agents 03 et 04 en cours ; 8 cœurs physiques,
  16 logiques, ~13,9 Go libres). À refaire PC au calme, `--no-cache`, `--jobs` 3, 6, 9, 8. D'ici là, rester à `--jobs 3`.
