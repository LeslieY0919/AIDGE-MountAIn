"""Figures de la page « Performances sur la carte » (valeurs : donnees.py, sourcées dans FAITS.md)."""
from __future__ import annotations
import figures_style
import donnees as D


def tour(chemin):
    plt = figures_style.appliquer()
    P = figures_style.PALETTE
    fig, ax = plt.subplots(figsize=(6.6, 2.5))
    lignes = ["5 animaux · HE (en parallèle)", "5 animaux · HP", "Scène vide · HP"]
    seg = [("Capture caméra", "#8d99a6"), ("Prétraitement", P["roche"]), ("Détecteur 512", P["hp"]),
           ("Affichage", "#b9c4cf"), ("Recadrage", "#6fa8c7"),
           ("Reste (scène vide : mesuré ; 5 animaux : calculé, non décomposé)", P["brume"]),
           ("Classification 5 imagettes", P["he"])]
    V = D.TOUR_V2
    vals = {
        2: [D.v(V["capture_ms"]), D.v(V["prepro_ms"]), D.v(V["detecteur_ms"]), D.v(V["affichage_ms"]), 0,
            D.v(V["reste_ms"]), 0],
        1: [0, D.v(D.TOUR["cinq"]["prepro_ms"]), D.v(D.TOUR["cinq"]["detecteur_ms"]), 0,
            D.v(D.TOUR["cinq"]["recadrage_ms"]), D.reste("cinq"), 0],
        0: [0, 0, 0, 0, 0, 0, D.v(D.HE_CINQ_MS)],
    }
    for y, vs in vals.items():
        gauche = 0
        for (nom, col), val in zip(seg, vs):
            if val:
                ax.barh(y, val, left=gauche, color=col, height=0.55, edgecolor="white",
                        label=None)
                if val >= 15:
                    ax.text(gauche + val / 2, y, f"{val:g}".replace(".", ","), ha="center", va="center",
                            color="white" if col != P["brume"] else P["nuit"], fontsize=8.5, fontweight="bold")
                gauche += val
        if y != 0:
            ax.text(gauche + 3, y, f"tour {D.v(V['tour_ms']) if y == 2 else D.v(D.TOUR['cinq']['tour_ms']):g} ms".replace(".", ","),
                    va="center", fontsize=8.5, color=P["nuit"])
    ax.set_yticks(range(3)); ax.set_yticklabels(lignes)
    ax.set_xlabel("ms (MESURÉ, carte ; sur 5 animaux, le reste est une différence calculée)")
    ax.set_xlim(0, 260); ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=n) for n, c in seg], ncol=3, fontsize=6.5, frameon=False,
              loc="upper center", bbox_to_anchor=(0.45, 1.42))
    fig.savefig(chemin); plt.close(fig)


def resolutions(chemin):
    plt = figures_style.appliquer()
    P = figures_style.PALETTE
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.1))
    r = list(D.RESOLUTIONS)
    ms = [D.v(D.RESOLUTIONS[k]["ms"]) for k in r]
    ar = [D.v(D.RESOLUTIONS[k]["arene_o"]) / 1e6 for k in r]
    for ax, ys, titre, col, fmt in ((a, ms, "Détecteur sur la carte (ms)", P["hp"], "{:g}"),
                                    (b, ar, "Arène occupée (millions d'octets)", P["partage"], "{:.2f}")):
        barres = ax.bar([str(k) for k in r], ys, color=col, width=0.6)
        for x, y in zip(barres, ys):
            ax.text(x.get_x() + x.get_width() / 2, y, fmt.format(y).replace(".", ","), ha="center", va="bottom", fontsize=8)
        ax.set_title(titre, fontsize=9.5); ax.set_xlabel("entrée carrée (px)"); ax.grid(axis="x", visible=False)
        ax.set_ylim(0, max(ys) * 1.18)
    fig.tight_layout(); fig.savefig(chemin); plt.close(fig)
