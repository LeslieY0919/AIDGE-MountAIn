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
# Décomposition mesurée du tour, scène vide, configuration v2 (HP a03cf446, 40 lectures J-Link de g_stats) :
# artifacts/mesures/20261217-001158-bi-coeur.json ; AGENTS « Décomposition du tour 512 ». Pas encore dans FAITS.md.
TOUR_V2 = dict(capture_ms=(49, "MESURÉ", "20261217-001158-bi-coeur.json"), prepro_ms=(9, "MESURÉ", "idem"),
               detecteur_ms=(104, "MESURÉ", "idem"), affichage_ms=(17, "MESURÉ", "idem"),
               reste_ms=(4, "MESURÉ", "idem"), tour_ms=(183.05, "MESURÉ", "idem"))
HE_CINQ_MS = (88.05, "MESURÉ", "FAITS §2.4 ; TAB §bicoeur-512-fond12")
E2E = dict(moy_ms=(320, "MESURÉ", "FAITS §1.1 REQ-003"), max_ms=(331, "MESURÉ", "FAITS §1.1 REQ-003"))

# Valeurs calculées à partir de FAITS.md (formule), seules autorisées hors FAITS dans les pages rédigées.
CALCULES = {
    "69,7": "182,7 − 104 − 9 (reste du tour en scène vide)",
    "78,7": "215,6 − 104 − 9 − 23,9 (reste du tour avec 5 animaux)",
    "2 866 944": "2 028 880 + 838 064 (MRAM HP + HE, images v2)",
}

# Valeurs fournies par l'orchestrateur (cycle 63) et lues dans AGENTS.md « Bi-cœur », pas encore dans FAITS.md.
# À reprendre dans FAITS.md par l'agent 06 ; le contrôle lexical les accepte en attendant.
HORS_FAITS = {
    "49": "capture caméra, ms, scène vide, v2 (artifacts/mesures/20261217-001158-bi-coeur.json ; AGENTS)",
    "17": "affichage, ms, scène vide, v2 (idem)",
    "183,05": "tour de boucle, ms, scène vide, v2 (idem)",
    "264 592": "arène du classifieur HE fond12 occupée, MESURÉ cycle 62 (AGENTS « Arène du classifieur HE »)",
    "524 288": "arène réservée ACTIVATION_BUF_SZ 0x80000 (AGENTS)",
    "258,0": "estimation de Vela de l'arène HE, Kio (AGENTS)",
    "2 028 880": "image HP v2, MESURÉ cycle 61 (AGENTS « Correctif du magic périmé »)",
    "838 064": "image HE v2, MESURÉ cycle 61 (AGENTS)",
    "03": "préfixe du hachage a03cf446… de l'image HP v2",
}


def v(t):
    return t[0]


def reste(cle):
    t = TOUR[cle]
    return round(v(t["tour_ms"]) - v(t["prepro_ms"]) - v(t["detecteur_ms"]) - v(t["recadrage_ms"]), 1)


# --- Pages détecteur et classifieur (cycle 63) : toutes les valeurs viennent de FAITS.md ---
# Coût / gain de la résolution 512 contre 416 : FAITS §2.1 et §3.1 (piste 4).
GAIN_512 = dict(cadence_416=(8.8, "MESURÉ", "FAITS §2.1 ; §3.1 piste 4"), cadence_512=(5.4, "MESURÉ", "FAITS §2.1"),
                rappel_416=(50.5, "PC", "FAITS §3.1 piste 4 (sous-jeu 150, 97 boîtes)"),
                rappel_512=(62.9, "PC", "FAITS §3.1 piste 4 (sous-jeu 150, 97 boîtes)"))
# Rappel du détecteur officiel en 320, 296 images : FAITS §4 (lignes --cls-range) et §1.1 REQ-018. PC.
RAPPEL_QUANT = [("int8 brut", 82.8), ("+ plancher 8\n(--cls-floor)", 86.5),
                ("+ --cls-range 16", 91.6), ("flottant", 93.2)]
# Top-1 int8, 10 espèces, 1 862 imagettes de test : FAITS §2.2. PC. Nuit / IR : 201 images, FAITS §2.2.
TOP1_TEST = [("g0\nrégénéré", 81.53), ("terrain03", 84.59), ("terrain05\n(abandonné)", 83.57),
             ("fond11", 84.59), ("fond12", 83.73)]
TOP1_NUIT = [("g0", 54.23), ("terrain03", 64.18), ("terrain05", 63.18)]
# Rejet du fond, nombre de vides signalées avant / après : FAITS §3.1 (piste 30). PC.
REJET_VIDES = [("fond11 · Missouri", 56, 11), ("fond12 · Missouri", 52, 17), ("fond12 · WSU", 29, 6)]
