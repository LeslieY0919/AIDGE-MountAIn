"""Valeurs des figures, reprises de docs/rapport/FAITS.md (seule source de chiffres du rapport).

Chaque entrée : (valeur, étiquette, source). Les sources abrégées sont celles de FAITS.md :
TAB = artifacts/mesures/TABLEAU.md, AGENTS = AGENTS.md. Un chiffre qui n'est pas ici ni dans FAITS.md
n'a rien à faire dans le rapport (voir verifier_faits dans generer.py).
"""
from __future__ import annotations

# Détecteur par résolution d'entrée (FAITS §2.1), temps sur la carte et arène occupée, MESURÉ.
RESOLUTIONS = {
    320: dict(ms=(31.2, "MESURÉ", "FAITS §2.1 ; AGENTS"), arene_o=(722_592, "MESURÉ", "FAITS §2.1 ; AGENTS")),
    384: dict(ms=(47.9, "MESURÉ", "FAITS §2.1"), arene_o=(1_037_984, "MESURÉ", "FAITS §2.1")),
    416: dict(ms=(59.0, "MESURÉ", "FAITS §2.1 ; AGENTS"), arene_o=(1_217_184, "MESURÉ", "FAITS §2.1 ; AGENTS")),
    512: dict(ms=(104.0, "MESURÉ", "FAITS §1.1 REQ-024 ; §2.1"), arene_o=(1_840_800, "MESURÉ", "FAITS §2.1")),
}

# Tour de boucle HP, configuration par défaut (512 + fond12), FAITS §2.4 et §1.2.
TOUR = {
    "vide": dict(tour_ms=(182.7, "MESURÉ", "FAITS §2.4, TAB §bicoeur-512-fond12"),
                 prepro_ms=(9.0, "MESURÉ", "FAITS §1.2 REQ-007"),
                 detecteur_ms=(104.0, "MESURÉ", "FAITS §1.1 REQ-024"),
                 recadrage_ms=(0.0, "–", "aucun animal : pas de recadrage")),
    "cinq": dict(tour_ms=(215.6, "MESURÉ", "FAITS §2.4"),
                 prepro_ms=(9.0, "MESURÉ", "FAITS §1.2 REQ-007"),
                 detecteur_ms=(104.0, "MESURÉ", "FAITS §1.1 REQ-024"),
                 recadrage_ms=(23.9, "MESURÉ", "FAITS §1.2 REQ-013")),
}
HE_CINQ_MS = (88.05, "MESURÉ", "FAITS §2.4 ; TAB §bicoeur-512-fond12")
E2E = dict(moy_ms=(320, "MESURÉ", "FAITS §1.1 REQ-003"), max_ms=(331, "MESURÉ", "FAITS §1.1 REQ-003"))

# Valeurs calculées à partir de FAITS.md (formule), seules autorisées hors FAITS dans les pages rédigées.
CALCULES = {
    "69,7": "182,7 − 104 − 9 (reste du tour en scène vide)",
    "78,7": "215,6 − 104 − 9 − 23,9 (reste du tour avec 5 animaux)",
    "2 866 576": "2 028 800 + 837 776 (MRAM HP + HE ; FAITS §1.2 REQ-005)",
}


def v(t):
    return t[0]


def reste(cle):
    t = TOUR[cle]
    return round(v(t["tour_ms"]) - v(t["prepro_ms"]) - v(t["detecteur_ms"]) - v(t["recadrage_ms"]), 1)
