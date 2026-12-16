"""Schémas d'architecture en SVG vectoriel, d'après AGENTS.md (section « Bi-cœur »)."""
from __future__ import annotations
from pathlib import Path
from figures_style import PALETTE as P, POLICE

F = f"font-family=\"{POLICE}, DejaVu Sans, Arial, sans-serif\""


def _svg(w, h, corps):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {F}>'
            f'<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{P["nuit"]}"/></marker></defs>{corps}</svg>')


def _t(x, y, s, taille=13, couleur=None, poids="normal", ancre="middle"):
    return (f'<text x="{x}" y="{y}" font-size="{taille}" fill="{couleur or P["nuit"]}" '
            f'font-weight="{poids}" text-anchor="{ancre}">{s}</text>')


def _boite(x, y, w, h, couleur, lignes, clair=False):
    fond = couleur if not clair else P["brume"]
    txt = "white" if not clair else P["nuit"]
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fond}" stroke="{couleur}" stroke-width="2"/>'
    n = len(lignes)
    for i, l in enumerate(lignes):
        out += _t(x + w / 2, y + h / 2 + (i - (n - 1) / 2) * 17 + 5, l, 14 if i == 0 else 11.5,
                  txt, "bold" if i == 0 else "normal")
    return out


def _fleche(x1, y1, x2, y2, couleur=None, tiret=False):
    d = ' stroke-dasharray="6 4"' if tiret else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{couleur or P["nuit"]}" stroke-width="2"{d} '
            f'marker-end="url(#f)"/>')


def chaine():
    c = f'<rect width="900" height="330" fill="white"/>'
    c += _t(450, 28, "Chaîne de traitement et répartition HP / HE", 17, poids="bold")
    # bandes de domaine
    c += f'<rect x="20" y="50" width="590" height="190" rx="14" fill="{P["hp"]}" fill-opacity="0.09" stroke="{P["hp"]}" stroke-dasharray="5 4"/>'
    c += _t(36, 72, "HP · Cortex-M55 400 MHz + Ethos-U55-256", 12, P["hp"], "bold", "start")
    c += f'<rect x="630" y="50" width="250" height="190" rx="14" fill="{P["he"]}" fill-opacity="0.09" stroke="{P["he"]}" stroke-dasharray="5 4"/>'
    c += _t(646, 72, "HE · M55 160 MHz + U55-128", 12, P["he"], "bold", "start")
    y, h, w = 90, 80, 104
    etapes = [(34, P["roche"], ["Caméra", "MT9M114"]), (152, P["hp"], ["Redimension.", "image → entrée"]),
              (270, P["hp"], ["Détection", "MDv6-YOLOv10-c"]), (388, P["hp"], ["Recadrage", "imagette / boîte"]),
              (644, P["he"], ["Classification", "MobileNetV2"])]
    for x, col, l in etapes:
        c += _boite(x, y, w, h, col, l)
    for xa, xb in [(138, 152), (256, 270), (374, 388)]:
        c += _fleche(xa, y + h / 2, xb, y + h / 2)
    c += _boite(506, y, 88, h, P["partage"], ["Zone", "partagée", "mailbox"])
    c += _fleche(492, y + h / 2, 506, y + h / 2)
    c += _fleche(594, y + h / 2, 644, y + h / 2, P["partage"])
    # affichage
    c += _boite(150, 265, 150, 48, P["nuit"], ["Affichage LCD", "image annotée + espèce"])
    c += _fleche(322, 170, 262, 265, P["roche"], True)
    c += _fleche(696, 170, 696, 200, P["he"])
    c += _t(696, 218, "espèce → HP", 11, P["he"])
    c += _fleche(644, 215, 300, 289, P["he"], True)
    c += _t(560, 300, "console UART : temps d'inférence", 11, P["roche"])
    c += _t(450, 322, "Configuration par défaut : détecteur 512 × 512 (HP) + classifieur fond12 (HE). Source : FAITS.md §1.1.", 10, P["roche"])
    return _svg(900, 335, c)


