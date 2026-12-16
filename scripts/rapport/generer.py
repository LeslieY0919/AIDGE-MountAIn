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
import donnees  # noqa: E402
import figures_perf  # noqa: E402
import figures_modeles  # noqa: E402
import re  # noqa: E402

ASSEMBLE = RAPPORT / "_assemble.html"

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


def assembler():
    """Copie de rapport.html où les groupes de chiffres (1 840 800) sont insécables."""
    html = (RAPPORT / "rapport.html").read_text(encoding="utf-8")
    html = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", html)
    ASSEMBLE.write_text(html, encoding="utf-8")


def verifier_faits():
    """Chaque nombre des pages rédigées (class="redige") doit figurer dans FAITS.md (ou dans donnees.CALCULES)."""
    norm = lambda t: t.replace("\u00a0", " ").replace("\u202f", " ")
    faits = norm((RAPPORT / "FAITS.md").read_text(encoding="utf-8"))
    html = (RAPPORT / "rapport.html").read_text(encoding="utf-8")
    manquants = []
    for page in re.findall(r'<section class="page redige".*?</section>', html, re.S):
        texte = re.sub(r"<[^>]+>", " ", page)
        texte = re.sub(r"REQ-[\d, à/]+|0x[0-9A-Fa-f]+|\d{4}-\d\d-\d\d|§\s?[\d.]+|Figure \d|\d+ × \d+ px", " ", texte)
        for m in re.finditer(r"(?<![A-Za-z\-\d,.])\d+(?:[ \u00a0]\d{3})*(?:,\d+)?", texte):
            n = norm(m.group())
            if (len(n) < 2 and "," not in n) or n in faits or n in donnees.CALCULES or n in donnees.HORS_FAITS:
                continue
            manquants.append(n)
    if manquants:
        sys.exit("Chiffres absents de FAITS.md : " + ", ".join(sorted(set(manquants))))
    print("contrôle FAITS.md : tous les chiffres des pages rédigées y figurent")


def chrome(args: list[str]):
    r = subprocess.run([navigateur(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--hide-scrollbars", *args], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        sys.exit(f"Échec Chrome ({r.returncode}) : {r.stderr[-400:]}")


def pdf() -> Path:
    SORTIE.mkdir(parents=True, exist_ok=True)
    cible = SORTIE / "rapport.pdf"
    cible.unlink(missing_ok=True)
    chrome([f"--print-to-pdf={cible}", ASSEMBLE.as_uri()])
    if not cible.exists() or cible.stat().st_size < 1000:
        sys.exit("PDF absent ou vide.")
    return cible


def captures(prefixe: Path, pages: list[int]):
    """Une capture PNG par page : on masque les autres pages dans une copie temporaire du HTML."""
    prefixe.parent.mkdir(parents=True, exist_ok=True)
    for n in pages:
        html = ASSEMBLE.read_text(encoding="utf-8")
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
    ap.add_argument("--pages", type=int, nargs="*", default=list(range(1, 17)))
    a = ap.parse_args()
    FIGURES.mkdir(parents=True, exist_ok=True)
    figures_perf.tour(FIGURES / "perf-tour.svg")
    figures_perf.resolutions(FIGURES / "perf-resolutions.svg")
    for f in ("gain_cout", "quantification", "top1", "rejet"):
        getattr(figures_modeles, f)(FIGURES / f"modeles-{f.replace('_', '-')}.svg")
    verifier_faits()
    assembler()
    for p in schemas.ecrire(FIGURES):
        print("schéma", p.relative_to(RACINE))
    print("PDF", pdf().relative_to(RACINE))
    if a.captures:
        captures(Path(a.captures) if Path(a.captures).is_absolute() else RACINE / a.captures, a.pages)


if __name__ == "__main__":
    main()
