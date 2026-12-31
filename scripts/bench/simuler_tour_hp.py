"""Simulation du tour du HP (caméra, NPU, travail sous le NPU), calée sur des mesures de la carte (piste 43).

Étiquette de tout ce que ce script affiche : SIMULÉ. Il ne remplace pas une mesure sur la carte : il dit si des mesures
déjà faites sont cohérentes entre elles, puis ce qu'un autre ordre de travail donnerait.

Modèle. Le capteur tourne en flux libre, une trame toutes les T ms. Une capture armée à l'instant t attend le début de
la trame suivante, puis sa lecture (720 lignes sur 1000). Le HP enchaîne : avant le NPU, NPU (avec le travail caché
dessous), après le NPU. Un tour finit quand le NPU ET le travail caché ont fini (cpp/pipeline_dual/npu_hook.c).
camera_start() est bloquante (commande I2C, puis départ du CPI) : la capture est armée à son retour, et sa durée est
déjà dans le redimensionnement mesuré (dt_cam_us - dt_attente_us, cpp/pipeline_dual/double_tampon.cpp).

Un seul inconnu, T, doit rester compatible avec cinq valeurs MESURÉES (notes/2026-12-19-annexe-rapide.md, cycle 107, et
AGENTS.md) : tour en 512, 416 et 320, attente de la caméra en 512 et en 320. Toutes ne pèsent pas autant : en 512 le NPU
fixe le tour, la mesure dit seulement que la caméra ne fait jamais attendre ; ce sont les deux tours presque égaux en
416 et en 320, avec des durées de calcul très différentes, qui fixent T.

Usage :
  python scripts/bench/simuler_tour_hp.py                # calage de T, puis comparaison des ordres de travail en 512
  python scripts/bench/simuler_tour_hp.py --trame 40.0   # période relevée sur la carte : c'est elle qui fixe la marge
  python scripts/bench/simuler_tour_hp.py --json res.json
"""
import argparse
import json
import math
from dataclasses import dataclass, replace

LIGNES_ACTIVES = 720 / 1000   # part de la trame pendant laquelle l'image est lue (frame_length_lines = 1000)


@dataclass(frozen=True)
class Config:
    """Durées en ms, MESURÉES sur la carte sauf mention contraire."""
    nom: str
    avant: float          # prétraitement, avant le lancement du NPU
    npu: float            # calcul du NPU seul
    apres: float          # décodage, publication, reste du tour
    redim: float          # vidage du cache + redimensionnement + camera_start() (dt_cam_us - dt_attente_us)
    affichage: float      # dessin sous le NPU
    recadrage: float = 0.0   # imagettes de l'image précédente, en tête du travail sous le NPU (v6.6)


# avant + apres = tour - détecteur ; affichage = travail sous le NPU - dt_cam_us (mêmes relevés)
C512 = Config("512, scène vide", 3.0, 105.0, 1.65, 34.5, 18.8)
C416 = Config("416, scène vide", 2.0, 59.0, 6.9, 26.6, 13.3)
C320 = Config("320, scène vide", 1.2, 31.2, 1.4, 18.1, 7.3)
C512_5 = Config("512, 5 animaux", 3.0, 108.5, 6.55, 34.8, 19.5, 14.5)
# (configuration, tour mesuré, attente de la caméra mesurée ou None)
MESURES = [(C512, 109.65, 0.0), (C416, 79.8, None), (C320, 79.4, 51.4)]

ORDRES = {
    "v6.7": "recadrage, attente + redimensionnement, relance de la caméra, affichage",
    "fraîche A": "recadrage, lancement, attente + redimensionnement, affichage (ordre de la fiche 43)",
    "fraîche B": "lancement, recadrage, affichage, puis attente + redimensionnement",
}


def fin_capture(armee, trame):
    """Instant où l'image d'une capture armée à `armee` est complète : trame suivante du flux libre, puis lecture."""
    debut_trame = math.ceil(armee / trame - 1e-9) * trame
    return debut_trame + LIGNES_ACTIVES * trame


def simuler(c, ordre, trame, relance=2.0, tours=4000, ecarter=200):
    """Rend les moyennes par tour. `relance` : durée de camera_start() [POSÉ, 1 à 5 ms], déjà comprise dans c.redim ;
    elle ne change que l'instant où elle est payée. Âge d'une image : de la fin de sa lecture au lancement du NPU qui la
    traite."""
    t = 0.0
    prete = fin_capture(0.0, trame)            # main() lance une capture avant la boucle
    recue = 0.0                                # fin de lecture de l'image que le NPU va traiter à ce tour
    durees, attentes, ages, deborde = [], [], [], 0
    for tour in range(tours):
        debut = t
        npu = debut + c.avant
        age = npu - recue
        t = npu
        if ordre == "v6.7":
            t += c.recadrage
            attente = max(0.0, prete - t)
            suivante = prete
            t += attente + c.redim             # camera_start() en dernier : la capture suivante est armée ici
            prete = fin_capture(t, trame)
            t += c.affichage
        else:
            if ordre == "fraîche A":
                t += c.recadrage + relance
                suivante = fin_capture(t, trame)
            else:
                t += relance
                suivante = fin_capture(t, trame)
                t += c.recadrage + c.affichage
            attente = max(0.0, suivante - t)
            t += attente + c.redim - relance
            if ordre == "fraîche A":
                t += c.affichage
        fin_npu = npu + c.npu
        deborde_ici = t > fin_npu
        t = max(t, fin_npu) + c.apres
        recue = suivante
        if tour >= ecarter:
            durees.append(t - debut)
            attentes.append(attente)
            ages.append(age)
            deborde += deborde_ici
    n = len(durees)
    return {"tour_ms": sum(durees) / n, "tour_max_ms": max(durees), "attente_ms": sum(attentes) / n,
            "age_ms": sum(ages) / n, "age_min_ms": min(ages), "age_max_ms": max(ages),
            "deborde_pct": 100.0 * deborde / n}


