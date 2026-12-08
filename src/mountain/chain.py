"""Référence Python de la chaîne de la carte : détecteur -> décodage -> recadrage -> classifieur
(cf. REQ-007 à REQ-015).

Suit pas à pas ``cpp/pipeline_runner/main.cpp`` : codes int8 de l'image, sorties du détecteur déquantifiées avec
les échelles de ``model_io.json``, décodage (``mountain.yolov10_decode``), puis, pour chaque détection « animal »,
recadrage (``mountain.crop``) et classification. Les deux modèles sont des fonctions passées par l'appelant, qui
prennent et rendent des codes int8 : le modèle de référence TOSA de l'export, ou les sorties relues sur la carte.
Module en NumPy seul, importable dans l'image Aidge.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

from .crop import crop
from .yolov10_decode import REG_MAX, STRIDES, decode

#: Candidats gardés avant la fusion des boîtes : kMaxCandidates du firmware.
MAX_CANDIDATES = 64
#: Détections retenues par image (REQ-012) : DETECTION_MAX_DET du firmware.
MAX_DETECTIONS = 5
#: Classe du détecteur dont les boîtes passent au classifieur.
ANIMAL = "animal"


def image_codes(image: np.ndarray, io: dict) -> np.ndarray:
    """Image ``[H, W, 3]`` uint8 -> codes int8 ``[1, H, W, 3]`` (NHWC), comme la table ``image::QuantLut`` du SDK."""
    entree = io["input"]
    codes = np.floor(image.astype(np.float32) * np.float32(entree["pixel_to_code_scale"]) + np.float32(0.5))
    return np.clip(codes + int(entree.get("zero_point", 0)), -128, 127).astype(np.int8)[None]


def detector_outputs(codes: list, io: dict, size: int) -> dict:
    """Sorties int8 du détecteur (NHWC, dans l'ordre de ``model_io.json``) -> dictionnaire attendu par ``decode``.

    Déquantification du firmware : ``(code - zéro) × échelle`` en simple précision. Chaque sortie est nommée
    d'après sa forme : 64 canaux pour les boîtes, sinon les classes ; le pas vient de la taille de la grille.
    """
    nommees = {}
    for sortie, tableau in zip(io["outputs"], codes):
        tableau = np.asarray(tableau)
        tableau = tableau.reshape(tableau.shape[-3:])   # sans la dimension de lot
        genre = "box" if tableau.shape[-1] == 4 * REG_MAX else "cls"
        nommees[f"{genre}_p{size // tableau.shape[0]}"] = (
            (tableau.astype(np.float32) - np.float32(sortie.get("zero_point", 0))) * np.float32(sortie["dequantize_scale"]))
    return nommees


def best_species(codes: np.ndarray, scale: float) -> tuple[int, float]:
    """Espèce la plus probable (la première en cas d'égalité) et sa probabilité : softmax des logits."""
    codes = np.asarray(codes).reshape(-1).astype(np.int32)
    meilleure = int(codes.argmax())
    ecarts = (codes - codes[meilleure]).astype(np.float32) * np.float32(scale)
    return meilleure, float(np.float32(1.0) / np.exp(ecarts, dtype=np.float32).sum(dtype=np.float32))


def fnv1a(octets: bytes) -> int:
    """Empreinte FNV-1a sur 32 bits, celle que le firmware calcule sur chaque imagette."""
    empreinte = 2166136261
    for octet in octets:
        empreinte = ((empreinte ^ octet) * 16777619) & 0xFFFFFFFF
    return empreinte


def decode_detections(codes: list, io: dict, size: int, max_det: int = MAX_DETECTIONS) -> np.ndarray:
    """Sorties int8 du détecteur -> détections ``[x1, y1, x2, y2, score, classe]``, réglages lus dans l'export."""
    params = io["params"]
    if tuple(params["strides"]) != STRIDES or params["dfl_bins"] != REG_MAX:
        raise ValueError(f"export décodé avec d'autres pas ou intervalles DFL : {params}")
    return decode(detector_outputs(codes, io, size), conf=params["conf_threshold"], max_det=max_det,
                  cls_floor=params["cls_logit_floor"], nms_iou=params["nms_iou"], max_candidates=MAX_CANDIDATES)


def classify_detections(image: np.ndarray, detections: np.ndarray, classifier: Callable, det_io: dict, cls_io: dict,
                        empreintes: bool = False) -> list[dict]:
    """Recadre et classe chaque détection « animal » ; une entrée par détection, dans l'ordre.

    Clés : ``boite``, ``score``, ``classe`` (nom du détecteur) ; et, pour un animal dont la boîte n'est pas
    vide : ``carre`` (recadrage), ``logits`` (codes int8), ``espece``, ``score_espece`` ; ``empreinte`` de
    l'imagette si ``empreintes``.
    """
    classes, especes = det_io["params"]["classes"], cls_io["params"]["classes"]
    taille = cls_io["input"]["shape_nchw"][2]
    resultats = []
    for x1, y1, x2, y2, score, classe in detections:
        entree = {"boite": [float(x1), float(y1), float(x2), float(y2)], "score": float(score),
                  "classe": classes[int(classe)], "espece": None}
        resultats.append(entree)
        if entree["classe"] != ANIMAL:
            continue
        recadrage = crop(image, (x1, y1, x2, y2), taille, cls_io["params"]["crop_margin"])
        if recadrage is None:
            continue
        imagette, carre = recadrage
        logits = np.asarray(classifier(image_codes(imagette, cls_io))).reshape(-1)
        indice, probabilite = best_species(logits, cls_io["outputs"][0]["dequantize_scale"])
        entree.update(carre=list(carre), logits=[int(c) for c in logits], espece=especes[indice],
                      score_espece=probabilite)
        if empreintes:
            entree["empreinte"] = fnv1a(imagette.tobytes())
    return resultats


def run(image: np.ndarray, detector: Callable, classifier: Callable, det_io: dict, cls_io: dict,
        max_det: int = MAX_DETECTIONS, empreintes: bool = False) -> tuple[list[dict], list]:
    """Toute la chaîne sur une image ``[S, S, 3]`` uint8, à la taille d'entrée du détecteur.

    ``detector(codes int8 [1, S, S, 3])`` rend ses sorties int8 en NHWC, dans l'ordre de ``model_io.json`` ;
    ``classifier(codes int8 [1, P, P, 3])`` rend un code int8 par espèce. Renvoie les détections classées
    (``classify_detections``) et les sorties brutes du détecteur.
    """
    taille = det_io["input"]["shape_nchw"][2]
    if image.shape != (taille, taille, 3):
        raise ValueError(f"image {image.shape}, le détecteur attend {(taille, taille, 3)}")
    brutes = [np.asarray(s) for s in detector(image_codes(image, det_io))]
    detections = decode_detections(brutes, det_io, taille, max_det)
    return classify_detections(image, detections, classifier, det_io, cls_io, empreintes), brutes
