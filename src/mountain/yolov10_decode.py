"""Décodage de référence des sorties brutes de YOLOv10 (branche one-to-one), en NumPy seul (cf. REQ-008 à REQ-012).

C'est la référence du décodeur à écrire en C++ pour le M55 : le seuillage se fait d'abord sur les logits de
classe ; le DFL et le calcul des boîtes ne portent que sur les ancres retenues ; la branche one-to-one n'a pas
besoin de NMS. Module sans ``torch``, importable dans l'image Aidge.
"""

from __future__ import annotations

import numpy as np

STRIDES = (8, 16, 32)
REG_MAX = 16


def decode(outputs: dict, conf: float = 0.25, max_det: int = 20, cls_floor: float = 0.0) -> np.ndarray:
    """outputs : {"box_p8": [H, W, 64], "cls_p8": [H, W, nc], ...}, en flottant, NHWC, sans dimension de lot.

    ``cls_floor`` : plancher des logits de classe appliqué à l'export (``mountain.yolov10.RawOutputs``) ; les
    sorties de classe valent alors ``max(logit, -cls_floor) + cls_floor``.
    Renvoie ``[x1, y1, x2, y2, score, classe]`` par détection, en pixels de l'entrée, score décroissant.
    """
    logit_thr = np.log(conf / (1 - conf)) + cls_floor  # sigmoid(x) > conf  ⇔  x > logit(conf)
    dets = []
    for s in STRIDES:
        box, cls = outputs[f"box_p{s}"], outputs[f"cls_p{s}"]
        best = cls.max(-1)
        for y, x in zip(*np.nonzero(best > logit_thr)):
            d = box[y, x].reshape(4, REG_MAX)  # ordre des canaux : côté × 16 intervalles
            p = np.exp(d - d.max(-1, keepdims=True))
            ltrb = (p / p.sum(-1, keepdims=True)) @ np.arange(REG_MAX)  # espérance DFL
            cx, cy = x + 0.5, y + 0.5
            k = int(cls[y, x].argmax())
            dets.append([(cx - ltrb[0]) * s, (cy - ltrb[1]) * s, (cx + ltrb[2]) * s, (cy + ltrb[3]) * s,
                         1 / (1 + np.exp(cls_floor - cls[y, x, k])), k])
    dets.sort(key=lambda r: -r[4])
    return np.array(dets[:max_det]).reshape(-1, 6)


def iou(a, b) -> float:
    """Intersection sur union de deux boîtes ``(x1, y1, x2, y2)``."""
    largeur = min(a[2], b[2]) - max(a[0], b[0])
    hauteur = min(a[3], b[3]) - max(a[1], b[1])
    if largeur <= 0 or hauteur <= 0:
        return 0.0
    inter = largeur * hauteur
    return float(inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter))
