#!/usr/bin/env python3
"""Tests hôtes du double tampon RGB du HP (cpp/pipeline_dual/double_tampon.cpp), HAL et caméra simulés :
  - host_dt : 1 000 tours ; alternance stricte des deux tampons, image du tour intacte sous le NPU, échecs rattrapés ;
  - host_dt_muette_0 et _500 : la caméra se tait ; sans DUAL_CAMERA_DELAI_MS le HP attend sans fin, avec elle il passe
    en Défaut.

Demande CMake et un compilateur C++ ; ni carte ni modèle.

    python tests/check_double_tampon_cpp.py
"""

import subprocess
import sys

from mountain import paths

SOURCE = paths.ROOT / "cpp" / "pipeline_dual" / "host_test_double_tampon"
BUILD = paths.ROOT / "build" / "host_double_tampon"


def main() -> int:
    for cmd in (["cmake", "-S", str(SOURCE), "-B", str(BUILD)], ["cmake", "--build", str(BUILD)]):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print((r.stdout + r.stderr)[-3000:])
            return 1
    echec = 0
    for nom in ("host_dt", "host_dt_muette_0", "host_dt_muette_500"):
        exe = next(p for p in (BUILD / f"{nom}.exe", BUILD / nom) if p.exists())
        r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=120)
        print(r.stdout.strip())
        echec |= r.returncode
    return echec


if __name__ == "__main__":
    sys.exit(main())
