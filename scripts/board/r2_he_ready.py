"""R2 (cycle 93), détail : délai entre un reset du HE seul et he_ready=1 puis la première classification.
Lecture rapide de g_dual par la J-Link (verrou tenu pendant tout l'essai). Firmware selftest.
    python scripts/board/r2_he_ready.py --axf <hp_selftest.axf> --n 3"""
import argparse, struct, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from selftest_chain import lire, symboles
from mountain import carte
ap = argparse.ArgumentParser(); ap.add_argument("--axf", required=True); ap.add_argument("--n", type=int, default=3)
a = ap.parse_args(); s = symboles(a.axf)
zones = [("dual", s["g_dual"][0], 0x60)]
for i in range(a.n):
    with carte.verrou("R2 détail", attente=900):
        b = struct.unpack_from("<24I", lire("AE722F80F55D5_HP", zones, repetitions=1, pause_ms=0)[0]["dual"])
        carte.jlink_nolock = None
    carte.jlink("AE722F80F55D5_HE", D/"jlink/reset_go.jlink", quoi="R2 : reset HE seul"); tr = time.time()
    tr_ready = tr_cls = None
    while time.time()-tr < 15 and tr_cls is None:
        r = lire("AE722F80F55D5_HP", zones, repetitions=1, pause_ms=0)[0]["dual"]; t = time.time()-tr
        d = struct.unpack_from("<24I", r)   # he_ready = champ 3, he_classified = champ 11
        if tr_ready is None and d[3] == 1 and t > 0.05: tr_ready = round(t, 2)
        if d[11] > b[11]: tr_cls = round(t, 2)
    print(i+1, "he_ready", tr_ready, "premiere_classification", tr_cls, flush=True)
    time.sleep(3)
