"""Tests unitaires des références Python de la chaîne de la carte (cf. REQ-008 à REQ-015).

Sans modèle ni artefact : ``pytest tests/test_reference_carte.py``, ou ``python tests/test_reference_carte.py``.
Le décodeur C++ du M55 et le module ``crop`` sont comparés à ces références par ``check_yolov10_decode_cpp.py``
et ``check_crop_cpp.py``.
"""

import numpy as np

from mountain import chain
from mountain.crop import crop, resize_bilinear, square_rect
from mountain.preprocess import board_box, square_crop_box, unit_7bit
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


def test_carre_de_la_carte():
    """Le carré de la carte est celui de square_crop_box, arrondi au pixel ; une boîte vide est refusée."""
    boite = (100.3, 80.9, 140.2, 100.4)
    attendu = tuple(round(v) for v in square_crop_box(tuple(float(np.float32(v)) for v in boite), 320, 320,
                                                      float(np.float32(0.10))))
    assert square_rect(boite, 320, 320, 0.10) == attendu
    assert square_rect((-30.0, 10.0, 20.0, 60.0), 320, 320, 0.10)[0] == 0     # ramené dans l'image
    assert square_rect((50.0, 50.0, 50.0, 50.0), 320, 320, 0.10) is None      # vide
    assert square_rect((60.0, 60.0, 50.0, 50.0), 320, 320, 0.10) is None      # à l'envers
    assert square_rect((float("nan"), 0.0, 10.0, 10.0), 320, 320, 0.10) is None


