#!/usr/bin/env python3
"""Compile un même model.tosa avec plusieurs versions de Vela et dit ce qui change VRAIMENT (piste 45, cf. REQ-020).

L'estimation en millisecondes de Vela dépend de son modèle de coût, qui change d'une version à l'autre. Pour savoir si
une version ferait gagner du temps sur la carte, ce script compare donc aussi les commandes envoyées au NPU :
  - par opérateur : nombre de lignes, cycles estimés et MAC du rapport par couche (--verbose-performance) ;
  - par commande : le flux de registres (--verbose-register-command-stream) est rejoué, et chaque opération du NPU
    reçoit une signature formée des registres qu'elle lit (dimensions, blocs, noyau, échelles, activation), SAUF les
    adresses. Un registre garde sa valeur d'une opération à l'autre : ceux que l'opération ignore (la longueur des poids
    pour un POOL, la seconde entrée pour un CONV…) sont écartés, sinon deux opérations identiques paraîtraient
    différentes. Deux versions qui produisent les mêmes signatures font faire le même travail au NPU, quelle que soit
    leur estimation.

    python3 scripts/npu/comparer_vela.py exports/npu/<export>/model.tosa \\
        --ini <sdk>/alif_aidge_sdk/vela/ensemble_vela.ini \\
        --vela 5.1.0=venv-5.1.0/bin/vela 5.3.0=venv-5.3.0/bin/vela --travail scratch/vela --json resultat.json

La première version donnée sert de référence. Bibliothèque standard seule ; rien n'est écrit sur la carte.
"""
import argparse
import collections
import csv
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

COMMANDE = re.compile(r"^0x[0-9a-f]+:\s+(?:([0-9a-f]{8}) )?([0-9a-f]{4}) ([0-9a-f]{4}) - (NPU_\w+)")
ADRESSES = ("_BASE", "_REGION", "_DMA0_", "_AXI", "_BLOCKDEP")   # placement et ordonnancement, pas le calcul
POIDS = ("_WEIGHT_", "_SET_SCALE_")   # lus par les convolutions seulement
IGNORES = {"NPU_OP_CONV": ("_IFM2_",), "NPU_OP_DEPTHWISE": ("_IFM2_",), "NPU_OP_POOL": ("_IFM2_", *POIDS),
           "NPU_OP_ELEMENTWISE": ("_KERNEL_", "_IFM_PAD_", *POIDS)}
CALCUL = tuple(IGNORES)
ECHELLE_GLOBALE = 0x100   # NPU_SET_OFM_PRECISION : sinon OFM_SCALE n'est pas lu (échelle par canal)


