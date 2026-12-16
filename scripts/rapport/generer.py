"""Génère figures, schémas et PDF du rapport : `python scripts/rapport/generer.py [--captures PREFIXE]`.

PDF : Google Chrome (ou Edge) en mode headless, rien à installer. Les captures PNG de pages passent par la
même voie (capture d'écran d'une page à la fois), faute de rasteriseur de PDF sur le poste.
"""
from __future__ import annotations
import argparse, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
RAPPORT = RACINE / "docs" / "rapport"
FIGURES = RAPPORT / "figures"
SORTIE = RAPPORT / "sortie"
sys.path.insert(0, str(ICI))
import figures_style  # noqa: E402
import schemas  # noqa: E402

NAVIGATEURS = [
    os.environ.get("NAVIGATEUR_PDF", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def navigateur() -> str:
    for c in NAVIGATEURS:
        if c and Path(c).exists():
            return c
    for n in ("chrome", "msedge", "google-chrome", "chromium"):
        if shutil.which(n):
            return shutil.which(n)
    sys.exit("Aucun Chrome/Edge trouvé (variable NAVIGATEUR_PDF pour l'indiquer).")


def figure_maquette():
    """Graphique factice (valeurs sans signification) pour juger le thème."""
    plt = figures_style.appliquer()
    P = figures_style.PALETTE
    fig, ax = plt.subplots()
    ax.bar(["A", "B", "C", "D"], [3, 5, 4, 6], color=[P["hp"], P["he"], P["partage"], P["roche"]])
    ax.set_ylabel("valeur factice")
    ax.set_title("MAQUETTE — graphique factice")
    fig.savefig(FIGURES / "maquette-barres.svg")
    plt.close(fig)


def chrome(args: list[str]):
    r = subprocess.run([navigateur(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--hide-scrollbars", *args], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        sys.exit(f"Échec Chrome ({r.returncode}) : {r.stderr[-400:]}")


def pdf() -> Path:
    SORTIE.mkdir(parents=True, exist_ok=True)
    cible = SORTIE / "rapport.pdf"
    cible.unlink(missing_ok=True)
    chrome([f"--print-to-pdf={cible}", (RAPPORT / "rapport.html").as_uri()])
    if not cible.exists() or cible.stat().st_size < 1000:
        sys.exit("PDF absent ou vide.")
    return cible


def captures(prefixe: Path, pages: list[int]):
    """Une capture PNG par page : on masque les autres pages dans une copie temporaire du HTML."""
    prefixe.parent.mkdir(parents=True, exist_ok=True)
    for n in pages:
        html = (RAPPORT / "rapport.html").read_text(encoding="utf-8")
        css = f"<style>.page:not(:nth-of-type({n})){{visibility:hidden;height:0;padding:0;border:0}} .page:not(:nth-of-type({n})) *{{visibility:hidden}}</style></head>"
        tmp = RAPPORT / f"_page{n}.html"
        tmp.write_text(html.replace("</head>", css, 1), encoding="utf-8")
        try:
            chrome([f"--screenshot={prefixe}-{n}.png", "--window-size=794,1123", tmp.as_uri()])
        finally:
            tmp.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--captures", metavar="PREFIXE", help="ex. _captures/rapport-maquette (écrit PREFIXE-N.png)")
    ap.add_argument("--pages", type=int, nargs="*", default=[1, 2, 3])
    a = ap.parse_args()
    FIGURES.mkdir(parents=True, exist_ok=True)
    figure_maquette()
    for p in schemas.ecrire(FIGURES):
        print("schéma", p.relative_to(RACINE))
    print("PDF", pdf().relative_to(RACINE))
    if a.captures:
        captures(Path(a.captures) if Path(a.captures).is_absolute() else RACINE / a.captures, a.pages)


if __name__ == "__main__":
    main()
