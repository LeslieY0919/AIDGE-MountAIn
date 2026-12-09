#!/usr/bin/env python3
# Mesure le détecteur sur des images de pièges photographiques annotées à la main, dont une part sans animal
# (cf. REQ-010, REQ-017, REQ-018, REQ-033) : rappel par boîte et par taille d'animal, et fausses alarmes sur les
# images vides — le cas le plus fréquent sur le terrain, absent des jeux tirés d'iNaturalist.
#
# Les images viennent de scripts/detector/fetch_camera_traps.py (frames.jsonl). Chacune est vue comme sur la
# carte : carré central réduit à l'entrée du détecteur. Une boîte annotée est « retrouvée » si une détection de
# classe animal la recouvre avec un IoU >= 0,5 ; une détection « animal » qui ne recouvre aucune boîte est une
# fausse alarme. Les images dont un animal sort du carré central sont écartées.
#
# Deux modèles, un par lancement, décodés par la même référence (mountain.yolov10_decode) :
#   --detector DOSSIER   l'export int8 du SDK, exécuté par le modèle de référence TOSA (image docker/aidge/) ;
#                        avec --classifier, chaque animal retrouvé est aussi classé (mountain.chain), et l'espèce
#                        est comparée à celle du jeu quand le classifieur la connaît ;
#   --onnx FICHIER       le même détecteur en flottant, par onnxruntime (environnement d'entraînement).
# La différence entre les deux est ce que coûte la quantification, sur des boîtes tracées à la main.
# --conf accepte plusieurs seuils : chaque image n'est inférée qu'une fois.
#
#   python scripts/detector/eval_camera_traps.py --detector exports/npu/<détecteur> [--classifier exports/npu/<c>] \
#       --dataset data/datasets/camera_traps/missouri --conf 0.25 0.23 --out <fichier.json>
#   python scripts/detector/eval_camera_traps.py --onnx models/detector/<modèle>.onnx --dataset ... --conf 0.25 0.23
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from mountain import chain, config  # noqa: E402
from mountain.preprocess import board_box, board_view  # noqa: E402
from mountain.yolov10_decode import decode  # noqa: E402


class ExportTosa:
    """Un export du SDK exécuté par le modèle de référence TOSA : codes int8 NHWC en entrée et en sortie."""

    def __init__(self, dossier):
        import tosa_reference_model

        self.execute = tosa_reference_model.run
        self.tosa = (Path(dossier) / "model.tosa").read_bytes()
        self.io = json.loads((Path(dossier) / "model_io.json").read_text(encoding="utf-8"))

    def __call__(self, codes):
        sorties, statut = self.execute(self.tosa, [np.ascontiguousarray(codes)], verbosity="LOW")
        if statut.name != "TOSA_VALID":
            raise RuntimeError(f"modèle de référence TOSA : {statut.name}")
        return [np.asarray(s) for s in sorties]


def detecteur_int8(dossier):
    """(fonction vue -> sorties déquantifiées nommées, réglages du décodeur, taille d'entrée, export)."""
    export = ExportTosa(dossier)
    taille = export.io["input"]["shape_nchw"][2]
    p = export.io["params"]

    def sorties(vue):
        return chain.detector_outputs(export(chain.image_codes(vue, export.io)), export.io, taille)

    return sorties, {"classes": p["classes"], "conf": p["conf_threshold"], "nms_iou": p["nms_iou"],
                     "plancher": p["cls_logit_floor"]}, taille, export


def detecteur_flottant(onnx_path):
    """Le même détecteur en flottant : entrée NCHW dans [0, 1], six sorties nommées box_p8, cls_p8…"""
    import onnx
    import onnxruntime

    modele = onnx.load(str(onnx_path), load_external_data=False)
    plancher = float({p.key: p.value for p in modele.metadata_props}.get("cls_logit_floor", 0.0))
    # Sur une machine partagée : OMP_NUM_THREADS borne aussi onnxruntime, dont les fils n'attendent pas en boucle
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = int(os.environ.get("OMP_NUM_THREADS", "0"))
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    session = onnxruntime.InferenceSession(str(onnx_path), options, providers=["CPUExecutionProvider"])
    entree = session.get_inputs()[0]
    noms = [s.name for s in session.get_outputs()]
    post = config.detector()["postprocess"]

    def sorties(vue):
        x = (vue.astype(np.float32) / 255.0).transpose(2, 0, 1)[None]
        return {nom: t[0].transpose(1, 2, 0) for nom, t in zip(noms, session.run(None, {entree.name: x}))}

    return sorties, {"classes": list(config.detector()["model"]["classes"]), "conf": float(post["conf_threshold"]),
                     "nms_iou": float(post["iou_threshold"]), "plancher": plancher}, entree.shape[2], None


