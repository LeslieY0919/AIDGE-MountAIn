"""Figures de la page « Performances sur la carte » (valeurs : donnees.py, sourcées dans FAITS.md)."""
from __future__ import annotations
import figures_style
import donnees as D


def tour(chemin):
    """Progression du tour de boucle, scène vide, de la v2 à la v6.3 (FAITS §2.4, MESURÉ)."""
    plt = figures_style.appliquer()
    P = figures_style.PALETTE
    fig, ax = plt.subplots(figsize=(6.6, 2.1))
    noms = [n for n, _ in D.PROGRESSION]
    vals = [x for _, x in D.PROGRESSION]
    cols = [P["roche"]] * (len(vals) - 1) + [P["hp"]]
    barres = ax.bar(range(len(vals)), vals, color=cols, width=0.62)
    for b, x in zip(barres, vals):
        ax.text(b.get_x() + b.get_width() / 2, x + 3, f"{x:g}".replace(".", ","), ha="center", fontsize=8.5,
                fontweight="bold", color=P["nuit"])
    ax.set_xticks(range(len(vals))); ax.set_xticklabels(noms, fontsize=7)
    ax.set_ylim(0, 215); ax.set_ylabel("tour (ms)")
    ax.set_xlabel("MESURÉ, carte, scène vide ; détecteur 512, 104 à 105 ms dans tous les cas", fontsize=7.5)
    ax.grid(axis="x", visible=False)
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