def ecart(trame):
    """Plus grand écart (ms) entre le modèle et les cinq mesures, et le détail."""
    detail = []
    for c, tour, attente in MESURES:
        r = simuler(c, "v6.7", trame, tours=900, ecarter=100)
        detail.append((c.nom, "tour", tour, r["tour_ms"]))
        if attente is not None:
            detail.append((c.nom, "attente", attente, r["attente_ms"]))
    return max(abs(m - s) for _, _, m, s in detail), detail


def marge(c, ordre, trame):
    """Temps de NPU qui reste (ms) quand la capture est armée au plus mal, juste après un début de trame. La durée de
    camera_start() n'y change rien : payée en tête au lieu de la fin, elle est dans c.redim dans les deux cas."""
    capture = trame + LIGNES_ACTIVES * trame
    if ordre == "fraîche A":
        return c.npu - (c.recadrage + capture + c.redim + c.affichage)
    return c.npu - (max(capture, c.recadrage + c.affichage) + c.redim)


def caler():
    """T de 20 à 90 ms par pas de 0,05 : la meilleure valeur, et la meilleure à plus de 3 ms d'elle."""
    essais = [(ecart(20 + 0.05 * k)[0], 20 + 0.05 * k) for k in range(1401)]
    meilleur = min(essais)
    second = min(e for e in essais if abs(e[1] - meilleur[1]) > 3.0)
    return meilleur, second


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--relance", type=float, default=2.0, help="durée de camera_start() en ms [POSÉ]")
    ap.add_argument("--trame", type=float, help="période de la caméra en ms relevée sur la carte, au lieu du calage")
    ap.add_argument("--json", help="écrit les résultats dans ce fichier")
    args = ap.parse_args()

    (err, trame), (err2, trame2) = caler()
    print(f"Calage : T = {trame:.2f} ms ({1000 / trame:.1f} trames/s), écart maximal {err:.2f} ms sur cinq mesures")
    print(f"  meilleure valeur à plus de 3 ms de celle-ci : T = {trame2:.2f} ms, écart {err2:.1f} ms")
    if args.trame:
        trame, err = args.trame, ecart(args.trame)[0]
        print(f"  T imposée : {trame:.2f} ms, écart maximal {err:.2f} ms avec les cinq mesures")
    for t in (1000 / 30, trame, 2 * trame):
        e, detail = ecart(t)
        print(f"  T = {t:5.2f} ms, écart maximal {e:5.1f} ms : " +
              " ; ".join(f"{n} {q} {m:g} -> {s:.1f}" for n, q, m, s in detail))

    resultats = {"trame_ms": trame, "ecart_calage_ms": err, "relance_ms": args.relance, "ordres": [],
                 "sensibilite": []}
    print("\nOrdres de travail sous le NPU, SIMULÉ :")
    for nom, texte in ORDRES.items():
        print(f"  {nom} : {texte}")
    print(f"\n{'configuration':18s} {'ordre':10s} {'tour':>7s} {'max':>7s} {'âge moyen':>10s} {'âge min-max':>13s} "
          f"{'déborde':>8s}")
    for c in (C512, C512_5):
        for ordre in ORDRES:
            r = simuler(c, ordre, trame, args.relance)
            resultats["ordres"].append({"configuration": c.nom, "ordre": ordre, **r})
            print(f"{c.nom:18s} {ordre:10s} {r['tour_ms']:7.1f} {r['tour_max_ms']:7.1f} {r['age_ms']:10.0f} "
                  f"{r['age_min_ms']:6.0f}-{r['age_max_ms']:<6.0f} {r['deborde_pct']:6.0f} %")

    print("\nMarge de l'ordre fraîche B selon la période de la caméra, connue par calage seulement. "
          "Marge : temps de NPU restant au pire cas")
    for c in (C512, C512_5):
        for trame_essai in (trame - 1.0, trame, trame + 0.5, trame + 1.0, trame + 2.0):
            ref = simuler(c, "v6.7", trame_essai, args.relance)["tour_ms"]
            r = simuler(c, "fraîche B", trame_essai, args.relance)
            m = marge(c, "fraîche B", trame_essai)
            resultats["sensibilite"].append({"configuration": c.nom, "trame_essai_ms": trame_essai,
                                             "marge_ms": m, **r})
            print(f"  {c.nom:16s} T {trame_essai:5.2f} ms : marge {m:+5.1f} ms, "
                  f"tour {ref:.1f} -> {r['tour_ms']:.1f} ms (max {r['tour_max_ms']:.1f}), âge {r['age_ms']:.0f} ms, "
                  f"déborde {r['deborde_pct']:.0f} %")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(resultats, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
