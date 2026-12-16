#!/usr/bin/env python3
"""Test hôte de la boîte aux lettres HP/HE (cpp/dual_mailbox/, cf. REQ-026) : deux fils d'exécution, 2 x 200 000
échanges (séquentiels puis en pipeline), contrôle des données, des compteurs et des délais bornés.

Demande CMake et un compilateur C++ ; ni carte ni modèle.

    python tests/check_mailbox_cpp.py
"""

import subprocess
import sys

from mountain import paths

SOURCE = paths.ROOT / "cpp" / "dual_mailbox" / "host_test"
BUILD = paths.ROOT / "build" / "host_mailbox"


def main() -> int:
    for cmd in (["cmake", "-S", str(SOURCE), "-B", str(BUILD)], ["cmake", "--build", str(BUILD)]):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print((r.stdout + r.stderr)[-3000:])
            return 1
    exe = next(p for p in (BUILD / "host_mailbox.exe", BUILD / "host_mailbox") if p.exists())
    r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=300)
    print(r.stdout.strip())
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
