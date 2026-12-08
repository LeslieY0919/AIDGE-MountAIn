"""Tests unitaires des références Python de la chaîne de la carte (cf. REQ-008 à REQ-013).

Sans modèle ni artefact : ``pytest tests/test_reference_carte.py``, ou ``python tests/test_reference_carte.py``.
Le décodeur C++ du M55 et le module ``crop`` devront donner les mêmes résultats.
"""

import numpy as np

from mountain.preprocess import square_crop_box, unit_7bit
from mountain.yolov10_decode import REG_MAX, STRIDES, decode, iou

TAILLE = 320


def _sorties_vides(nb_classes=3, fond=-20.0):
    """Sorties brutes sans aucune détection : logits de classe très négatifs, distributions DFL uniformes."""
    sorties = {}
    for s in STRIDES:
        cote = TAILLE // s
        sorties[f"box_p{s}"] = np.zeros((cote, cote, 4 * REG_MAX), dtype=np.float32)
        sorties[f"cls_p{s}"] = np.full((cote, cote, nb_classes), fond, dtype=np.float32)
    return sorties


def _poser(sorties, pas, x, y, ltrb, classe, logit):
    """Place une détection sur l'ancre (x, y) de l'échelle ``pas`` : distances ``ltrb`` en cellules, entières."""
    boite = np.full((4, REG_MAX), -30.0, dtype=np.float32)
    for cote, distance in enumerate(ltrb):
        boite[cote, distance] = 30.0   # distribution concentrée sur un intervalle : l'espérance vaut la distance
    sorties[f"box_p{pas}"][y, x] = boite.ravel()
    sorties[f"cls_p{pas}"][y, x, classe] = logit


def test_aucune_detection():
    assert decode(_sorties_vides()).shape == (0, 6)


def test_boite_score_et_classe():
    sorties = _sorties_vides()
    _poser(sorties, 16, x=5, y=7, ltrb=(2, 1, 3, 4), classe=1, logit=2.0)
    detections = decode(sorties, conf=0.25)
    assert detections.shape == (1, 6)
    x1, y1, x2, y2, score, classe = detections[0]
    # centre de l'ancre : (5,5 ; 7,5) cellules de 16 px
    np.testing.assert_allclose([x1, y1, x2, y2], [(5.5 - 2) * 16, (7.5 - 1) * 16, (5.5 + 3) * 16, (7.5 + 4) * 16],
                               atol=1e-3)
    np.testing.assert_allclose(score, 1 / (1 + np.exp(-2.0)), atol=1e-6)
    assert int(classe) == 1


def test_seuil_tri_et_nombre_maximal():
    sorties = _sorties_vides()
    _poser(sorties, 8, 3, 3, (1, 1, 1, 1), 0, logit=-1.2)    # score 0,23 : sous le seuil de 0,25 (REQ-010)
    _poser(sorties, 8, 9, 9, (1, 1, 1, 1), 0, logit=0.5)
    _poser(sorties, 16, 4, 4, (2, 2, 2, 2), 2, logit=3.0)
    _poser(sorties, 32, 2, 2, (1, 1, 1, 1), 1, logit=1.0)
    detections = decode(sorties, conf=0.25)
    assert len(detections) == 3
    assert list(detections[:, 4]) == sorted(detections[:, 4], reverse=True)
    assert [int(c) for c in detections[:, 5]] == [2, 1, 0]
    assert len(decode(sorties, conf=0.25, max_det=2)) == 2    # REQ-012 : nombre de détections borné


def test_plancher_des_logits_de_classe():
    """Avec un plancher, les sorties valent max(logit, -plancher) + plancher : les détections ne changent pas."""
    sorties = _sorties_vides(fond=-300.0)
    _poser(sorties, 8, 10, 12, (1, 2, 3, 1), 0, logit=-0.9)
    _poser(sorties, 32, 1, 3, (2, 2, 1, 1), 1, logit=2.7)
    plancher = 8.0
    avec = {nom: (np.maximum(t, -plancher) + plancher if nom.startswith("cls") else t) for nom, t in sorties.items()}
    assert min(t.min() for nom, t in avec.items() if nom.startswith("cls")) == 0.0
    np.testing.assert_allclose(decode(avec, cls_floor=plancher), decode(sorties), atol=1e-5)


def test_fusion_des_boites_qui_se_recouvrent():
    """REQ-011 : deux ancres voisines sur le même animal ne donnent qu'une boîte ; une autre classe est gardée."""
    sorties = _sorties_vides()
    _poser(sorties, 16, x=5, y=5, ltrb=(3, 3, 3, 3), classe=0, logit=3.0)
    _poser(sorties, 16, x=6, y=5, ltrb=(4, 3, 2, 3), classe=0, logit=2.0)    # même boîte, vue de l'ancre voisine
    _poser(sorties, 16, x=5, y=6, ltrb=(3, 4, 3, 2), classe=1, logit=1.0)    # même endroit, autre classe
    _poser(sorties, 8, x=30, y=30, ltrb=(2, 2, 2, 2), classe=0, logit=0.5)   # ailleurs
    assert len(decode(sorties)) == 4
    fusionnees = decode(sorties, nms_iou=0.45)
    assert [int(c) for c in fusionnees[:, 5]] == [0, 1, 0]
    np.testing.assert_allclose(fusionnees[0, :4], [40, 40, 136, 136], atol=1e-3)
    # le tampon de candidats du décodeur C++ : seuls les mieux notés sont gardés avant la fusion
    assert len(decode(sorties, nms_iou=0.45, max_candidates=2)) == 1
    assert len(decode(sorties, nms_iou=0.45, max_det=2)) == 2


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (10, 0, 20, 10)) == 0.0
    np.testing.assert_allclose(iou((0, 0, 10, 10), (5, 0, 15, 10)), 50 / 150)


def test_carre_de_recadrage():
    # boîte large : le carré prend le grand côté, agrandi de la marge de chaque bord, centré sur la boîte
    gauche, haut, droite, bas = square_crop_box((100, 200, 300, 260), 1000, 800, margin=0.10)
    np.testing.assert_allclose([droite - gauche, bas - haut], [240, 240])
    np.testing.assert_allclose([(gauche + droite) / 2, (haut + bas) / 2], [200, 230])
    # boîte au bord : le carré est ramené dans l'image sans changer de taille
    gauche, haut, droite, bas = square_crop_box((0, 0, 100, 50), 1000, 800, margin=0.10)
    assert (gauche, haut) == (0.0, 0.0) and droite - gauche == bas - haut == 120.0
    # boîte plus grande que l'image : le carré se réduit au petit côté de l'image
    gauche, haut, droite, bas = square_crop_box((0, 0, 1000, 800), 1000, 800, margin=0.10)
    assert droite - gauche == bas - haut == 800 and haut == 0.0


def test_entree_sur_7_bits():
    """La carte envoie code = round(pixel / 255 × 127) : 128 niveaux dans [0, 1]."""
    pixels = np.arange(256, dtype=np.float32) / 255.0
    codes = unit_7bit(pixels) * 127.0
    np.testing.assert_allclose(codes, np.round(codes), atol=1e-4)
    assert codes.min() == 0.0 and round(float(codes.max())) == 127 and len(np.unique(np.round(codes))) == 128


if __name__ == "__main__":
    for nom, fonction in list(globals().items()):
        if nom.startswith("test_"):
            fonction()
            print("ok", nom)