def test_reechantillonnage_bilineaire():
    rng = np.random.default_rng(0)
    image = rng.integers(0, 256, size=(64, 48, 3), dtype=np.uint8)
    # À la même taille, l'imagette est le carré tel quel
    np.testing.assert_array_equal(resize_bilinear(image, (8, 16, 40, 48), 32), image[16:48, 8:40])
    # Réduction de moitié : chaque pixel est la moyenne de quatre, arrondie au plus proche
    blocs = image[0:32, 0:32].astype(np.int64).reshape(16, 2, 16, 2, 3).sum(axis=(1, 3))
    np.testing.assert_array_equal(resize_bilinear(image, (0, 0, 32, 32), 16), (blocs + 2) // 4)
    # Agrandissement : une image unie le reste, et les valeurs ne sortent pas de celles de la source
    unie = np.full((10, 10, 3), 137, dtype=np.uint8)
    assert (resize_bilinear(unie, (2, 2, 7, 8), 96) == 137).all()
    grande = resize_bilinear(image, (4, 4, 14, 14), 96)
    assert grande.min() >= image[4:14, 4:14].min() and grande.max() <= image[4:14, 4:14].max()
    # Coins : centres de pixels alignés, le pixel du bord est répété
    np.testing.assert_array_equal(grande[0, 0], image[4, 4])
    np.testing.assert_array_equal(grande[-1, -1], image[13, 13])


def _exports_factices(echelle=0.25):
    """model_io.json d'un détecteur et d'un classifieur, réduits à ce que lit mountain.chain."""
    sorties = [{"shape_nchw": [1, canaux, TAILLE // s, TAILLE // s], "dequantize_scale": echelle, "zero_point": 0}
               for s in STRIDES for canaux in (4 * REG_MAX, 3)]
    entree = {"pixel_to_code_scale": 127 / 255, "zero_point": 0}
    det_io = {"input": {**entree, "shape_nchw": [1, 3, TAILLE, TAILLE]}, "outputs": sorties,
              "params": {"classes": ["animal", "person", "vehicle"], "strides": list(STRIDES), "dfl_bins": REG_MAX,
                         "conf_threshold": 0.25, "nms_iou": 0.45, "cls_logit_floor": 0.0}}
    cls_io = {"input": {**entree, "shape_nchw": [1, 3, 96, 96]}, "outputs": [{"dequantize_scale": 0.05, "zero_point": 0}],
              "params": {"classes": ["blaireau", "renard", "sanglier"], "crop_margin": 0.10}}
    return det_io, cls_io


def test_chaine_detecteur_puis_classifieur():
    """Un animal et une personne : seul l'animal passe au classifieur, avec l'imagette de mountain.crop."""
    det_io, cls_io = _exports_factices()
    sorties = _sorties_vides()
    _poser(sorties, 16, x=5, y=7, ltrb=(2, 1, 3, 4), classe=0, logit=3.0)     # animal
    _poser(sorties, 8, x=30, y=10, ltrb=(1, 1, 1, 1), classe=1, logit=1.0)    # personne
    # Sorties int8 du détecteur dans l'ordre de model_io.json : par pas, boîtes puis classes
    codes = [np.clip(np.round(sorties[f"{genre}_p{s}"] / 0.25), -128, 127).astype(np.int8)[None]
             for s in STRIDES for genre in ("box", "cls")]
    image = np.random.default_rng(1).integers(0, 256, size=(TAILLE, TAILLE, 3), dtype=np.uint8)
    imagettes = []

    def classifieur(entree):
        imagettes.append(entree)
        return np.array([-20, 35, 10], dtype=np.int8)

    resultats, brutes = chain.run(image, lambda entree: codes, classifieur, det_io, cls_io, empreintes=True)
    assert len(brutes) == 6 and [r["classe"] for r in resultats] == ["animal", "person"]
    animal, personne = resultats
    np.testing.assert_allclose(animal["boite"], [(5.5 - 2) * 16, (7.5 - 1) * 16, (5.5 + 3) * 16, (7.5 + 4) * 16], atol=1e-3)
    assert animal["espece"] == "renard" and animal["logits"] == [-20, 35, 10]
    np.testing.assert_allclose(animal["score_espece"], 1 / (1 + np.exp(-55 * 0.05) + np.exp(-25 * 0.05)), rtol=1e-5)
    assert personne["espece"] is None and len(imagettes) == 1
    # L'imagette reçue par le classifieur est celle de mountain.crop, en codes sur 7 bits
    imagette, carre = crop(image, animal["boite"], 96, 0.10)
    assert animal["carre"] == list(carre) and animal["empreinte"] == chain.fnv1a(imagette.tobytes())
    np.testing.assert_array_equal(imagettes[0][0], np.round(imagette / 255.0 * 127.0).astype(np.int8))


def test_chaine_sans_detection():
    """Image vide, le cas le plus fréquent sur le terrain : le classifieur n'est pas appelé."""
    det_io, cls_io = _exports_factices()
    codes = [np.clip(np.round(t / 0.25), -128, 127).astype(np.int8)[None]
             for s in STRIDES for t in (_sorties_vides()[f"box_p{s}"], _sorties_vides()[f"cls_p{s}"])]

    def classifieur(entree):
        raise AssertionError("classifieur appelé sans détection")

    resultats, _ = chain.run(np.zeros((TAILLE, TAILLE, 3), dtype=np.uint8), lambda entree: codes, classifieur, det_io, cls_io)
    assert resultats == []


def test_note_et_bilan_de_la_chaine():
    """Un animal est retrouvé si une détection « animal » recouvre la référence (IoU >= 0,5) ; son espèce ne
    compte que dans ce cas. Les détections d'une autre classe ne comptent pas."""
    reference = [100.0, 100.0, 200.0, 200.0]
    dessus = {"boite": [102.0, 98.0, 201.0, 203.0], "score": 0.8, "classe": "animal", "espece": "renard"}
    a_cote = {"boite": [150.0, 150.0, 260.0, 260.0], "score": 0.9, "classe": "animal", "espece": "blaireau"}
    personne = {"boite": [100.0, 100.0, 200.0, 200.0], "score": 0.9, "classe": "person", "espece": None}
    trouve = chain.noter([a_cote, dessus, personne], reference)
    assert (trouve["detections"], trouve["animaux"], trouve["chaine"]) == (3, 2, "renard") and trouve["iou"] > 0.9
    manque = chain.noter([a_cote, personne], reference)
    assert manque["chaine"] is None and 0 < manque["iou"] < 0.5
    assert chain.noter([], reference) == {"detections": 0, "animaux": 0, "iou": 0.0, "chaine": None, "resultats": []}

    lignes = [{"espece": "renard", "cote_px": 100.0, **trouve}, {"espece": "blaireau", "cote_px": 250.0, **manque},
              {"espece": "blaireau", "cote_px": 40.0, **trouve}]
    bilans = chain.bilans(lignes, ["blaireau", "renard"])
    toutes = bilans["bilan"]["toutes"]
    assert toutes["images"] == 3 and abs(toutes["animal_retrouve"] - 2 / 3) < 1e-3
    assert toutes["espece_juste_si_retrouve"] == 0.5 and abs(toutes["chaine_complete"] - 1 / 3) < 1e-3
    assert bilans["bilan"]["cote >= 192 px"] == {"images": 1, "animal_retrouve": 0.0, "espece_juste_si_retrouve": None,
                                                 "chaine_complete": 0.0}
    assert bilans["par_espece"]["renard"]["chaine_complete"] == 1.0
    assert "classifieur_vue" not in toutes   # mesure absente des lignes relues sur la carte


def test_boites_annotees_et_images_vides():
    """Images de pièges photographiques : rappel par boîte tracée à la main, et fausses alarmes — toute détection
    « animal » sur une image sans animal, ou qui ne recouvre aucune boîte."""
    renard = {"boite": [100.0, 100.0, 160.0, 140.0], "score": 0.8, "classe": "animal", "espece": "renard"}
    ailleurs = {"boite": [10.0, 10.0, 40.0, 40.0], "score": 0.4, "classe": "animal", "espece": None}
    personne = {"boite": [200.0, 200.0, 300.0, 300.0], "score": 0.9, "classe": "person", "espece": None}
    deux = chain.noter_boites([renard, ailleurs, personne], [[101.0, 99.0, 161.0, 141.0], [250.0, 20.0, 270.0, 40.0]])
    assert deux["retrouvees"] == ["renard", None] and deux["en_trop"] == 1 and deux["cotes_px"] == [42.0, 20.0]
    assert (deux["detections"], deux["animaux"]) == (3, 2)
    non_classe = chain.noter_boites([ailleurs], [[12.0, 11.0, 41.0, 39.0]])
    assert non_classe["retrouvees"] == [""] and non_classe["en_trop"] == 0
    vide_calme = chain.noter_boites([personne], [])
    vide_alarme = chain.noter_boites([ailleurs], [])
    assert vide_calme["en_trop"] == 0 and vide_alarme["en_trop"] == 1 and vide_alarme["retrouvees"] == []
    assert vide_alarme["resultats"] == [{"boite": [10.0, 10.0, 40.0, 40.0], "score": 0.4, "classe": "animal",
                                         "espece": None}]

    bilan = chain.bilan_boites([deux, non_classe, vide_calme, vide_alarme])
    assert bilan["rappel"]["toutes"] == {"boites": 3, "retrouvees": 2, "rappel": 0.6667}
    assert bilan["rappel"]["cote < 24 px"] == {"boites": 1, "retrouvees": 0, "rappel": 0.0}
    assert bilan["rappel"]["24 <= cote < 48 px"]["rappel"] == 1.0
    assert bilan["images_avec_animal"] == 2 and bilan["animaux_en_trop_par_image_avec_animal"] == 0.5
    assert bilan["images_sans_animal"] == {"images": 2, "avec_une_detection": 2, "avec_un_animal_detecte": 1,
                                           "part_avec_un_animal_detecte": 0.5}


def test_boite_dans_la_vue_de_la_carte():
    """La boîte suit le carré central : décalée du bord rogné, réduite, bornée ; écartée si elle sort de la vue."""
    assert board_box((500, 100, 700, 300), 1600, 1200, 300) == [75.0, 25.0, 125.0, 75.0]
    assert board_box((100, 0, 400, 300), 1600, 1200, 300) == [0.0, 0.0, 50.0, 75.0]   # deux tiers visibles
    assert board_box((0, 0, 400, 300), 1600, 1200, 300) == [0.0, 0.0, 50.0, 75.0]     # la moitié : gardée
    assert board_box((0, 0, 350, 300), 1600, 1200, 300) is None                        # moins de la moitié


def test_empreinte_de_vue():
    """L'empreinte ne dépend que des octets de l'image."""
    image = np.arange(TAILLE * TAILLE * 3, dtype=np.uint32).astype(np.uint8).reshape(TAILLE, TAILLE, 3)
    assert chain.empreinte_vue(image) == chain.empreinte_vue(image.copy())
    autre = image.copy()
    autre[0, 0, 0] ^= 1
    assert chain.empreinte_vue(image) != chain.empreinte_vue(autre)


if __name__ == "__main__":
    for nom, fonction in list(globals().items()):
        if nom.startswith("test_"):
            fonction()
            print("ok", nom)
