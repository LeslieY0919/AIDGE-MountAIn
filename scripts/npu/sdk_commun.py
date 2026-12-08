# Outils communs aux scripts qui exportent nos modèles par le SDK du porteur (sdk_export_classifier.py,
# sdk_eval_detector.py). À importer depuis un script du même dossier, dans l'image docker/aidge/.
import csv
from pathlib import Path

import numpy as np

import aidge_core  # à importer avant aidge_quantization (importé par le SDK)
from alif_aidge_sdk import export as sdk


class GrapheFlottant:
    """Le modèle flottant dans Aidge, chargé une fois pour toutes les images.

    Remplace onnxruntime, absent de l'image : ``installer()`` le branche aussi sur le SDK, qui s'en sert pour
    ajuster les échelles de sortie de model_io.json.
    """

    def __init__(self, onnx_path, dims):
        self.graphe = sdk.load_model(onnx_path, dims)
        self.ordonnanceur = aidge_core.SequentialScheduler(self.graphe)

    def __call__(self, array):
        self.ordonnanceur.forward(data=[sdk.to_tensor(np.asarray(array, dtype=np.float32))])
        return [np.array(noeud.get_operator().get_output(i)) for noeud, i in self.graphe.get_ordered_outputs()]

    def installer(self):
        try:
            import onnxruntime  # noqa: F401
        except ImportError:
            sdk.run_float_onnx = lambda onnx_path, float_input, input_name=None: self(float_input)


def operateurs_tflite(chemin):
    """Opérateurs du modèle compilé par Vela : « ethos-u » pour ce qui tourne sur le NPU, sinon le nom TFLite.

    Le firmware du SDK n'enregistre que l'opérateur Ethos-U : la liste doit valoir ``["ethos-u"]``.
    """
    from ethosu.vela.tflite.BuiltinOperator import BuiltinOperator
    from ethosu.vela.tflite.Model import Model

    noms = {v: k for k, v in vars(BuiltinOperator).items() if isinstance(v, int)}
    modele = Model.GetRootAsModel(Path(chemin).read_bytes(), 0)
    graphe = modele.Subgraphs(0)
    operateurs = []
    for i in range(graphe.OperatorsLength()):
        code = modele.OperatorCodes(graphe.Operators(i).OpcodeIndex())
        operateurs.append(code.CustomCode().decode() if code.CustomCode()
                          else noms.get(max(code.BuiltinCode(), code.DeprecatedBuiltinCode())))
    return operateurs


def resume_vela(out):
    """Estimations de Vela pour un dossier d'export : temps, SRAM, MRAM, et opérateurs du modèle compilé."""
    with open(sorted((Path(out) / "output").glob("*_summary_*.csv"))[0]) as f:
        vela = next(csv.DictReader(f))
    operateurs = operateurs_tflite(Path(out) / "output" / "model_vela.tflite")
    return {"ms": round(float(vela["inference_time"]) * 1e3, 2),
            "sram_kib": round(float(vela["sram_memory_used"]), 1),
            "mram_kib": round(float(vela["off_chip_flash_memory_used"]), 1),
            "operateurs_tflite": operateurs, "tout_sur_npu": operateurs == ["ethos-u"]}