def carte_memoire():
    c = '<rect width="900" height="400" fill="white"/>'
    c += _t(450, 28, "Carte mémoire du bi-cœur (adresses vues par le SDK)", 17, poids="bold")
    # MRAM
    c += _t(210, 62, "MRAM", 15, poids="bold")
    c += f'<rect x="60" y="76" width="300" height="270" rx="6" fill="{P["brume"]}" stroke="{P["roche"]}" stroke-width="1.5"/>'
    c += f'<rect x="60" y="90" width="300" height="86" fill="{P["hp"]}"/>'
    c += _t(210, 124, "Image HP — détecteur + code", 14, "white", "bold")
    c += _t(210, 146, "≈ 2,03 Mo (2 028 880 o)", 12, "white")
    c += f'<rect x="60" y="216" width="300" height="70" fill="{P["he"]}"/>'
    c += _t(210, 246, "Image HE — classifieur", 14, "white", "bold")
    c += _t(210, 267, "≈ 0,84 Mo (838 064 o)", 12, "white")
    c += _t(60, 72, "0x80008000", 12, P["hp"], "bold", "start")
    c += _t(60, 207, "0x80300000", 12, P["he"], "bold", "start")
    
    c += _t(210, 320, "MRAM disponible : ≤ 4,5 Mo (REQ-005)", 11, P["roche"])
    # SRAM
    c += _t(690, 62, "SRAM (vue par les deux cœurs)", 15, poids="bold")
    c += f'<rect x="500" y="76" width="380" height="270" rx="6" fill="{P["brume"]}" stroke="{P["roche"]}" stroke-width="1.5"/>'
    c += f'<rect x="500" y="90" width="380" height="64" fill="{P["partage"]}"/>'
    c += _t(690, 118, "Zone partagée HP ↔ HE (SRAM0)", 14, "white", "bold")
    c += _t(690, 138, "492 160 o · section NOLOAD · boîte aux lettres", 11.5, "white")
    c += f'<rect x="500" y="190" width="380" height="64" fill="{P["hp"]}" fill-opacity="0.85"/>'
    c += _t(690, 218, "Arène du détecteur (SRAM1)", 14, "white", "bold")
    c += _t(690, 238, "512 × 512 : 1 840 800 o occupés (MESURÉ)", 11.5, "white")
    c += f'<rect x="500" y="274" width="380" height="58" fill="{P["he"]}" fill-opacity="0.85"/>'
    c += _t(690, 300, "Arène du classifieur (HE)", 14, "white", "bold")
    c += _t(690, 319, "264 592 o occupés sur 524 288 o réservés (MESURÉ)", 11, "white")
    c += _t(690, 176, "SRAM0 : 0x02340000 → 0x023B8280", 12, P["partage"], "bold")
    c += _fleche(360, 262, 500, 122, P["partage"], True)
    c += _fleche(360, 150, 500, 112, P["partage"], True)
    c += _t(450, 385, "Sources : FAITS.md §1.2 et §2.1 ; arène 512 : MESURÉ, scène vide (carte). Arène du HE : MESURÉ, relue par J-Link (AGENTS « Bi-cœur »).", 10, P["roche"])
    return _svg(900, 400, c)


def pipelining():
    c = '<rect width="900" height="340" fill="white"/>'
    c += _t(450, 28, "Pipelining à double tampon : le HE ne bloque plus le HP", 17, poids="bold")
    x0, lw, cw = 130, 150, 150   # début, largeur capture/détection
    lignes = [("Capteur", 70, P["roche"]), ("HP", 130, P["hp"]), ("Tampon A/B", 190, P["partage"]), ("HE", 250, P["he"])]
    for nom, y, col in lignes:
        c += _t(20, y + 24, nom, 14, col, "bold", "start")
        c += f'<line x1="{x0}" y1="{y + 36}" x2="880" y2="{y + 36}" stroke="{P["brume"]}" stroke-width="2"/>'
    for i in range(3):
        x = x0 + i * 250
        c += _boite(x, 70, 100, 34, P["roche"], [f"capture {i+1}"], False)
        c += _boite(x + 20, 130, 200, 34, P["hp"], [f"détection + recadrage {i+1}"], False)
        if i < 2:
            c += _boite(x + 230, 190, 150, 34, P["partage"], [f"tampon {'AB'[i % 2]} · boîtes {i+1}"], False)
            c += _boite(x + 250, 250, 180, 34, P["he"], [f"classification {i+1}"], False)
            c += _fleche(x + 200, 164, x + 270, 190, P["partage"])
            c += _fleche(x + 305, 224, x + 340, 250, P["he"])
    c += _t(450, 318, "Le HP enchaîne l'image N+1 pendant que le HE classe l'image N ; l'espèce s'affiche une image plus tard (affichage N-1).", 11, P["roche"])
    return _svg(900, 330, c)


def ecrire(dossier: Path):
    dossier.mkdir(parents=True, exist_ok=True)
    out = []
    for nom, f in (("schema-chaine", chaine), ("schema-carte-memoire", carte_memoire), ("schema-pipelining", pipelining)):
        p = dossier / f"{nom}.svg"
        p.write_text(f(), encoding="utf-8")
        out.append(p)
    return out
