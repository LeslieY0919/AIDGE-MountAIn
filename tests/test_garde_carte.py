"""Garde-fou de la carte (hook PreToolUse) : ce qu'un agent peut lancer, ce qui reste un geste humain."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "garde_carte", Path(__file__).resolve().parents[1] / "scripts" / "dev" / "garde_carte.py")
garde = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(garde)


def test_permis():
    for c in ["python scripts/board/carte.py flasher --hp build/a.mram.bin",
              "python scripts/board/replay_chain.py --build build/x",
              'cd "$SETOOLS" && ./maintenance -c COM5 -opt getrevision getbanner gettoc getcpustatus',
              "cmake --build build/pipeline -j8", "git status"]:
        assert garde.verifier(c) is None, c


def test_refuse():
    for c in ["cd $SETOOLS && ./updateSystemPackage.exe -d",
              "./app-write-mram -p -b 55000 -c COM5",
              "cd /c/Tools/setools && app-write-mram.exe -p",
              "external/organisateur/alif_aidge_sdk/tools/flash_mram.sh --cpu HP x.bin",
              "./maintenance -c COM5 -opt eraseMRAM",
              "./maintenance -c COM5",
              "./app-provision -x",
              "echo erase | JLink.exe -device AE722F80F55D5_HP"]:
        assert garde.verifier(c), c
