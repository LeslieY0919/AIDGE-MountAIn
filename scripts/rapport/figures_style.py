"""Thème commun du rapport : palette « montagne », polices, tailles (matplotlib et SVG)."""
from __future__ import annotations

# Palette sobre. HP et HE gardent la même couleur dans tout le document.
PALETTE = {
    "nuit": "#14213d",      # titres, texte fort
    "roche": "#5c6670",     # texte secondaire
    "brume": "#e8edf1",     # fonds de bloc
    "neige": "#f6f8fa",     # fond de page
    "hp": "#2a6f97",        # domaine HP (glacier)
    "he": "#2d6a4f",        # domaine HE (sapin)
    "partage": "#e07a1f",   # zone partagée, accent
    "alerte": "#b23a48",    # limite, non mesuré
}
ETIQUETTES = {"MESURÉ": PALETTE["hp"], "PC": PALETTE["he"], "SIMULÉ": PALETTE["roche"], "POSÉ": PALETTE["alerte"]}
POLICE = "Segoe UI"
POLICES_REPLI = ["Segoe UI", "DejaVu Sans", "Arial", "sans-serif"]
CSS_POLICE = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


def appliquer():
    """Applique le thème à matplotlib (appeler avant de tracer)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": POLICES_REPLI, "font.size": 10,
        "axes.edgecolor": PALETTE["roche"], "axes.labelcolor": PALETTE["nuit"],
        "axes.titlecolor": PALETTE["nuit"], "axes.titleweight": "bold", "axes.titlesize": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": PALETTE["roche"], "ytick.color": PALETTE["roche"],
        "axes.prop_cycle": matplotlib.cycler(color=[PALETTE[k] for k in ("hp", "he", "partage", "roche", "alerte")]),
        "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.grid": True, "grid.color": PALETTE["brume"], "grid.linewidth": 0.8,
        "figure.figsize": (6.4, 3.2), "savefig.dpi": 200, "savefig.bbox": "tight",
    })
    return plt
