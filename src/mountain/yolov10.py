"""YOLOv10 réduit à ses sorties brutes, pour l'Ethos-U55 (cf. REQ-008, REQ-020, REQ-024).

Le graphe exporté s'arrête avant le décodage : TopK, DFL et sigmoïde ne passent pas sur le NPU, et le firmware du
SDK n'a que l'opérateur Ethos-U. Le seuillage, le DFL et le calcul des boîtes se font donc sur le M55, pour les
seules ancres au-dessus du seuil (référence Python : ``tools/u55/yolov10_decode.py``).

Ce module importe ``torch`` et ``ultralytics`` : il ne sert que sur la machine qui exporte l'ONNX.
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

import torch
import torch.nn as nn

from . import config, paths

STRIDES = (8, 16, 32)
#: Noms des six sorties, dans l'ordre de l'export : boîtes puis classes, de l'échelle la plus fine à la plus grossière.
NOMS_SORTIES = [f"{genre}_p{stride}" for stride in STRIDES for genre in ("box", "cls")]


class RawOutputs(nn.Module):
    """Retire TopK et le décodage DFL : ne sort que les distributions de boîtes et les logits de classes bruts de la
    branche one-to-one pour chaque échelle (6 tenseurs). Chaque sortie a sa propre quantification int8."""

    def __init__(self, det):
        super().__init__()
        self.layers, self.save, self.head = det.model, det.save, det.model[-1]

    def forward(self, x):
        y = []
        for m in self.layers[:-1]:
            if m.f != -1:
                x = y[m.f] if isinstance(m.f, int) else [x if j == -1 else y[j] for j in m.f]
            x = m(x)
            y.append(x if m.i in self.save else None)
        outs = []
        for i, j in enumerate(self.head.f):
            outs += [self.head.one2one_cv2[i](y[j]), self.head.one2one_cv3[i](y[j])]
        return tuple(outs)


def poids_officiels() -> Path:
    """Poids officiels du détecteur dans ``models/detector/`` : téléchargés une fois, contrôlés à chaque appel.

    L'adresse et l'empreinte SHA-256 sont dans ``configs/detector.yaml``. Le modèle n'est jamais réentraîné.
    """
    modele = config.detector()["model"]
    chemin = paths.DETECTOR_PT
    if not chemin.exists():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        print(f"téléchargement : {modele['weights_url']}", flush=True)
        requete = urllib.request.Request(modele["weights_url"], headers={"User-Agent": "mountain-detector/0.1"})
        with urllib.request.urlopen(requete, timeout=120) as reponse:
            chemin.write_bytes(reponse.read())
    empreinte = hashlib.sha256(chemin.read_bytes()).hexdigest()
    if empreinte != modele["weights_sha256"]:
        raise SystemExit(f"{chemin} : empreinte {empreinte}, {modele['weights_sha256']} attendue")
    return chemin


def charger_fusionne(poids: Path) -> nn.Module:
    """Modèle de détection d'Ultralytics, convolutions et normalisations fusionnées, branche one-to-one gardée."""
    from ultralytics import YOLO

    det = YOLO(str(poids)).model.float().eval()
    # Indiquer end2end avant la fusion, sinon fuse() supprime la branche one-to-one (sans NMS)
    det.model[-1].end2end = True
    return det.fuse(verbose=False)


def export_onnx(model: nn.Module, size: int, path: Path) -> None:
    """ONNX à entrée ``images`` (NCHW dans [0, 1]) et aux six sorties de ``NOMS_SORTIES``."""
    import onnx
    import onnxslim

    with torch.no_grad():
        torch.onnx.export(model, torch.zeros(1, 3, size, size), str(path), opset_version=17,
                          input_names=["images"], output_names=NOMS_SORTIES, dynamo=False)
    onnx.save(onnxslim.slim(onnx.load(str(path))), str(path))