def main():
    ap = argparse.ArgumentParser(description="Détecteur sur des images de pièges photographiques annotées à la main")
    modele = ap.add_mutually_exclusive_group(required=True)
    modele.add_argument("--detector", type=Path, help="dossier d'export int8 du détecteur (model.tosa, model_io.json)")
    modele.add_argument("--onnx", type=Path, help="le détecteur en flottant (sorties brutes), par onnxruntime")
    ap.add_argument("--classifier", type=Path, help="dossier d'export du classifieur (avec --detector)")
    ap.add_argument("--dataset", type=Path, required=True, help="jeu de fetch_camera_traps.py (frames.jsonl)")
    ap.add_argument("--conf", type=float, nargs="+", help="seuils de confiance (défaut : celui du modèle)")
    ap.add_argument("--camera", action="store_true",
                    help="réduit l'image comme le pilote de caméra du SDK (bilinéaire sans filtre, depuis 720 px, "
                         "RGB565) au lieu de la réduction filtrée de Pillow : mountain.preprocess.camera_resize")
    ap.add_argument("--miroir", action="store_true",
                    help="classe aussi l'imagette retournée gauche-droite (firmware -DPIPELINE_FLIP=ON)")
    ap.add_argument("--max-images", type=int, help="pour un essai : nombre d'images, au plus")
    ap.add_argument("--out", type=Path, help="fichier JSON du résultat")
    args = ap.parse_args()

    sorties, reglages, taille, export = (detecteur_int8(args.detector) if args.detector
                                         else detecteur_flottant(args.onnx))
    seuils = sorted(set(args.conf or [reglages["conf"]]), reverse=True)
    classifieur = ExportTosa(args.classifier) if args.classifier and export else None
    # Les espèces sont données à un seul seuil (le classifieur coûte cher) : celui du modèle, celui du firmware,
    # s'il fait partie des seuils essayés ; sinon le plus haut
    seuil_especes = reglages["conf"] if reglages["conf"] in seuils else seuils[0]
    images = [json.loads(l) for l in (args.dataset / "frames.jsonl").read_text(encoding="utf-8").splitlines()]
    if args.max_images:
        images = images[::max(1, len(images) // args.max_images)][:args.max_images]
    print(f"{len(images)} images, entrée {taille} px, seuils {seuils}", flush=True)

    lignes, ecartees, debut = {seuil: [] for seuil in seuils}, 0, time.time()
    for i, e in enumerate(images):
        references = [board_box(b, e["largeur"], e["hauteur"], taille) for b in e["boites"]]
        if any(r is None for r in references):
            ecartees += 1   # un animal sort du carré central
            continue
        vue, _ = board_view(args.dataset / e["image_entiere"], taille, camera=args.camera)
        nommees, empreinte = sorties(vue), chain.empreinte_vue(vue)
        for seuil in seuils:
            detections = decode(nommees, conf=seuil, max_det=chain.MAX_DETECTIONS, cls_floor=reglages["plancher"],
                                nms_iou=reglages["nms_iou"], max_candidates=chain.MAX_CANDIDATES)
            if classifieur and seuil == seuil_especes:
                resultats = chain.classify_detections(vue, detections, lambda c: classifieur(c)[0], export.io,
                                                      classifieur.io, miroir=args.miroir)
            else:
                resultats = [{"boite": d[:4].tolist(), "score": float(d[4]), "classe": reglages["classes"][int(d[5])],
                              "espece": None} for d in detections]
            lignes[seuil].append({"image": e["image_entiere"], "categorie": e["categorie"], "espece": e["espece"],
                                  "empreinte_vue": empreinte, **chain.noter_boites(resultats, references)})
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(images)}, {(time.time() - debut) / (i + 1):.2f} s par image", flush=True)

    resultat = {"modele": str(args.detector or args.onnx), "flottant": export is None, "taille": taille,
                "reduction": "camera" if args.camera else "pillow",
                "jeu": str(args.dataset), "images": len(images) - ecartees, "ecartees_hors_champ": ecartees,
                "par_seuil": {str(seuil): chain.bilan_boites(lignes[seuil]) for seuil in seuils}}
    if classifieur:
        # Espèce donnée aux animaux retrouvés dont le classifieur connaît l'espèce, au seuil seuil_especes
        resultat["classes_du_classifieur"] = list(classifieur.io["params"]["classes"])
        resultat["especes"] = {"classifieur": args.classifier.name, "seuil": seuil_especes, "miroir": args.miroir,
                               **chain.bilan_especes(lignes[seuil_especes], classifieur.io["params"]["classes"])}
    print(json.dumps(resultat, ensure_ascii=False), flush=True)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({**resultat, "lignes": {str(s): l for s, l in lignes.items()}}, indent=1,
                                       ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