def compiler(nom, vela, modele, ini, travail, accelerateur):
    sortie = travail / nom
    sortie.mkdir(parents=True, exist_ok=True)
    cmd = [str(vela), str(modele), "--config", str(ini), "--accelerator-config", accelerateur, "--system-config",
           "RTSS_HP_SRAM_MRAM", "--memory-mode", "Shared_Sram", "--verbose-performance",
           "--verbose-register-command-stream", "--output-dir", str(sortie)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (sortie / "journal.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode:
        sys.exit(f"Vela {nom} a échoué, voir {sortie / 'journal.txt'}")
    return sortie


def par_couche(sortie):
    """{opérateur : [lignes, cycles, MAC]} du rapport par couche."""
    total = collections.defaultdict(lambda: [0, 0.0, 0.0])
    with open(next(sortie.glob("*_per-layer.csv")), newline="", encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            t = total[f"{ligne['Original Operator']} / {ligne['NNG Operator']}"]
            t[0] += 1
            t[1] += float(ligne["Op Cycles"])
            t[2] += float(ligne["MAC Count"])
    return total


def operations(sortie):
    """Signatures des opérations du NPU, dans l'ordre : (commande, registres en vigueur hors adresses)."""
    registres, liste = {}, []
    for ligne in (sortie / "journal.txt").read_text(encoding="utf-8").splitlines():
        m = COMMANDE.match(ligne)
        if not m:
            continue
        charge, parametre, _, nom = m.groups()
        if nom.startswith("NPU_SET_"):
            registres[nom] = (parametre, charge)
        elif nom in CALCUL:
            ignores = ADRESSES + IGNORES[nom]
            if not int(registres["NPU_SET_OFM_PRECISION"][0], 16) & ECHELLE_GLOBALE:
                ignores += ("_OFM_SCALE",)
            liste.append((nom, parametre, tuple(sorted(
                (k, v) for k, v in registres.items() if not any(i in k for i in ignores)))))
    return liste


def surface(operation):
    """Nombre de valeurs produites par l'opération (hauteur × largeur × profondeur de sortie)."""
    r = {k: int(v[0], 16) for k, v in operation[2]}
    return (r["NPU_SET_OFM_HEIGHT_M1"] + 1) * (r["NPU_SET_OFM_WIDTH_M1"] + 1) * (r["NPU_SET_OFM_DEPTH_M1"] + 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("modele", type=Path, help="model.tosa de l'export")
    ap.add_argument("--vela", nargs="+", required=True, metavar="VERSION=CHEMIN")
    ap.add_argument("--ini", type=Path, required=True, help="ensemble_vela.ini du SDK")
    ap.add_argument("--travail", type=Path, required=True,
                    help="dossier des sorties de Vela (un sous-dossier par version)")
    ap.add_argument("--accelerateur", default="ethos-u55-256")
    ap.add_argument("--mhz", type=float, default=400.0)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    versions = dict(v.split("=", 1) for v in a.vela)
    with ThreadPoolExecutor() as pool:
        sorties = dict(zip(versions, pool.map(
            lambda v: compiler(v[0], v[1], a.modele, a.ini, a.travail, a.accelerateur), versions.items())))
    couches = {v: par_couche(s) for v, s in sorties.items()}
    ops = {v: operations(s) for v, s in sorties.items()}
    ref = next(iter(versions))

    print(f"{'opérateur (lignes, milliers de cycles estimés)':48s}" + "".join(f"{v:>20s}" for v in versions))
    for nom in sorted({k for c in couches.values() for k in c}, key=lambda k: -couches[ref][k][1]):
        print(f"{nom:48s}" + "".join(f"{couches[v][nom][0]:6d} {couches[v][nom][1] / 1e3:10.0f} kc" for v in versions))

    bilan = {"modele": a.modele.parent.name, "reference": ref, "versions": {}}
    print(f"\n{'version':10s}{'estimation':>14s}{'opérations NPU':>16s}{'identiques à ' + ref:>22s}"
          f"{'part des valeurs':>18s}")
    base = collections.Counter(ops[ref])
    for v in versions:
        ms = sum(c[1] for c in couches[v].values()) / (a.mhz * 1e3)
        compte = collections.Counter(ops[v])
        communes = compte & base
        types = {}
        for t in CALCUL:
            tout = sum(n * surface(o) for o, n in compte.items() if o[0] == t)
            meme = sum(n * surface(o) for o, n in communes.items() if o[0] == t)
            types[t[7:]] = {"operations": sum(n for o, n in compte.items() if o[0] == t),
                            "identiques": sum(n for o, n in communes.items() if o[0] == t),
                            "part_valeurs_identiques": round(meme / tout, 5) if tout else None}
        part = sum(n * surface(o) for o, n in communes.items()) / sum(n * surface(o) for o, n in compte.items())
        print(f"{v:10s}{ms:11.2f} ms{len(ops[v]):16d}{sum(communes.values()):22d}{100 * part:16.2f} %")
        for t, d in types.items():
            print(f"  {t:12s}{d['operations']:28d}{d['identiques']:22d}"
                  f"{100 * (d['part_valeurs_identiques'] or 0):16.2f} %")
        bilan["versions"][v] = {
            "estimation_ms": round(ms, 2), "operations": len(ops[v]), "identiques": sum(communes.values()),
            "part_valeurs_identiques": round(part, 5), "par_type": types,
            "par_operateur": {k: {"lignes": c[0], "kcycles": round(c[1] / 1e3), "mac": round(c[2])}
                              for k, c in sorted(couches[v].items())}}
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(bilan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
