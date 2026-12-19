# Prospection du 2026-12-19 : accélérer le détecteur, petits animaux, nuit / IR

Agent 08, cycle 69. Référence : bi-cœur 512 + `fond12`, tour 183 ms (capture 49, prétraitement 9, détecteur 104,
affichage 17 ; MESURÉ, cycle 63), détecteur 512² int8 sur U55-256 ; Missouri 1006 en int8 : 81,3 %, environ 63 % sur
24–48 px (PC). Pistes écartées, non reproposées : tuiles (27), 640² et 640×384 (28), 576², deux passes (29), entrée
16:9 (12), seuil 0,15 + fond (30, adoptée).

**Honnêteté des sources.** La recherche web n'a trouvé **aucune** mesure publiée de YOLO en int16 sur Ethos-U55, aucun
essai de CLAHE/gamma sur des pièges photo IR avec un détecteur d'animaux, aucun chiffre embarqué pour un rognage
guidé en piège photo. Ce qui suit est donc surtout de l'inférence à partir de sources voisines : tout gain est
**[POSÉ]**. La datasheet MT9M114 (PDF compressé) n'a pas pu être lue en texte : les réglages capteur sont à lire
dans la datasheet / le HAL avant tout essai.

## Fait lu dans le code (SDK du porteur), utile à l'axe A

`runtime/board.cpp` : la caméra est en `HAL_CAMERA_MODE_SINGLE_FRAME`, RGB888, et chaque tour fait
`camera_wait()` (qui appelle `hal_camera_stop()`) puis `camera_start()`. La capture est donc redémarrée avant le
prétraitement, mais à froid à chaque image. Les « 49 ms de capture » sont le reste d'attente après recouvrement avec
détecteur + affichage : la période réelle d'une image caméra serait d'environ 180 ms. En 416 la capture mesurait 33 ms
pour un tour de 112 ms : le coût de capture dépend de la taille, ce qui évoque la conversion / mise à l'échelle du HAL
(CPU) plus que le capteur. **Cause non établie** (à mesurer, voir A1).

## Axe A — accélérer le détecteur sur Ethos-U55

