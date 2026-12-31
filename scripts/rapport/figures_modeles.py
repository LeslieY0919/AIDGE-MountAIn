"""Figures des pages détecteur et classifieur (valeurs : donnees.py, sourcées dans FAITS.md)."""
from __future__ import annotations
import figures_style
import donnees as D


def _etiq(ax, barres, fmt="{:g}", dy=0):
    for b in barres:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h, fmt.format(h).replace(".", ","), ha="center", va="bottom", fontsize=8.5)


def gain_cout(chemin):
    plt = figures_style.appliquer(); P = figures_style.PALETTE
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.3))
    g = D.GAIN_512
    br = a.bar(["416", "512"], [D.v(g["cadence_416"]), D.v(g["cadence_512"])], color=[P["roche"], P["hp"]], width=0.55)
    _etiq(a, br); a.set_title("Cadence, scène vide (img/s)\nMESURÉ", fontsize=9.5); a.set_ylim(0, 10.5)
    br = b.bar(["416", "512"], [D.v(g["rappel_416"]), D.v(g["rappel_512"])], color=[P["roche"], P["he"]], width=0.55)
    _etiq(b, br); b.set_title("Animaux de 24 à 48 px retrouvés (%)\nPC, 97 boîtes", fontsize=9.5); b.set_ylim(0, 75)
    for ax in (a, b):
        ax.set_xlabel("entrée carrée (px)"); ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(chemin); plt.close(fig)


def quantification(chemin):
    plt = figures_style.appliquer(); P = figures_style.PALETTE
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    noms = [n for n, _ in D.RAPPEL_QUANT]; vals = [x for _, x in D.RAPPEL_QUANT]
    br = ax.bar(noms, vals, color=[P["alerte"], P["partage"], P["hp"], P["roche"]], width=0.6)
    _etiq(ax, br); ax.set_ylim(70, 97); ax.set_ylabel("animaux retrouvés (%)")
    ax.set_title("Détecteur officiel en 320 : le rappel int8 remonte près du flottant (PC, 296 images)", fontsize=9.5)
    ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(chemin); plt.close(fig)


def top1(chemin):
    plt = figures_style.appliquer(); P = figures_style.PALETTE
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.0), gridspec_kw=dict(width_ratios=[5, 3]))
    n = [x for x, _ in D.TOP1_TEST]; v = [y for _, y in D.TOP1_TEST]
    cols = [P["roche"], P["he"], P["brume"], P["he"], P["he"]]
    br = a.bar(n, v, color=cols, width=0.62, edgecolor=P["roche"], linewidth=0.5)
    _etiq(a, br, "{:.2f}"); a.set_ylim(70, 90); a.set_title("Top-1 int8, 10 espèces (%)\nPC, 1 862 imagettes de test", fontsize=9.5)
    a.tick_params(axis="x", labelsize=7.5); a.grid(axis="x", visible=False)
    n = [x for x, _ in D.TOP1_NUIT]; v = [y for _, y in D.TOP1_NUIT]
    br = b.bar(n, v, color=[P["roche"], P["he"], P["brume"]], width=0.6, edgecolor=P["roche"], linewidth=0.5)
    _etiq(b, br, "{:.2f}"); b.set_ylim(40, 72); b.set_title("Nuit / IR (%)\nPC, 201 imagettes", fontsize=9.5)
    b.tick_params(axis="x", labelsize=7.5); b.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(chemin); plt.close(fig)


def rejet(chemin):
    plt = figures_style.appliquer(); P = figures_style.PALETTE
    fig, ax = plt.subplots(figsize=(6.6, 2.3))
    n = len(D.REJET_VIDES); w = 0.36
    av = [x[1] for x in D.REJET_VIDES]; ap = [x[2] for x in D.REJET_VIDES]
    b1 = ax.bar([i - w / 2 for i in range(n)], av, w, color=P["alerte"], label="sans rejet")
    b2 = ax.bar([i + w / 2 for i in range(n)], ap, w, color=P["he"], label="avec rejet du fond")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{b.get_height():g}", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(range(n)); ax.set_xticklabels([x[0] for x in D.REJET_VIDES], fontsize=8.5)
    ax.set_ylim(0, 66); ax.set_ylabel("images vides signalées"); ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.set_title("Fausses alarmes sur images vides (PC ; majorants, annotation incomplète)", fontsize=9.5)
    fig.tight_layout(); fig.savefig(chemin); plt.close(fig)
