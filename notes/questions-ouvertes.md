# Questions ouvertes

Liste tenue à jour. Répondre directement sous la question en signant, puis déplacer la question dans
« Réponses » une fois tranchée. Une question garde son numéro (Q1, Q2…) quand elle change de section.

## En attente

- **Q2 — Peut-on partager les modèles entraînés** (`detector_v6_trained_640.onnx`, `species_classifier.onnx`),
  par exemple dans une GitHub Release ? Il me les faut pour mesurer `MDV6-yolov10-c` avec Vela (jusqu'ici, les
  mesures portent sur YOLOv10n) et pour tester l'export vers le NPU sur le vrai classifieur.
  — LeslieY0919, 2026-11-17

  Complément : plus besoin des poids pour la mesure. Le MDv6-YOLOv10-c officiel se télécharge (`make
  detector-onnx-npu`, adresse et empreinte dans `configs/detector.yaml`) et passe entièrement sur le NPU en 320 :
  52 ms sur le HP, 0,79 Mio de SRAM, 1,61 Mio de MRAM d'après Vela. La question reste ouverte pour le
  détecteur fine-tuné de l'équipe en 640 et pour `species_classifier.onnx`. Détails dans
  [la note du 2026-12-08](2026-12-08-classifieur-mobilenetv2-npu.md).
  — LeslieY0919, 2026-12-08

