#!/usr/bin/env python3
"""Vérifie sur la carte la voie Helium du prétraitement (cpp/pipeline_dual/preprocess_helium.cpp), octet par octet.

Deux arrêts par trame (J-Link, HP arrêté) : à l'entrée de ``dualpre::rgb888_to_codes_mve`` (R0 = RGB888, R2 = table,
R3 = tenseur d'entrée du détecteur), puis à l'entrée de ``ModelRunner::invoke`` (prétraitement fini, RGB inchangé).
On relit le RGB, la table et le tenseur, et on recalcule les codes en Python par la formule indépendante
``code = floor(pixel * scale + 0.5)`` (scale = 127/255 en float32, comme ``QuantLut::init``). 0 octet différent attendu.
À lancer sous le verrou : carte.py executer --quoi "…" -- python scripts/board/verif_preprocess.py --axf …
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_chain import registres, session   # noqa: E402
from selftest_chain import symboles           # noqa: E402

N = 512 * 512 * 3


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--axf", required=True)
    ap.add_argument("--inj", type=int, default=2, help="trames injectées (aléatoire, rampe)")
    ap.add_argument("--n", type=int, default=3, help="nombre de trames")
    a = ap.parse_args()
    t = symboles(a.axf)
    pre = [adr for nom, (adr, _) in t.items() if "rgb888_to_codes_mve" in nom][0] & ~1
    inv = [adr for nom, (adr, _) in t.items() if nom == "ModelRunner::invoke()" or "ModelRunner6invoke" in nom][0] & ~1
    os.makedirs("build/verif_pre", exist_ok=True)
    d = "build/verif_pre"
    # sonde : adresses des tampons (fixes d'une trame à l'autre)
    sonde, _ = session("AE722F80F55D5_HP", ["connect", "h", f"SetBP 0x{pre:08X} H", "g", "WaitHalt 5000", "regs",
                                            "ClrBP 1", "g"])
    r = [registres(x) for c, x in sonde if c == "regs"][0]
    rgb, table, tenseur = r["R0"], r["R2"], r["R3"]
    print(f"RGB 0x{rgb:08X}, table 0x{table:08X}, tenseur 0x{tenseur:08X}")
    # trames injectées (a.inj) : écrites dans le tampon RGB à l'arrêt d'entrée du prétraitement, pour couvrir les 256 valeurs
    rng = np.random.default_rng(1)
    injectees = [rng.integers(0, 256, N, dtype=np.uint8), (np.arange(N) % 256).astype(np.uint8)][: a.inj]
    for k, v in enumerate(injectees):
        v.tofile(f"{d}/inj_{k}.bin")
    cmd = ["connect", "h", f"SetBP 0x{pre:08X} H", f"SetBP 0x{inv:08X} H"]
    for i in range(a.n + len(injectees)):
        cmd += ["g", "WaitHalt 5000"]
        if i >= a.n:
            cmd += [f"loadbin {d}/inj_{i - a.n}.bin, 0x{rgb:08X}, noreset"]
        cmd += ["g", "WaitHalt 5000", "regs", f"savebin {d}/rgb_{i}.bin, 0x{rgb:08X}, 0x{N:X}",
                f"savebin {d}/in_{i}.bin, 0x{tenseur:08X}, 0x{N:X}", f"savebin {d}/tab_{i}.bin, 0x{table:08X}, 0x100"]
    cmd += ["ClrBP 1", "ClrBP 2", "g"]
    session("AE722F80F55D5_HP", cmd)
    ref_tab = np.floor(np.arange(256, dtype=np.float32) * np.float32(127 / 255) + np.float32(0.5)).astype(np.int8)
    err = 0
    for i in range(a.n + len(injectees)):
        rgb_b = np.fromfile(f"{d}/rgb_{i}.bin", np.uint8)
        sortie = np.fromfile(f"{d}/in_{i}.bin", np.int8)
        tab = np.fromfile(f"{d}/tab_{i}.bin", np.int8)
        attendu = ref_tab[rgb_b]
        diff, dtab = int((sortie != attendu).sum()), int((tab != ref_tab).sum())
        print(f"trame {i} : {sortie.size} octets, {diff} différents (table : {dtab} différents ; pixels distincts "
              f"{np.unique(rgb_b).size})")
        err += diff + dtab + (sortie.size != N)
    print("voie Helium identique à l'octet" if not err else f"ÉCHEC : {err}")
    sys.exit(1 if err else 0)


main()