| # | Technique | Source | Gain rapporté (conditions) | Applicabilité ici | Coût | Mesure qui décide | Agent |
|---|---|---|---|---|---|---|---|
| A1 | Capture en mode continu ou démarrage anticipé : sortir le redémarrage mono-image (stop/start) et la conversion du chemin critique | SDK `runtime/board.cpp` (lu) ; capture 49 ms mesurée, 33 ms en 416 | aucun chiffre publié ; si la capture tombait à ~10 ms, tour ≈ 140 ms soit 7 img/s contre 5,4 [POSÉ] | **Permet** : ne touche ni modèle ni arène. Bloque si le HAL n'a pas de mode continu pour le MT9M114 ou si le tampon de conversion doit rester stable | Moyen (HAL, DMA) | Découper `camera_wait` en deux horodatages : attente d'image / conversion. Si conversion > 20 ms, cible = la conversion ; sinon cible = le redémarrage | 05 (capteur) puis 02 |
| A2 | Affichage (17 ms) déporté sur le HE ou rendu en demi-résolution / une image sur deux | tour mesuré ; HE inactif entre deux classifications (HE 88 ms sur 5 animaux, libre sinon) | gain borné à 17 ms de 183 (9 %) [POSÉ] | **Permet** : l'affichage n'est pas du NPU. Bloque : le framebuffer doit être visible des deux cœurs, SRAM partagée déjà utilisée (492 160 o) | Moyen | Tour avec `LCD_IMAGE_SCALE` plus petit (option déjà existante, CLAUDE.md §3) : si le tour baisse de 10 ms, le gain est réel | 05 / 02 |
| A3 | Poids du détecteur en SRAM au lieu de MRAM (`Sram_Only` ou copie des poids au démarrage) pour supprimer la lecture MRAM par l'U55 | [OPTIONS.md de Vela](https://review.mlplatform.org/plugins/gitiles/ml/ethos-u/ethos-u-vela/+/HEAD/OPTIONS.md) et [blog Arm sur Vela](https://developer.arm.com/community/arm-community-blogs/b/ai-blog/posts/vela-compiler-deploy-your-nn-model-on-the-arm-ethos-u-micronpu) : le mode mémoire et le fichier `.ini` fixent où vivent poids et arène | aucun chiffre ; Vela estime 101,2 ms pour 104 mesurés : l'estimation actuelle (poids en MRAM) colle déjà à la carte, donc la marge visible est faible [POSÉ] | **Bloque en partie** : poids 1,6 Mio + arène 1,84 Mio > SRAM1 2,5 Mio ; il faudrait les poids en SRAM0 (4 Mio, lié avec l'image caméra 1,76 Mio et la zone partagée), et les poids ne sont pas dans une zone « rapide » pour l'U55 sans toucher au `.ini` | Moyen (lien, `.ini`, mesure) | **Mesure PC d'abord** : Vela sur le même .tflite avec un `.ini` où `const_mem` = SRAM ; si l'estimation gagne < 5 ms, abandon sans toucher à la carte | 03 |
| A4 | `--optimise Performance` + `--arena-cache-size` bien dimensionné | Vela OPTIONS.md (même lien) | l'option ne fixe pas une borne dure (note ExecuTorch) | **Déjà fait** : `tools/u55/u55_profile_common.py` et l'export utilisent `Performance` et 2 097 152. Rien à gagner | – | – | – |
| A5 | Activations int16 ciblées (16x8) | [blog Arm sur l'optimisation Ethos-U](https://developer.arm.com/community/arm-community-blogs/b/ai-blog/posts/optimize-a-ml-model-for-inference-on-ethos-u-micronpu) : « meilleure précision, calcul plus lent, même taille de modèle » ; cité pour super-résolution, audio, parole, **pas** pour la détection | pas un gain de vitesse ; précision seulement | **Non pour la vitesse** (plus lent). Pour la précision : la perte int8 est déjà ramenée sous 5 points (`--cls-range`, plancher de 8) sur les logits de classe. Reste éventuellement les têtes de boîtes ; à ne tenter que si l'audit 09 montre des boîtes dégradées par l'int8 | Élevé (ops mixtes, Aidge/TOSA, risque de repli CPU interdit : 100 % NPU) | Vela sur un export 16x8 d'une seule tête : si un opérateur sort du NPU, abandon immédiat | 09 |
| A6 | Éliminer les MemoryCopy des Concat dans les C2f (≈ 25 % du temps NPU sans SiLU) | AGENTS.md (profil par couche de YOLOv10n) | — | **Bloque** pour le MDv6 officiel : réécrire le graphe sans réentraînement est possible sur le papier (Concat → écriture directe dans le tenseur de sortie), mais Vela décide du placement ; non vérifié [POSÉ] | Élevé | Rapport par couche Vela (`--verbose-performance`) du MDv6 512 : part des Concat. Si < 10 %, abandon | 03 |

Le placement mémoire du détecteur ne semble donc pas être un levier large : l'estimation de Vela est déjà à 3 % de la
mesure. Le temps hors NPU (capture + prétraitement + affichage = 75 ms sur 183) est plus gros que ce que l'on peut
espérer d'un réglage de Vela.

## Axe B — mieux détecter les petits animaux sans réentraîner

| # | Technique | Source | Gain rapporté (conditions) | Applicabilité ici | Coût | Mesure qui décide | Agent |
|---|---|---|---|---|---|---|---|
| B1 | Fenêtrage du capteur (recadrage du MT9M114 sur le centre ou une bande) au lieu de redimensionner tout le champ : un animal de 24 px à 1280 en fait 24 au lieu de 9,6 dans une fenêtre de 512 | [datasheet MT9M114](https://www.onsemi.com/pdf/datasheet/mt9m114-d.pdf) (réseau de 1296×976 ; fenêtrage et mises à l'échelle programmables, détail non lu) | l'effet est géométrique : pas de gain publié ; le prix est un champ de vision réduit [POSÉ] | **Recoupe les pistes 27/29** (tuiles, deux passes) : une fenêtre fixe ne perd pas de temps NPU mais perd du champ. Intéressant seulement si l'animal est attendu dans une zone connue (point d'eau, piste) : cas d'usage terrain, pas concours général | Faible à moyen | Rappel sur Missouri recadré au centre 512 des images natives (PC), à comparer au rappel plein champ | 05 / 03 |
| B2 | Binning 2×2 du capteur (sensibilité, bruit) | [datasheet MT9V034](https://cdn.sparkfun.com/assets/b/0/d/6/7/MT9V034.PDF) : binning 2×2 et 4×4 « pour améliorer la sensibilité en petite résolution » | pour un **autre** capteur ; l'existence sur le MT9M114 n'est pas établie ici | **Incertain** : le MT9M114 propose des modes à échelle programmable, pas forcément du vrai binning. Utile surtout la nuit (axe C), pas pour le rappel de petits objets, car il réduit la résolution | Faible (lecture datasheet) | Lire la datasheet MT9M114 (PDF compressé, non extrait ici) : le mode existe-t-il ? | 05 |
| B3 | Exposition courte + gain contrôlé pour éviter le flou de bougé des petits animaux en mouvement | [datasheet MT9M114](https://www.onsemi.com/pdf/datasheet/mt9m114-d.pdf) (auto-exposition, anti-scintillement) ; MT9M131 : cadence réduite en faible lumière → poses longues | aucun chiffre ; hypothèse : un animal flou de 24 px est moins détectable [POSÉ] | **Permet** : réglage de registres, aucun modèle. Piste 15 (« mode caméra adapté ») ne parle que de taille de sortie, pas d'exposition | Faible | Banc caméra réel (piste 17) : rappel à exposition automatique contre exposition plafonnée, mêmes animaux projetés | 05 |
| B4 | Rognage guidé par l'image précédente (le détecteur 512 est lancé sur une fenêtre autour de la dernière boîte) | [Corsel et al., WACVW 2023](https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Corsel_Exploiting_Temporal_Context_for_Tiny_Object_Detection_WACVW_2023_paper.pdf) (contexte temporel pour objets < 4×4 px, caméra fixe) ; [papier UAV infrarouge](https://arxiv.org/abs/2412.16329v1) : le rognage sur la position précédente « ne convient pas aux cibles minuscules ou à position initiale inconnue » | Corsel : meilleur que l'état de l'art sur cibles minuscules, vidéo statique (chiffre non relu) | **Recoupe** la piste 29 (deux passes, abandonnée) : en piège photo la cadence est ≤ 1 img/s, parfois irrégulière (Context R-CNN), donc « l'image précédente » est vieille. À notre cadence (5 img/s, mesure vidéo), il resterait possible seulement pour un animal déjà détecté, donc **pas pour le rappel initial** qui est le problème | Moyen | Rien à décider tant que la piste 29 reste abandonnée ; à rouvrir seulement si on filme des séquences | 03 |
| B5 | Déclenchement par différence d'images (fond de référence par caméra) pour signaler des zones à faible score | [Context R-CNN (Beery et al.)](https://arxiv.org/abs/1912.03538v3) : mémoire par caméra, **+17,9 % de mAP** sur Snapshot Serengeti avec un mois de contexte (modèle Faster R-CNN entraîné avec ce contexte) | Gain obtenu **en réentraînant** : non transposable tel quel. L'idée utilisable sans réentraîner : une carte de mouvement n'est qu'un a priori de position | **Permet en partie** : différence entre deux images sur le M55 en SRAM0 (1,76 Mio par image RGB565 : deux images = 3,5 Mio sur 4 Mio, **serré**, sauf différence en niveaux de gris à 640×360 ≈ 0,23 Mio). Comme a priori pour baisser le seuil sur les zones qui bougent : variante de la piste 30, qui est déjà adoptée sans mouvement | Moyen | Rejeu de séquences Missouri (images consécutives par caméra) : parmi les animaux de 24–48 px manqués, quelle part est dans une zone en mouvement ? Si < 30 %, abandon | 03 / 05 |
| B6 | Seuil adaptatif selon la taille de la boîte (seuil bas pour boîtes petites, plus haut pour grandes) | pas de source trouvée ; extension naturelle de la piste 30 | [POSÉ] | **Permet** : post-traitement sur le M55, 0,2 ms. Déjà couvert en pratique par le seuil 0,15 + fond12 sur toutes tailles | Faible | Courbe rappel / faux positifs par taille (24–48 px contre > 96 px) sur Missouri, seuils séparés : si les faux positifs se concentrent sur les grandes boîtes, gagner un point en baissant le seuil des seules petites | 03 |
| B7 | Fusion multi-images : voter la **présence** (pas seulement l'espèce) sur N images | [Context R-CNN](https://research.google/blog/leveraging-temporal-context-for-object-detection/) : le gain croît avec l'horizon temporel (de une minute à un mois) | +47,5 % de mAP relatif (Snapshot Serengeti, réentraîné) | **Permet** : suivi par IoU, déjà au catalogue (piste 21, suivi ⚪). Une boîte à 0,10–0,25 vue sur 2 images de suite est promue. Bloque : à 5 img/s la scène bouge peu entre deux images, donc le gain réel dépend du jeu de test vidéo qu'on n'a pas | Moyen | Séquences vidéo (pas des images isolées) : rappel avec / sans promotion | 04 / 03 |

Lecture : les deux leviers sans réentraînement qui paraissent les plus nets sont **B3** (exposition, jamais testé,
peu coûteux) et **B7** (promotion temporelle des boîtes faibles, qui complète la piste 30). B1 et B4 retombent sur
des pistes déjà tranchées.

## Axe C — images sombres ou infrarouges

| # | Technique | Source | Gain rapporté (conditions) | Applicabilité ici | Coût | Mesure qui décide | Agent |
|---|---|---|---|---|---|---|---|
| C1 | CLAHE avant détection (IR) | [Becker et al., CVPRW 2025, supplément](https://openaccess.thecvf.com/content/CVPR2025W/PBVS/supplemental/Becker_Fusion_or_Confusion_CVPRW_2025_supplemental.pdf) : mAP@.5 de 0,691 à 0,753 avec CLAHE sur FLIR (**véhicules**, infrarouge) | +6,2 points sur FLIR, domaine différent [POSÉ pour nous] | **Permet** : prétraitement M55, mais CLAHE par tuiles coûte du temps sur 512² (9 ms de prétraitement actuels) ; le MDv6 a été entraîné sur des IR : le gain peut être nul. L'agent 04 mesure déjà CLAHE sur PC | Moyen (CLAHE en entier sur M55) | Attendre le résultat de l'agent 04 ; décider sur rappel détecteur nuit, pas sur le classifieur seul | 04 |
| C2 | Amélioration d'éclairage sur détecteur (tigres) | [papier ATRW, arXiv 2311.17552 (résultat non relu)](https://arxiv.org/pdf/2311.17552) rapporté par la recherche : +0,7 % de mAP | +0,7 point : faible | **Indique** que l'étirement simple suffit rarement ; ne pas en attendre plus d'un point | – | – | 04 |
| C3 | Séparer images IR (niveaux de gris) et images couleur par un seuil de saturation, et traiter les deux différemment | [SatoyamaCT (arXiv 2609.30278)](https://arxiv.org/pdf/2609.30278) : MegaDetector puis découpe ; imagette classée « IR monochrome » si l'écart de couleur est sous 8/255 | outil de tri, pas un gain | **Permet** : test de saturation de l'imagette (déjà posé par la piste 25 pour séparer jour/nuit). Utile pour choisir un prétraitement différent la nuit | Faible | Part d'images IR sur le terrain réel (piste 17) | 04 / 05 |
| C4 | Traduction image→image jour/nuit (domain gap NIR) | [rapport de cours, Univ. Toronto](https://www.cs.toronto.edu/~lindell/teaching/2529/past_projects/2025/report/hassan-qazi.pdf) : les détecteurs se dégradent la nuit en NIR ; propose une traduction non appariée | rapport étudiant, préliminaire | **Bloque** : un réseau de traduction n'a pas sa place dans 100 % NPU + 2 Mio ; signalé pour mémoire | Très élevé | – | – |
| C5 | Augmentation « piège photo » (gris aléatoire, bruit, flou) du classifieur | [Bag of Tricks, arXiv 2206.12458](https://arxiv.org/pdf/2206.12458) (reconnaissance d'espèces, longue traîne) | non relu | **Déjà fait** : `terrain03` (nuit 64,2 % contre 54,2 %, piste 16) | – | – | – |
| C6 | Exposition / gain du capteur la nuit (poses longues, cadence réduite) plutôt que remonter le niveau en logiciel | [MT9M131 / MT9V034, datasheets onsemi](https://www.mouser.com/datasheet/2/308/MT9M131_D-606285.pdf) : cadence réduite en faible lumière pour poses plus longues | aucun chiffre ; une image mieux exposée à la source évite d'amplifier le bruit ensuite [POSÉ] | **Permet** si le MT9M114 le fait (à lire dans la datasheet) ; **à vérifier** : l'AppKit a-t-il un filtre IR coupant ? Sans éclairage IR, la caméra ne verra pas d'images de piège photo la nuit | Faible | Banc caméra dans le noir avec et sans éclairage IR | 05 |

**Ce que la littérature ne dit pas** (et qu'il manque) : aucune étude trouvée qui compare étirement, gamma, égalisation
et CLAHE sur le **rappel d'un détecteur d'animaux** en IR de piège photo. Ce qui manquerait pour décider : la même
mesure **sur le détecteur**, pas seulement sur le classifieur, avec images nuit annotées (≥ 100, piste 25). C'est ce que
l'agent 04 fait sur PC ; la note n'ajoute rien de mesuré.

## Les 5 techniques de plus forte valeur pour le concours

Classées par valeur attendue × facilité de décision (tous gains [POSÉ]) :

1. **A1 — Capture : séparer attente d'image et conversion, puis mode continu.** Le temps hors NPU fait 75 ms sur
   183 ; la capture en pèse 49. Mesure à une ligne (deux horodatages) avant tout travail. Gain visé : tour de 183 à
   ~140 ms [POSÉ]. Agent 05 puis 02.
2. **B3 / C6 — Exposition et gain du MT9M114 plafonnés ou adaptés** (flou de bougé le jour, bruit la nuit). Jamais
   testé, coût faible, mesurable au banc caméra (piste 17). Agent 05.
3. **B7 — Promotion temporelle des boîtes faibles** (présence confirmée sur 2 images, suivi IoU). Prolonge les pistes
   21 et 30 ; demande des séquences vidéo à mesurer. Agent 03 / 04.
4. **A3 — Estimation Vela avec poids en SRAM** (mesure PC d'une heure, abandon rapide si < 5 ms). Peu probable, vu
   l'écart Vela 101 ms / carte 104 ms, mais le coût de la vérifier est le plus bas de la liste. Agent 03.
5. **A2 — Affichage allégé** (`LCD_IMAGE_SCALE`, ou affichage sur le HE) : jusqu'à 17 ms de 183 ; le HE est libre
   hors classification. Agent 05 / 02.

Rejetés pour ce cycle : A5 (int16 : plus lent, pas pour la vitesse), A6 (graphe C2f : coût élevé), B1 et B4 (retombent
sur les pistes 27 et 29), C4 (traduction d'image : hors NPU).

## Reste à faire côté prospection

- Extraire le texte de la datasheet MT9M114 (outil PDF non disponible dans ce venv) pour répondre à B1, B2, B3, C6 :
  modes de sortie, fenêtrage, binning ou non, limites d'exposition et de gain.
- Lire le HAL caméra d'Alif (`hal_camera_*`, mode continu) pour A1.
- Rechercher les dépôts `github.com/alifsemi` à deux modèles (non fait faute de budget d'appels).
