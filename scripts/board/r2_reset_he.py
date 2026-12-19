"""Validation R2 (cycle 93) : N resets du HE seul pendant le service (firmware selftest, le HE est sollicité à chaque
image). Reprise = délai entre la fin du reset et la première avancée de he_classified.
    python scripts/board/r2_reset_he.py --axf <hp_selftest.axf> --n 3 --sortie artifacts/res/r2_reset_he.json"""
import argparse, json, subprocess, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from mountain import carte
ap = argparse.ArgumentParser(); ap.add_argument("--axf", required=True); ap.add_argument("--n", type=int, default=3)
ap.add_argument("--sortie", required=True); ap.add_argument("--max", type=float, default=15)
a = ap.parse_args(); tmp = a.sortie + ".tmp"
def lire():
    subprocess.run([sys.executable, str(D/"lire_dual.py"), "--axf", a.axf, "--n", "1", "--sortie", tmp], capture_output=True)
    d = json.load(open(tmp)); return {k: d.get(k) for k in ("hp_posted","hp_collected","he_classified","hp_dropped","hp_stalls")} | {"t": time.time()}
res = []
for i in range(a.n):
    time.sleep(3); b = lire()
    carte.jlink("AE722F80F55D5_HE", D/"jlink/reset_go.jlink", quoi="R2 : reset HE seul"); tr = time.time()
    rep = None; serie = []
    while time.time()-tr < a.max:
        l = lire(); serie.append(dict(dt=round(l["t"]-tr,2), **{k:v for k,v in l.items() if k!="t"}))
        if rep is None and l["he_classified"] > b["he_classified"]: rep = round(l["t"]-tr, 2); break
        time.sleep(0.1)
    time.sleep(3); f = lire()
    r = dict(essai=i+1, avant=b, reprise_s=rep, apres=f, stalls_apres=f["hp_stalls"], serie=serie[-3:])
    res.append(r); print(i+1, "reprise_s", rep, "avant", b["he_classified"], "apres", f["he_classified"], "collected", b["hp_collected"], f["hp_collected"], "dropped", f["hp_dropped"], flush=True)
json.dump(res, open(a.sortie, "w"), indent=1)
