"""Pré-traitement d'image, partagé entre toutes les étapes.

Ce module existe parce que le même bloc « resize + normalisation + NCHW »
était recopié à l'identique dans huit scripts, avec le risque qu'une copie
dérive des autres. Le pré-traitement de la calibration PTQ *doit* être
rigoureusement identique à celui de l'entraînement, sinon la quantification
s'étalonne sur une distribution qui n'est pas celle du modèle.

Deux conventions coexistent dans le projet, et c'est volontaire :

- **classifieur** : normalisation ImageNet (``mean``/``std``), tenseur NCHW ;
- **détecteur**   : simple division par 255, entrées dans [0, 1] et NCHW,
  contrainte de la chaîne d'export AIDGE.

Le classifieur MobileNetV2 destiné à la carte suit la convention du détecteur
(``classifier_unit_input``) : le SDK du porteur envoie au modèle des pixels
dans [0, 1], codés sur 7 bits.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from . import config

#: Normalisation ImageNet utilisée par le classifieur (cf. configs/classifier.yaml).
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def to_nchw(arr: np.ndarray) -> np.ndarray:
    """HWC -> NCHW contigu, avec la dimension de batch ajoutée."""
    return np.ascontiguousarray(np.transpose(arr, (2, 0, 1))[None, ...])


def classifier_input(
    img: str | Path | Image.Image,
    size: int | None = None,
) -> np.ndarray:
    """Image -> tenseur ``(1, 3, size, size)`` normalisé ImageNet.

    ``size`` vaut par défaut ``input_size`` de ``configs/classifier.yaml``.
    C'est le pré-traitement de référence : entraînement, calibration PTQ et
    vérification doivent tous passer par ici.
    """
    if size is None:
        size = config.classifier()["input_size"]
    if not isinstance(img, Image.Image):
        img = Image.open(img)
    img = img.convert("RGB").resize((size, size), Image.BILINEAR)
    arr = (np.array(img, dtype=np.float32) / 255.0 - IMAGENET_MEAN) / IMAGENET_STD
    return to_nchw(arr)


def detector_input(
    img: str | Path | Image.Image,
    size: int | None = None,
) -> np.ndarray:
    """Image -> tenseur ``(1, 3, size, size)`` dans [0, 1].

    Pas de normalisation ImageNet ici : la chaîne d'export AIDGE exige un ONNX
    dont les entrées sont dans [0, 1] et en NCHW.
    """
    if size is None:
        size = config.detector()["input_size"]
    if not isinstance(img, Image.Image):
        img = Image.open(img)
    img = img.convert("RGB").resize((size, size), Image.BILINEAR)
    arr = np.array(img, dtype=np.float32) / 255.0
    return to_nchw(arr)


def square_crop_box(
    box: tuple[float, float, float, float],
    width: int,
    height: int,
    margin: float = 0.10,
) -> tuple[float, float, float, float]:
    """Carré de recadrage d'une imagette autour d'une boîte ``(x1, y1, x2, y2)`` (cf. REQ-013).

    Le carré a pour côté le plus grand côté de la boîte, agrandi de ``margin``
    de chaque bord : l'animal n'est pas déformé par le redimensionnement. Il
    est ramené dans l'image s'il en dépasse, et réduit au plus petit côté de
    l'image s'il est trop grand. C'est la seule géométrie de recadrage : le
    jeu de données, l'évaluation et le futur module ``crop`` de la carte
    doivent donner le même carré.
    """
    x1, y1, x2, y2 = box
    side = min(max(x2 - x1, y2 - y1) * (1.0 + 2.0 * margin), width, height)
    left = min(max((x1 + x2) / 2.0 - side / 2.0, 0.0), width - side)
    top = min(max((y1 + y2) / 2.0 - side / 2.0, 0.0), height - side)
    return left, top, left + side, top + side


def unit_7bit(arr: np.ndarray) -> np.ndarray:
    """Valeurs dans [0, 1] arrondies comme sur la carte : ``round(x * 127) / 127``.

    Le runtime du SDK envoie au modèle ``code = round(pixel / 255 * 127)``,
    donc 128 niveaux par canal et non 256.
    """
    return np.round(arr * 127.0) / 127.0


def classifier_unit_input(img: str | Path | Image.Image, size: int) -> np.ndarray:
    """Imagette déjà recadrée -> tenseur ``(1, 3, size, size)`` dans [0, 1], sur 7 bits.

    Pré-traitement du classifieur MobileNetV2 : c'est ce que voit le modèle
    sur la carte, à l'interpolation de la caméra près.
    """
    if not isinstance(img, Image.Image):
        img = Image.open(img)
    img = img.convert("RGB").resize((size, size), Image.BILINEAR)
    return to_nchw(unit_7bit(np.asarray(img, dtype=np.float32) / 255.0).astype(np.float32))


def classifier_crop_input(path: str | Path, box: tuple[float, float, float, float], size: int,
                          margin: float = 0.10) -> np.ndarray:
    """Image et boîte de l'animal -> tenseur ``(1, 3, size, size)`` que le classifieur MobileNetV2 reçoit.

    Enchaîne ``square_crop_box`` et ``classifier_unit_input``. L'évaluation du
    modèle flottant et celle du modèle int8 passent toutes deux par ici : elles
    portent sur exactement les mêmes entrées.
    """
    img = Image.open(path).convert("RGB")
    square = square_crop_box(box, img.width, img.height, margin)
    return classifier_unit_input(img.crop(tuple(round(v) for v in square)), size)
