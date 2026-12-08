#!/usr/bin/env python3
# Évalue la chaîne détecteur + classifieur de bout en bout, en int8, sur des images entières de l'ensemble de test
# (cf. REQ-013 à REQ-017), et prépare l'image d'essai du firmware cpp/pipeline_runner/.
#
# Entrées : les deux dossiers d'export (model.tosa, model_io.json) et les images de
# scripts/classifier/fetch_test_frames.py, que le classifieur n'a jamais vues. Les deux modèles int8 sont exécutés
# par le modèle de référence TOSA sur le fichier exporté, celui que Vela compile pour le NPU ; la chaîne est
# mountain.chain, référence du firmware. Chaque image porte la boîte du détecteur flottant à 640 px : un animal
# est « retrouvé » si une détection de classe animal recouvre cette boîte avec un IoU >= 0,5.
#
# Trois mesures du classifieur par image, pour séparer les causes d'erreur :
#   origine    image d'origine, boîte de référence, réduction de Pillow : les conditions de son évaluation seule ;
#   vue        image vue par la carte (carré central réduit à l'entrée du détecteur), boîte de référence,
#              recadrage de la carte (mountain.crop) : ce que coûte la résolution ;
#   chaine     même image, boîte du détecteur int8 : la chaîne complète. Une image compte comme réussie si
#              l'animal est retrouvé et que son espèce est la bonne.
#
# Ce script n'importe pas Aidge : le modèle de référence TOSA se bloque dans un processus qui s'en est servi.
# À lancer dans l'image docker/aidge/ :
#   python scripts/npu/sdk_eval_chain.py --detector exports/npu/<détecteur> --classifier exports/npu/<classifieur> \
#       --dataset data/datasets/inat/faune [--selftest-dir exports/npu/selftest]
import argparse
import json
import time
from pathlib import Path

import numpy as np
import tosa_reference_model

from mountain import chain
from mountain.crop import crop
from mountain.preprocess import board_view, classifier_crop_input
from mountain.yolov10_decode import STRIDES, iou


class ModeleTosa:
    """Un export du SDK exécuté par le modèle de référence TOSA : codes int8 NHWC en entrée et en sortie."""

    def __init__(self, dossier):
        self.dossier = Path(dossier)
        self.tosa = (self.dossier / "model.tosa").read_bytes()
        self.io = json.loads((self.dossier / "model_io.json").read_text(encoding="utf-8"))

    def __call__(self, codes):
        sorties, statut = tosa_reference_model.run(self.tosa, [np.ascontiguousarray(codes)], verbosity="LOW")
        if statut.name != "TOSA_VALID":
            raise RuntimeError(f"modèle de référence TOSA : {statut.name}")
        return [np.asarray(s) for s in sorties]