- **Q3 — Qui réentraîne le classifieur en MobileNetV2 ?** Le README note déjà l'écart : ResNet-34 en 128×128 au
  lieu de MobileNetV2 en 96×96. Côté NPU, un MobileNetV2-0.35 en 128×128 pèse 0,5 Mio et prend 1,6 ms (Vela) :
  la taille d'entrée peut rester à 128 si la précision en profite. Le SDK attend un ONNX dont l'entrée est dans
  [0, 1] (voir Q6 dans les réponses).
  — LeslieY0919, 2026-11-17

  Réponse : je l'ai fait. Un MobileNetV2-0.5 à 5 espèces (blaireau, chevreuil, écureuil, renard, sanglier) est
  entraîné sur des images d'iNaturalist sous licence libre : 85,6 % de top-1 en int8 en 96 × 96, 86,6 % en
  128 × 128, dans les budgets du HE d'après Vela. Il tourne sur la carte (cœur HP, 24,9 images par seconde, 2 ms
  de NPU). Chaîne : `make dataset-inat`, `make train-classifier-mbv2`, `scripts/npu/sdk_export_classifier.py`.
  Le classifieur ResNet-34 et `configs/classes.json` ne sont pas touchés. Trois points restent à décider
  ensemble :
  - **96 ou 128** (REQ-106) : en int8, 128 rapporte environ 1 point pour 1,6 fois le temps NPU ;
  - **la liste d'espèces** : une variante à 10 espèces de montagne (avec chamois, bouquetin, marmotte, cerf,
    lièvre) atteint 79,7 % en int8 ; faut-il une classe « autre » ?
  - **les données** : ce sont des photos de naturalistes, pas des images de caméras autonomes.

  Détails dans [la note du 2026-12-08](2026-12-08-classifieur-mobilenetv2-npu.md).
  — LeslieY0919, 2026-12-08

  Complément sur « 96 ou 128 » : une fois le classifieur placé derrière le détecteur, sur des images entières
  de test, 96 fait aussi bien que 128 (72,2 % et 70,8 % d'images dont l'espèce est juste, écart non significatif
  sur 288 images). Les imagettes viennent d'une image de 320 px : au-delà de 96, il n'y a guère de détail à
  gagner. Je propose de garder 96, comme REQ-106. Détails dans
  [la note sur la chaîne](2026-12-08-chaine-detecteur-classifieur.md).
  — LeslieY0919, 2026-12-08

  Complément sur la liste d'espèces : je vise maintenant **10 espèces** pour la carte (blaireau, bouquetin, cerf,
  chamois, chevreuil, écureuil, lièvre, marmotte, renard, sanglier). La liste par défaut de
  `configs/classifier_mobilenetv2.yaml` devient `alpes10` ; `equipe5` reste disponible (`--especes equipe5`).
  **`configs/classes.json` et le classifieur ResNet-34 du pipeline hôte ne sont pas touchés** : à décider
  ensemble s'ils suivent. Le firmware garde maintenant 16 codes du classifieur par détection, de quoi loger
  10 espèces.
  — LeslieY0919, 2026-12-09

  Complément du 2026-12-09 (soir) : **la carte tourne avec ces 10 espèces**, MobileNetV2-0.5 en 128 px à 83,8 %
  en int8 sur le test (85,2 % en classant aussi l'imagette en miroir), chaîne complète 79,9 % sur 586 images
  rejouées. Sur les pièges photographiques (infrarouge, nuit), 72 % seulement : y ajouter de telles images à
  l'entraînement est le prochain levier, si l'on trouve un jeu sous licence libre.
  [Note du jour](2026-12-09-resolution-dix-especes-miroir-vote.md).

- **Q4 — Première démonstration : tout sur le HP, ou HP + HE dès le début ?** CLAUDE.md place le classifieur sur
  le HE. D'après Vela, il y prendrait 4,8 ms au lieu de 1,6 ms : négligeable. Mais il faut deux binaires, un
  découpage de la mémoire et une synchronisation. Je propose de faire tourner d'abord les deux modèles l'un après
  l'autre sur le HP, pour avoir une démonstration, puis de déplacer le classifieur sur le HE.
  — LeslieY0919, 2026-11-17

  Complément : le SDK du porteur flashe **une seule image à la fois**. HP et HE sont écrits à la même adresse
  MRAM, et la seconde image remplace la première (`tools/flash_mram.sh`). HP + HE demande donc un travail que le
  SDK ne fait pas encore : répartir MRAM et SRAM, écrire deux entrées dans la TOC, synchroniser les cœurs.
  Détails dans [la note sur la carte](2026-11-17-contraintes-carte-et-kit.md#mémoire).
  — LeslieY0919, 2026-11-17

  Complément : la première étape est faite. Les deux modèles tournent l'un après l'autre sur le HP
  (`cpp/pipeline_runner/`) : 12,5 images par seconde, et 78 ms de calcul avec quatre animaux à classer. Le
  classifieur n'y prend que 2,9 ms par imagette : le déplacer sur le HE ferait gagner au plus ces millisecondes. La
  question devient : le fait-on quand même, pour suivre REQ-024 à REQ-026, ou demande-t-on au porteur si un seul
  cœur lui convient ? Détails dans [la note sur la chaîne](2026-12-08-chaine-detecteur-classifieur.md).
  — LeslieY0919, 2026-12-08

- **Q5 — Jusqu'où peut-on modifier le détecteur ?** Le porteur demande de ne pas réentraîner MegaDetector. Or,
  sur l'Ethos-U55, SiLU prend environ la moitié du temps NPU (mesures sur YOLOv10n). Remplacer SiLU par ReLU
  demande un fine-tuning. Est-ce acceptable pour le porteur, ou faut-il chercher du côté du tiling et de la
  taille d'entrée uniquement ? À poser à Olivier.
  — LeslieY0919, 2026-11-17

  Correction : j'avançais aussi que le modèle d'origine demandait 5,3 Mio de SRAM en 320, pour une arène de
  2,5 Mo. Ce chiffre vient de la conversion TFLite. Par Aidge et le fork, le pic est de 0,79 Mio pour 54 ms
  ([note sur l'export](2026-11-17-aidge-vers-npu.md)). Il ne reste donc que l'argument du temps.
  — LeslieY0919, 2026-11-17

- **Q7 — Historique git** : les exports générés (1,2 Go de fichiers) restent dans l'historique, le `.git` pèse
  environ 300 Mo. Les retire-t-on en réécrivant l'historique (push forcé, chacun reclone) ?
  — LeslieY0919, 2026-11-17

- **Q8 — Questions pour le porteur**, relevées en lisant ses dépôts. Je propose de les envoyer ensemble, avec Q5.
  - **HP + HE.** Le SDK flashe une image à la fois. A-t-il un exemple, ou un plan, pour faire tourner un modèle
    sur chaque cœur ? Un commentaire du code caméra cite un `alif_mdv6_runner` : est-il disponible ?
  - **`aidge_export_ethos`.** Le README du SDK installe le dépôt officiel. Or `ethos_be`, sans lequel Vela
    refuse un modèle avec Softmax ou Sigmoid, n'existe que sur la branche `feat/ethos-be-lowering` de son fork.
    Faut-il installer cette branche ?
  - **Slice dans le fork.** Un Slice sur l'axe des canaux est mal converti lors du passage en NHWC : il découpe
    la hauteur. Le Split équivalent, lui, passe. On contourne le problème avec
    `scripts/npu/onnx_slices_to_split.py`. Est-ce connu ?
  - **Mesures sur carte.** Le README de l'exemple MobileNetV2 renvoie à un `NOTES.md` du SDK, absent du dépôt
    public. Peut-on l'avoir ?
  - **Plage int8 des sorties de classe du détecteur** (ajout du 2026-12-08). Sur le MDv6-YOLOv10-c officiel en
    320, la quantification d'Aidge fait perdre 10,5 points de rappel. Les logits de classe des ancres de
    fond descendent à −312 et étirent la plage : le pas atteint 1,5 à 2,6 logits. Un plancher à −8 (biais + ReLU,
    sans réentraînement) ramène la perte à 6,8 points. Y a-t-il un moyen prévu de borner cette plage
    ou de quantifier ces sorties autrement ? Par ailleurs, l'export ajuste l'échelle de chaque sortie sur une
    seule image, ce qui donne 0 quand la sortie y est vide.

    Complément du 2026-12-09 : contourné de notre côté. Aidge règle l'échelle sur la plage de la convolution,
    avant le ReLU du plancher ; `--cls-range 16` multiplie après coup le facteur du `Quantizer` de ces sorties
    (`aidge_quantization.multiply_scaling_factor`). La perte tombe à 1,6 point. Reste à savoir si le porteur a
    une voie plus propre.
  - **NPU contre modèle de référence TOSA** (ajout du 2026-12-08). Sur une image, les sorties de boîtes du
    détecteur relues sur la carte s'écartent de celles du modèle de référence TOSA de 2 à 2,5 codes en moyenne
    (65 à 76 % des codes diffèrent, 1 % de plus de 16 codes) ; les sorties de classes et celles du classifieur
    coïncident. L'export ne compare qu'Aidge à TOSA. Cet écart est-il connu, et d'où vient-il ?

    Complément du 2026-12-09 : l'écart est chiffré et localisé. Il coûte 3 à 4 points de rappel sur la carte
    (82,6 % contre 86,8 % sur 288 images d'iNaturalist ; 72,4 % contre 75,6 % sur 685 animaux de pièges
    photographiques). Il vient surtout des SiLU : en les remplaçant par des ReLU, l'écart moyen passe de 2 à 4
    codes à 0,3 à 0,5 ; retirer le bloc d'attention ne change rien. Questions précises pour le porteur : comment
    Vela compile-t-il le `MUL` int8 × int8 vers int32 suivi d'un `RESCALE` ? Un SiLU abaissé en une seule
    `TABLE` de 256 entrées, comme la sigmoïde, est-il envisageable dans `aidge-tosa-fork` ?
    [Note du 2026-12-08](2026-12-08-detecteur-int8-sur-le-npu.md), §3.

    Correction du 2026-12-09 : **l'écart ne venait pas des SiLU, et il est supprimé.** Des sondes posées dans le
    modèle montrent que tout est exact jusqu'au SPPF, où Vela 5.1.0 n'exécute pas sur le NPU le `RESCALE`
    int8 → int8 placé derrière le dernier max-pool (celui dont le max-pool n'a pas d'autre consommateur). En
    déplaçant ce changement d'échelle avant les max-pools (`sdk_eval_detector.py --rescale-maxpool`, aucun code
    TOSA ne change), les sorties de la carte sont identiques à celles du modèle de référence, et le rappel sur
    la carte passe de 82,6 % à 86,8 %. Le SiLU en une seule `TABLE` est fait de notre côté (`--silu-table`) :
    il ne change pas les codes mais fait passer le détecteur de 43 à 31 ms. Deux choses à remonter au porteur :
    le défaut de Vela (cas minimal dans `scripts/npu/check_reecritures_tosa.py`) et le SiLU en une table, qui
    aurait sa place dans `aidge-tosa-fork`. [Note du 2026-12-09](2026-12-09-ecart-npu-tosa-sppf.md).

  — LeslieY0919, 2026-11-17

- **Q9 — Baisse-t-on le seuil de confiance du détecteur de 0,25 à 0,23 ?** (REQ-010) Au pas de 32, les scores
  int8 ne prennent que quelques valeurs : 0,233 puis 0,746. Tout animal dont le score flottant est entre 0,09 et
  0,49 reçoit 0,233 et tombe juste sous le seuil. Sur 288 images entières de test, passer à 0,23 fait monter le
  rappel de 82,3 à 89,6 % (de 72 à 84 % pour les animaux de plus de 192 px) et la chaîne complète de 72,2 à
  78,5 %, pour 12 % de détections en plus. Ce qui manque pour décider : le taux de fausses alarmes sur des images
  **sans** animal, que notre jeu de test ne contient pas. L'autre voie est de mieux quantifier cette sortie (Q8).
  Détails dans [la note sur la chaîne](2026-12-08-chaine-detecteur-classifieur.md).
  — LeslieY0919, 2026-12-08

  Complément du 2026-12-09 : la question ne se pose plus dans ces termes. Avec `--cls-range 16`, les scores int8
  varient par pas d'environ 0,02 autour du seuil, et le rappel à 0,25 atteint 86,8 % sur les mêmes images
  (modèle de référence TOSA). Les images sans animal existent maintenant (329, pièges photographiques) : passer
  de 0,25 à 0,23 y fait monter la part d'images signalées de 19,1 à 21,0 % (TOSA). Je propose de garder 0,25 et
  de clore la question, sauf avis contraire.
  [Note du 2026-12-08](2026-12-08-detecteur-int8-sur-le-npu.md).

  Complément du 2026-12-09 (soir) : avec le détecteur en 416 px, la question se repose dans l'autre sens. À 0,25,
  il retrouve 79,6 % des animaux des pièges photographiques mais signale 23,7 % des images vides ; à 0,30, 78,5 %
  et 19,8 %, soit autant de fausses alarmes qu'en 320 px à 0,25 pour 2,9 points d'animaux en plus. Je garde 0,25
  (REQ-010) ; monter à 0,30 se discute selon ce que coûte une fausse alarme sur le terrain. Courbe complète dans
  la [note du jour](2026-12-09-resolution-dix-especes-miroir-vote.md), §1.
  — LeslieY0919, 2026-12-09

## Réponses

- **Q1 — Le SDK du porteur fournit-il caméra, LCD, export et flash ?** Oui :
  - l'export Aidge (`alif-aidge-export` : PTQ int8, fork `aidge_tosa`, Vela, contrôle par le modèle de référence
    TOSA) ;
  - la génération des sources du modèle (`alif-aidge-gen-model`) ;
  - un runtime C++ : caméra, LCD, TFLM + Ethos-U, compteurs du NPU ;
  - la compilation (`alif_add_runner`) et le flash (`tools/flash_mram.sh`).

  Son export est vérifié sur MobileNetV2 et sur YOLOv10n ; son firmware n'a pas encore été compilé ni flashé.
  Je bascule donc sur le SDK, que CLAUDE.md §3 désigne déjà, plutôt que de continuer sur le kit d'Alif. Détails dans
  [la note sur l'export](2026-11-17-aidge-vers-npu.md) et dans
  [la note sur la carte](2026-11-17-contraintes-carte-et-kit.md). — LeslieY0919, 2026-11-17

  Complément : le 2026-11-18, l'exemple MobileNetV2 du SDK a été compilé et flashé, et l'image de la caméra
  s'affiche. Marche à suivre : [docs/GUIDE_CARTE.md](../docs/GUIDE_CARTE.md). — LeslieY0919, 2026-11-19

- **Q6 — Quelle convention d'entrée pour les modèles ?** Celle du SDK :
  - l'ONNX prend une image dans [0, 1], en NCHW ;
  - la carte lui envoie `code = round(pixel / 255 × 127)`, avec un zéro à 0, en NHWC.

  Un classifieur entraîné avec la normalisation ImageNet n'a pas à être réentraîné : on replie la normalisation
  dans la première convolution avant l'export, comme `examples/mobilenetv2/model/prepare_onnx.py` du SDK.
  `scripts/npu/export_classifier.py` suit une autre convention (`pixel − 128`, celle du kit d'Alif) : ne pas
  l'utiliser pour le SDK. — LeslieY0919, 2026-11-17

- **Quelle version d'Aidge ?** `>=0.10.1,<0.11`, épinglée dans `pyproject.toml` (commit `6be6ceb`). L'image
  `docker/aidge/` est en 0.10.1. — 2026-11-17

- **A-t-on reçu des outils des organisateurs ?** Oui : le SDK `alif_aidge_sdk`, l'exemple `alif_yolo_fastest`
  et le fork `aidge-tosa-fork`, listés dans CLAUDE.md §3. — 2026-11-17

- **Quelle licence pour le code ?** AGPL v3 (REQ-030), à cause du modèle YOLOv10 d'Ultralytics. Le rapport et la
  vidéo du challenge sont, eux, publiés sous CC BY 4.0 d'après le règlement. — 2026-11-17
