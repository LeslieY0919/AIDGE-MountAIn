# Autopilote — comment l'équipe d'agents travaille

Le projet avance en « autopilote » avec ClaudeDesk : un **cerveau** (orchestrateur) délègue à six agents, chacun
dans son propre worktree git, et vérifie chaque fusion. Ce dossier est le point d'entrée commun :

| Fichier | Contenu | Tenu par |
|---|---|---|
| [PLAN.md](PLAN.md) | objectif, jalons, état d'avancement | cerveau |
| [PISTES.md](PISTES.md) | les pistes d'amélioration, une fiche chacune, avec verdict chiffré | 06 Veille (fiches), cerveau (verdicts) |
| [agents/](agents/) | une fiche par agent : périmètre, fichiers, règles | cerveau |
| `artifacts/mesures/TABLEAU.md` | toutes les mesures, étiquetées (non versionné, partagé) | chaque agent, par `scripts/bench/mesures.py` |

Échéances : livrables (rapport + vidéo) avant le **2026-12-31**, soutenance le **2027-01-14**. Le rapport viendra
plus tard ; le travail produit d'abord des **chiffres rejouables** qui le nourriront.

## Le cycle d'une piste

```
hypothèse (PISTES.md) → branche exp/<sujet> → mesure PC → mesure carte → verdict chiffré → adoption ou abandon
```

1. **Hypothèse.** Une fiche dans PISTES.md : question, gain espéré, coût, mesure de décision, et la mesure de
   référence à battre.
2. **Branche d'expérience.** Le cerveau délègue avec `branche=exp/<sujet>` : ClaudeDesk crée la branche depuis
   l'état intégré (ou la reprend), y committe le travail, **sans le fusionner**. Plusieurs tâches successives
   peuvent bâtir la même expérience.
3. **Mesure PC d'abord** (référence TOSA, Vela, flottant) : elle élimine les mauvaises idées sans occuper la carte.
4. **Mesure carte** ensuite, sous verrou (`scripts/board/carte.py`), firmware de la branche flashé et noté dans
   `artifacts/carte/etat.json`. Seules ces mesures sont « MESURÉ ».
5. **Verdict** dans la fiche : chiffres, écart à la référence, commande pour rejouer.
6. **Adoption** : une tâche sans `branche=` fusionne `exp/<sujet>` (`git merge --squash`) ; ClaudeDesk la fait
   passer par la fusion vérifiée habituelle (`scripts/dev/verifier.py`). La référence du tableau des mesures est
   mise à jour. **Abandon** : la branche reste pour mémoire, le verdict est noté.

## Règles communes

- Mesurer avant d'optimiser ; comparer sur le même jeu, avec la même commande. Aucune valeur [POSÉ] présentée
  comme un fait.
- Une piste qui touche le post-traitement se valide contre la référence Python (build hôte, `make check`).
- Ne jamais réentraîner MegaDetector (CLAUDE.md §10). L'adapter (export, quantification, entrée, tuiles) est permis.
- Une seule carte : la tenir le moins longtemps possible, jamais pendant une compilation.
- Consignes de la machine et de la carte : `CLAUDE.local.md` (non versionné, recopié dans chaque worktree).

## Mise en route d'un worktree

ClaudeDesk lance, une fois par worktree neuf, `scripts/dev/preparer_worktree.py` : liens vers les données et
modèles partagés, venv léger qui importe le `mountain` du worktree, garde de la carte branché. À la main :

```sh
"C:/Dev/AIDGE/AIDGE-MountAIn/.venv/Scripts/python.exe" scripts/dev/preparer_worktree.py
```

## Tri d'une variante du détecteur : flottant d'abord

**Règle : une variante du détecteur se trie d'abord en flottant sur le GPU ; seules celles qui gagnent passent en
TOSA int8** (qui prend des heures).

```sh
python scripts/detector/eval_camera_traps.py --pt models/detector/MDV6-yolov10-c.pt --taille 512 --gpu \
    --dataset data/datasets/camera_traps/missouri --liste artifacts/res/sous_jeu_150.json --conf 0.25 --out <x>.json
```

Même JSON que l'évaluation int8 (`par_seuil_ref416`, tranches de taille, images vides signalées), ~4 s pour 150
images contre 53 à 70 s en TOSA (4 processus, avec le cache TOSA vide). Le flottant surestime le rappel de 1 à 2
points (24–48 px : +1,0 point en 416, +2,1 en 512, sur 97 boîtes, soit 1 à 2 boîtes) et signale autant ou un peu
plus d'animaux en trop : il sert à classer, pas à chiffrer. Étiquette PC ; la valeur retenue reste celle du TOSA.
Un écart flottant < 2 points entre deux variantes ne justifie pas un passage en TOSA.
