"""Crée ou met à jour le projet ClaudeDesk « AIDGE MountAIn » à partir des fiches du dépôt.

Source unique : docs/autopilote/agents/*.md (frontmatter name/description, titre « # Agent NN — Nom », corps = rôle).

    <espace>/AIDGE MountAIn/_dossier.json              projet (cwd = racine du dépôt principal, type logiciel)
    <espace>/AIDGE MountAIn/<NN Nom>/_dossier.json     un thème par agent, notes = fiche
    <espace>/AIDGE MountAIn/_orchestrateur.suite.json  réglages préparés (isolation, vérification, préparation),
                                                       seulement s'il n'y a encore aucun orchestrateur (--suite pour forcer)

Les notes des thèmes sont réécrites à chaque synchro ; les conversations ne sont jamais touchées. Le budget n'est pas
fixé ici : il se choisit dans ClaudeDesk.

Usage : python scripts/dev/sync_claudedesk.py [--espace <racine ClaudeDesk>] [--suite] [--essai]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENTS = REPO / "docs" / "autopilote" / "agents"
PROJET = "AIDGE MountAIn"


def racine_principale() -> Path:
    """Le dépôt principal, même si le script est lancé depuis un worktree."""
    git = REPO / ".git"
    if git.is_file():
        m = re.match(r"gitdir:\s*(.+)", git.read_text(encoding="utf-8").strip())
        if m:
            d = Path(m.group(1))
            if not d.is_absolute():
                d = (REPO / d).resolve()
            if d.parent.name == "worktrees":
                return d.parent.parent.parent
    return REPO


PRINCIPAL = racine_principale()
PYTHON = PRINCIPAL / ".venv" / "Scripts" / "python.exe"

NOTES_PROJET = f"""Type : Logiciel ou application.

Défi AIDGE MountAIn : chaîne détection (MegaDetector v6, YOLOv10-c) → classification (MobileNetV2, 10 espèces des
Alpes) sur la carte Alif Ensemble E7 AppKit (M55-HP + U55-256, M55-HE + U55-128), via la chaîne Eclipse AIDGE.
Livrables avant le 2026-12-31, soutenance le 2027-01-14. C'est un concours : viser la meilleure chaîne mesurée.

Lire d'abord : CLAUDE.md (projet, exigences), AGENTS.md (carte, faits mesurés), CLAUDE.local.md (ce poste, la
carte, les règles de l'autopilote), docs/autopilote/ (procédure, PLAN.md, PISTES.md, fiches des agents).

Chaque thème est un AGENT (fiche dans ses notes et dans docs/autopilote/agents/). Une seule carte, partagée sous
verrou (scripts/board/carte.py). Flash des images HP/HE permis par carte.py seulement ; interdits : mise à jour SE,
OTP, clés, LCS, effacement. Commits locaux faits par ClaudeDesk, l'humain pousse ; jamais de Co-Authored-By.

Dépôt principal : {PRINCIPAL}"""

OBJECTIF = """Faire gagner au groupe le défi AIDGE MountAIn : la meilleure chaîne détection → classification sur la carte Alif E7, mesurée et rejouable.

Suivre docs/autopilote/PLAN.md (jalons J0 à J4) et docs/autopilote/PISTES.md. Dans l'ordre de valeur :
1. J0 — reproduire sur ce poste Windows la configuration du 2026-12-09 (exports NPU, firmware, rejeu J-Link) et disposer d'une commande unique de mesure sur la carte.
2. J1 — les deux cœurs : détecteur sur HP, classifieur sur HE, mémoire partagée (REQ-024/025/026), puis pipelining.
3. J2 — les petits animaux (24–48 px retrouvés ≈ 1 fois sur 2) : entrée 16:9, résolution, tuiles, SRAM étendue.
4. J3 — classifieur et robustesse (top-1 int8, nuit/IR, rejet des inconnus).
5. J4 — terrain : vraie caméra, énergie, affichage pour la vidéo.
En continu : 06 Veille propose de nouvelles pistes chiffrées.

Méthode : chaque piste incertaine se fait sur une branche d'expérience (`branche=exp/<sujet>`), mesurée sur PC puis sur la carte, et n'est fusionnée que si ses chiffres battent la référence (artifacts/mesures/TABLEAU.md). Tenir PLAN.md et PISTES.md à jour (verdicts chiffrés). Le rapport viendra plus tard ; rien n'est figé, d'autres pistes pertinentes peuvent s'ajouter."""

