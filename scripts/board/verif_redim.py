#!/usr/bin/env python3
"""Vérifie sur la carte le redimensionnement caméra Helium (cpp/pipeline_dual/camera_resize.cpp).

La J-Link arrête le HP à l'entrée de ``dual_run_chain`` (redimensionnement fait), relit la trame
brute RGB565 (``raw_image``, intacte puisque le nouveau code ne la recadre plus en place) et le tampon RGB888
(``rgb_image``), puis le binaire hôte compare ce tampon à l'ancien algorithme du SDK appliqué à la même trame.
Dans les deux cas, 0 octet différent attendu. À lancer sous le verrou : carte.py executer --quoi "…" -- python …

    python scripts/board/verif_redim.py --axf build/pipeline_dual_hp/pipeline_dual_hp.axf --hote /tmp/host_resize.exe
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_chain import session          # noqa: E402
from selftest_chain import symboles       # noqa: E402

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--axf", required=True)
    ap.add_argument("--hote", required=True, help="binaire hôte host_resize (cpp/pipeline_dual/host_test_resize)")
    ap.add_argument("--n", type=int, default=3, help="nombre de trames")
    ap.add_argument("--largeur", type=int, default=512)
    a = ap.parse_args()
    t = symboles(a.axf)
    arret = [adr for nom, (adr, _) in t.items() if "dual_run_chain" in nom][0] & ~1
    raw, rgb = t["raw_image"], (t["rgb_image"][0] + 0xB0,)   # +0xB0 : en-tête TIFF de rgb_image
    octets_rgb = a.largeur * a.largeur * 3
    erreurs = 0
    import os
    os.makedirs("build/verif_redim", exist_ok=True)
    if True:
        tmp = "build/verif_redim"
        # deux arrêts par trame : à l'entrée de get_image_data (la trame brute vient d'arriver, la caméra est au repos),
        # puis à l'entrée de dual_run_chain (le redimensionnement est fait) : la trame brute et son résultat concordent
        entree = [adr for nom, (adr, _) in t.items() if nom == "__wrap_get_image_data"][0] & ~1
        cmd = ["connect", "h", f"SetBP 0x{entree:08X} H", f"SetBP 0x{arret:08X} H"]
        for i in range(a.n):
            cmd += ["g", "WaitHalt 5000", f"savebin {tmp}/raw_{i}.bin, 0x{raw[0]:08X}, 0x{1280 * 720 * 2:X}",
                    "g", "WaitHalt 5000", "regs", f"savebin {tmp}/rgb_{i}.bin, 0x{rgb[0]:08X}, 0x{octets_rgb:X}"]
        cmd += ["ClrBP 1", "ClrBP 2", "g"]
        session("AE722F80F55D5_HP", cmd)
        for i in range(a.n):
            r = subprocess.run([a.hote, f"{tmp}/raw_{i}.bin", f"{tmp}/rgb_{i}.bin", str(a.largeur), str(a.largeur)],
                               capture_output=True, text=True)
            print(f"trame {i} : {r.stdout.strip()}")
            erreurs += r.returncode
    sys.exit(1 if erreurs else 0)

main()