def ecrire_essai(dossier, entree, vue, brutes, resultats, detecteur, classifieur):
    """Image d'essai du firmware : la vue en RGB888 brut, les sorties int8 du détecteur dans l'ordre du firmware
    (par échelle, boîtes puis classes, NHWC), et le résultat attendu de la chaîne."""
    dossier.mkdir(parents=True, exist_ok=True)
    taille = vue.shape[0]
    (dossier / f"selftest_{taille}.rgb").write_bytes(vue.tobytes())
    par_forme = {s.shape[-3:]: s for s in brutes}
    with open(dossier / "selftest_outputs.bin", "wb") as f:
        for pas in STRIDES:
            cote = taille // pas
            for canaux in (64, len(detecteur.io["params"]["classes"])):
                f.write(np.ascontiguousarray(par_forme[(cote, cote, canaux)], dtype=np.int8).tobytes())
    attendu = {"image": entree["image_entiere"], "espece": entree["espece"], "attribution": entree["attribution"],
               "licence": entree["licence"], "taille": taille, "detecteur": detecteur.dossier.name,
               "classifieur": classifieur.dossier.name, "detections": resultats}
    (dossier / "selftest.json").write_text(json.dumps(attendu, indent=1, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Chaîne détecteur + classifieur en int8, de bout en bout")
    ap.add_argument("--detector", type=Path, required=True, help="dossier d'export du détecteur")
    ap.add_argument("--classifier", type=Path, required=True, help="dossier d'export du classifieur")
    ap.add_argument("--dataset", type=Path, required=True, help="jeu de build_dataset_inat.py, avec frames_test.jsonl")
    ap.add_argument("--max-per-class", type=int, help="images par espèce, au plus (défaut : toutes)")
    ap.add_argument("--conf", type=float, help="seuil de confiance du décodeur (défaut : celui de l'export)")
    ap.add_argument("--out", type=Path, help="défaut : <classifier>/chain.json")
    ap.add_argument("--selftest-dir", type=Path, help="écrit ici l'image d'essai du firmware et son résultat attendu")
    args = ap.parse_args()

    detecteur, classifieur = ModeleTosa(args.detector), ModeleTosa(args.classifier)
    if args.conf is not None:
        detecteur.io["params"]["conf_threshold"] = args.conf
    especes = classifieur.io["params"]["classes"]
    marge = classifieur.io["params"]["crop_margin"]
    taille = detecteur.io["input"]["shape_nchw"][2]
    taille_imagette = classifieur.io["input"]["shape_nchw"][2]
    images = [json.loads(l) for l in (args.dataset / "frames_test.jsonl").read_text(encoding="utf-8").splitlines()]
    images = [e for e in images if e["espece"] in especes]
    if args.max_per_class:
        images = [e for espece in especes for e in [i for i in images if i["espece"] == espece][:args.max_per_class]]
    print(f"{len(images)} images entières de test, détecteur {taille} px, imagette {taille_imagette} px", flush=True)

    def espece_de(codes_imagette):
        return especes[chain.best_species(classifieur(codes_imagette)[0], classifieur.io["outputs"][0]["dequantize_scale"])[0]]

    lignes, essai, debut = [], None, time.time()
    for i, e in enumerate(images):
        chemin = args.dataset / e["image_entiere"]
        vue, reference = board_view(chemin, taille, e["boite_entiere"])
        if reference is None:
            continue   # l'animal sort du carré central
        ligne = {"image": e["image_entiere"], "espece": e["espece"],
                 "cote_px": round(max(reference[2] - reference[0], reference[3] - reference[1]), 1)}
        # origine : les conditions de l'évaluation du classifieur seul
        x = classifier_crop_input(chemin, tuple(e["boite_entiere"]), taille_imagette, marge)
        ligne["origine"] = espece_de(np.round(x * 127.0).astype(np.int8).transpose(0, 2, 3, 1))
        # vue : la boîte de référence dans l'image que voit la carte
        ligne["vue"] = espece_de(chain.image_codes(crop(vue, reference, taille_imagette, marge)[0], classifieur.io))
        # chaine : tout le firmware
        resultats, brutes = chain.run(vue, detecteur, lambda c: classifieur(c)[0], detecteur.io, classifieur.io,
                                      empreintes=args.selftest_dir is not None)
        animaux = [r for r in resultats if r["classe"] == chain.ANIMAL]
        meilleur = max(animaux, key=lambda r: iou(r["boite"], reference), default=None)
        ligne["detections"] = len(resultats)
        ligne["animaux"] = len(animaux)
        ligne["iou"] = round(iou(meilleur["boite"], reference), 3) if meilleur else 0.0
        ligne["chaine"] = meilleur["espece"] if meilleur and ligne["iou"] >= 0.5 else None
        lignes.append(ligne)
        # Image d'essai : celle où le plus d'animaux sont classés, parmi les images réussies ; la première sinon
        note = (ligne["chaine"] == e["espece"], sum(r["espece"] is not None for r in resultats))
        if args.selftest_dir and (essai is None or note > essai[0]):
            essai = (note, e, vue, brutes, resultats)
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{len(images)}, {(time.time() - debut) / (i + 1):.1f} s par image", flush=True)

    def part(condition, sous_ensemble):
        return round(sum(condition(l) for l in sous_ensemble) / len(sous_ensemble), 4) if sous_ensemble else None

    def bilan(sous_ensemble):
        retrouves = [l for l in sous_ensemble if l["iou"] >= 0.5]
        return {"images": len(sous_ensemble),
                "classifieur_origine": part(lambda l: l["origine"] == l["espece"], sous_ensemble),
                "classifieur_vue": part(lambda l: l["vue"] == l["espece"], sous_ensemble),
                "animal_retrouve": part(lambda l: l["iou"] >= 0.5, sous_ensemble),
                "espece_juste_si_retrouve": part(lambda l: l["chaine"] == l["espece"], retrouves),
                "chaine_complete": part(lambda l: l["chaine"] == l["espece"], sous_ensemble)}

    tranches = {"toutes": lignes, "cote < 96 px": [l for l in lignes if l["cote_px"] < 96],
                "96 <= cote < 192 px": [l for l in lignes if 96 <= l["cote_px"] < 192],
                "cote >= 192 px": [l for l in lignes if l["cote_px"] >= 192]}
    resultat = {
        "detecteur": args.detector.name, "classifieur": args.classifier.name, "taille": taille,
        "imagette": taille_imagette, "marge": marge, "conf": detecteur.io["params"]["conf_threshold"],
        "ecartees_hors_champ": len(images) - len(lignes),
        "bilan": {nom: bilan(t) for nom, t in tranches.items()},
        "par_espece": {espece: bilan([l for l in lignes if l["espece"] == espece]) for espece in especes},
        "images_avec_plusieurs_animaux_detectes": sum(l["animaux"] > 1 for l in lignes),
        "animaux_detectes_par_image": round(sum(l["animaux"] for l in lignes) / max(1, len(lignes)), 3),
        "secondes_par_image": round((time.time() - debut) / max(1, len(images)), 2),
        "lignes": lignes,
    }
    sortie = args.out or args.classifier / "chain.json"
    sortie.write_text(json.dumps(resultat, indent=1, ensure_ascii=False), encoding="utf-8")
    if essai:
        ecrire_essai(args.selftest_dir, *essai[1:], detecteur, classifieur)
        print(f"image d'essai : {essai[1]['image_entiere']}, {len(essai[4])} détection(s)", flush=True)
    print(json.dumps({k: v for k, v in resultat.items() if k != "lignes"}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