NOTE_SUITE = """Décisions de l'humain pour cette session (2026-12-15) :
1. Flash : les agents peuvent flasher les images applicatives HP/HE sans demander, une à la fois, UNIQUEMENT par `python scripts/board/carte.py flasher …` (verrou de la carte, TOC à deux entrées, état noté). Toujours interdits : mise à jour du firmware SE (updateSystemPackage), OTP, clés, LCS, effacement de la MRAM.
2. Git : commits et branches locaux (ClaudeDesk committe), une branche par expérience (`branche=exp/<sujet>`). L'humain pousse et ouvre les PR lui-même : ne jamais pousser.
3. Modèles : tout est régénéré sur ce poste (RTX 5070 Ti). Une régénération tourne déjà (C:/Dev/AIDGE/_setup/regen.log, marqueurs .ok dans _setup/regen/) : la laisser finir, ne pas la relancer en double.
4. Périmètre prioritaire : HP + HE réels, petits animaux, robustesse terrain. Le rapport est pour plus tard.
5. Un agent (06 Veille) cherche des améliorations au fil du projet ; donne-lui une tâche de veille de temps en temps, surtout après un verdict.
6. Avant la carte : l'humain doit installer SEGGER J-Link, brancher la carte sur PRG USB (J2) et configurer SETOOLS (`tools-config`). Tant que `python scripts/board/carte.py statut` ne voit pas la carte, ne délègue que du travail PC, et demande ces gestes par @@HUMAIN au moment où J0 en a besoin.
Démarrage conseillé : 01 Socle (J0), 02 Bi-cœur (étude, sans flash), 03 Résolution (référence petits animaux sur PC) et 06 Veille en parallèle ; 04 Classifieur quand l'élève régénéré existe."""


def lire_fiche(path: Path) -> dict:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"{path.name} : frontmatter manquant")
    body = m.group(2).strip()
    titre = re.search(r"^# Agent (\d+) — (.+)$", body, re.M)
    if not titre:
        raise SystemExit(f"{path.name} : titre « # Agent NN — Nom » manquant")
    return {"theme": f"{titre.group(1)} {titre.group(2).strip()}", "body": body, "file": path}


def ecrire(path: Path, data: dict, essai: bool) -> None:
    if essai:
        print(f"[essai] {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def dossier(folder: Path, kind: str, cwd: str, notes: str, icon: str, essai: bool, extra: dict | None = None) -> None:
    f = folder / "_dossier.json"
    data = {"cwd": "", "icon": "", "kind": kind, "notes": "", "recap": "", "recapTime": 0}
    if f.exists():
        data.update(json.loads(f.read_text(encoding="utf-8")))
    data.update({"kind": kind, "cwd": cwd, "notes": notes, "icon": icon, **(extra or {})})
    ecrire(f, data, essai)


def reglages() -> dict:
    py = str(PYTHON).replace("/", "\\")
    return {
        "objective": OBJECTIF,
        "projectKind": "software",
        "allowNewAgents": True,
        "brainReadOnly": True,
        "brainPush": False,
        "createRemote": False,
        "agentGit": "commit",
        "isolation": {
            "enabled": True,
            # cmd.exe /d /s /c "<commande>" : pas de guillemets dans la commande (chemins sans espace).
            "setupCommand": f"{py} scripts\\dev\\preparer_worktree.py",
            "setupTimeoutSeconds": 900,
            "verifyCommand": ".venv\\Scripts\\python.exe scripts\\dev\\verifier.py",
            "verifyTimeoutSeconds": 900,
            "maxFixRounds": 2,
            "autoResolve": True,
            "pushTarget": False,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--espace", type=Path, default=Path.home() / "Documents" / "ClaudeDesk")
    ap.add_argument("--suite", action="store_true", help="réécrire _orchestrateur.suite.json même si un orchestrateur existe")
    ap.add_argument("--essai", action="store_true", help="n'écrit rien, affiche ce qui serait écrit")
    args = ap.parse_args()

    fiches = [lire_fiche(p) for p in sorted(AGENTS.glob("[0-9][0-9]-*.md"))]
    if not fiches:
        raise SystemExit(f"aucune fiche dans {AGENTS}")
    projet = args.espace / PROJET
    dossier(projet, "project", str(PRINCIPAL), NOTES_PROJET, "code", args.essai, {"projectKind": "software"})
    for a in fiches:
        notes = (a["body"] + "\n\n(Fiche synchronisée depuis docs/autopilote/agents/"
                 f"{a['file'].name} : la modifier là, puis relancer scripts/dev/sync_claudedesk.py.)")
        dossier(projet / a["theme"], "folder", "", notes, "agent", args.essai)
        print(f"{a['theme']:<28} notes à jour")

    suite = projet / "_orchestrateur.suite.json"
    if args.suite or not (projet / "_orchestrateur.json").exists():
        ecrire(suite, {"settings": reglages(), "note": NOTE_SUITE}, args.essai)
        print(f"réglages préparés : {suite}")
    else:
        print("orchestrateur existant : réglages non touchés (--suite pour les préparer quand même)")
    print(f"projet ClaudeDesk : {projet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
