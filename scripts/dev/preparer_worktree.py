"""Prépare un worktree git du dépôt (agent de l'orchestrateur, expérience) pour qu'il soit utilisable tout de suite.

Un worktree neuf n'a que les fichiers versionnés. Ce script, lancé depuis le worktree (idempotent) :

1. relie par des jonctions (Windows) ou des liens symboliques les dossiers lourds **entièrement ignorés par git**
   à ceux du dépôt principal : ``external/`` (SDK du porteur, ~500 Mo), ``exports/``, ``artifacts/``,
   ``data/datasets/``, ``data/calibration/``, ``.cache/``. ``models/`` n'est pas relié (ses ``.gitkeep`` sont
   versionnés) : ``mountain.paths`` le résout déjà vers le dépôt principal (``SHARED_ROOT``) ;
2. crée un ``.venv`` léger qui réutilise les paquets du venv principal (torch, Aidge…) mais importe le
   ``mountain`` **du worktree** : sinon un agent testerait le code du dépôt principal au lieu du sien ;
3. recopie les réglages propres à la machine, non versionnés : ``CLAUDE.local.md``,
   ``.claude/settings.local.json`` (garde-fou de la carte), ``scripts/board/env.local.sh``.

    <venv principal>/Scripts/python.exe scripts/dev/preparer_worktree.py      # depuis le worktree

Dans le dépôt principal, il ne fait que vérifier que le garde-fou est branché.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ICI / "src"))
from mountain import paths  # noqa: E402

LIENS = ["external", "exports", "artifacts", "data/datasets", "data/calibration", ".cache"]
COPIES = ["CLAUDE.local.md", ".claude/settings.local.json", "scripts/board/env.local.sh"]


def lien(lien: Path, cible: Path) -> str:
    cible.mkdir(parents=True, exist_ok=True)
    if lien.exists() or lien.is_symlink():
        try:
            if lien.resolve() == cible.resolve():
                return "déjà relié"
        except OSError:
            pass
        if lien.is_dir() and not any(lien.iterdir()):
            lien.rmdir()
        else:
            return f"EXISTE DÉJÀ (non relié, à vérifier) : {lien}"
    lien.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(lien), str(cible)], capture_output=True, text=True)
        if r.returncode:
            return f"ÉCHEC mklink : {r.stdout}{r.stderr}"
    else:
        lien.symlink_to(cible, target_is_directory=True)
    return "relié"


def venv_leger(racine: Path, principal: Path) -> str:
    venv_principal = principal / ".venv"
    cfg = venv_principal / "pyvenv.cfg"
    if not cfg.exists():
        return "pas de .venv dans le dépôt principal : rien à faire"
    home = next((l.split("=", 1)[1].strip() for l in cfg.read_text().splitlines() if l.startswith("home")), "")
    base = Path(home) / ("python.exe" if os.name == "nt" else "python3")
    venv = racine / ".venv"
    if (venv / "pyvenv.cfg").exists():
        etat = "déjà prêt"
    else:
        subprocess.run([str(base), "-m", "venv", "--without-pip", str(venv)], check=True)
        etat = "créé"
    if os.name == "nt":
        sp, sp_principal = venv / "Lib" / "site-packages", venv_principal / "Lib" / "site-packages"
    else:
        sp = next(venv.glob("lib/python*/site-packages"))
        sp_principal = next(venv_principal.glob("lib/python*/site-packages"))
    # Ordre alphabétique des .pth : le src du worktree passe AVANT les paquets partagés (dont le mountain
    # « éditable » du dépôt principal).
    (sp / "_00_worktree.pth").write_text(str(racine / "src") + "\n", encoding="utf-8")
    (sp / "_10_partage.pth").write_text(f"import site; site.addsitedir(r'{sp_principal}')\n", encoding="utf-8")
    return etat


def garde_branche(racine: Path) -> str:
    s = racine / ".claude" / "settings.local.json"
    if not s.exists():
        return "ABSENT : .claude/settings.local.json (garde-fou de la carte non branché)"
    return "branché" if "garde_carte.py" in s.read_text(encoding="utf-8") else "ABSENT du settings.local.json"


def main() -> int:
    racine, principal = paths.ROOT, paths.SHARED_ROOT
    print(f"worktree : {racine}\nprincipal : {principal}")
    if racine == principal:
        print("dépôt principal : garde-fou", garde_branche(racine))
        return 0
    for rel in LIENS:
        print(f"  {rel:<18} {lien(racine / rel, principal / rel)}")
    for rel in COPIES:
        src = principal / rel
        if src.exists():
            (racine / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, racine / rel)
            print(f"  {rel:<18} copié")
    print("  .venv             ", venv_leger(racine, principal))
    print("  garde-fou          ", garde_branche(racine))
    py = racine / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.exists():
        r = subprocess.run([str(py), "-c", "import mountain, sys; print(mountain.__file__)"],
                           capture_output=True, text=True)
        ok = r.returncode == 0 and Path(r.stdout.strip()).resolve().is_relative_to(racine.resolve())
        print("  mountain importé  ", r.stdout.strip() or r.stderr.strip()[-300:], "" if ok else "  <-- PAS CELUI DU WORKTREE")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
