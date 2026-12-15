"""Garde-fou de la carte : hook PreToolUse de Claude Code sur l'outil Bash.

Décision de l'utilisateur (2026-12-15) pour le travail en autopilote : les agents flashent librement
l'application (HP et HE), **un seul à la fois, par ``scripts/board/carte.py``**. Restent des gestes humains, refusés
ici : mise à jour du firmware du Secure Enclave, effacement de la MRAM, OTP, clés, état de cycle de vie, et les
outils SETOOLS de provisionnement. ``maintenance`` n'est permis qu'en lecture (options ``get…``).

Entrée : le JSON du hook sur stdin. Sortie : code 2 + message sur stderr pour refuser (Claude Code renvoie le
message à l'agent), 0 sinon. Branché par ``.claude/settings.local.json`` (voir ``scripts/dev/preparer_worktree.py``).
"""

from __future__ import annotations

import json
import re
import sys

INTERDITS = [
    (r"updateSystemPackage", "mise à jour du firmware du Secure Enclave (irréversible) : geste humain"),
    (r"\bapp-(provision|secure-debug|gen-rot|assets-gen|sign-image)\b", "outil SETOOLS de provisionnement / clés"),
    (r"(?i)\bJLink(Exe|\.exe)?\b.*\berase\b|\berase\b.*\bJLink", "effacement par la J-Link"),
    (r"flash_mram\.sh", "flash sans verrou : utiliser python scripts/board/carte.py flasher …"),
    (r"(?<![\w/\\-])(\./)?app-write-mram(\.exe)?\b", "flash sans verrou : utiliser python scripts/board/carte.py flasher …"),
]


def verifier(commande: str) -> str | None:
    """Raison du refus, ou None si la commande est permise."""
    for motif, raison in INTERDITS:
        if re.search(motif, commande, flags=re.IGNORECASE):
            # « carte.py flasher » appelle app-write-mram lui-même : seule la mention dans un texte d'aide passe.
            return raison
    m = re.search(r"\bmaintenance(\.exe)?\b(.*)", commande)
    if m:
        options = re.findall(r"-opt\s+((?:\w+\s*)+)", m.group(2))
        mots = " ".join(options).split()
        if not mots or any(not mot.lower().startswith("get") for mot in mots):
            return "maintenance n'est permis qu'en lecture (-opt getrevision getbanner gettoc getcpustatus …)"
    return None


def main() -> int:
    try:
        entree = json.load(sys.stdin)
    except ValueError:
        return 0
    if entree.get("tool_name") != "Bash":
        return 0
    commande = (entree.get("tool_input") or {}).get("command", "")
    raison = verifier(commande)
    if raison:
        print(f"Refusé par le garde-fou de la carte : {raison}. Règles : CLAUDE.local.md, « La carte ».",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
