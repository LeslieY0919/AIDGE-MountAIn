# Estimation de la consommation (REQ-034, moyenne ≤ 150 mW [POSÉ])

Date : 2026-12-20. Agent 06 (veille). **Estimation sur documents, rien n'a été mesuré** : la décision humaine du
2026-12-16 est de ne pas mesurer faute d'instrument (méthode prête dans
[2026-12-16-mesure-energie.md](2026-12-16-mesure-energie.md)). Étiquettes : [SOURCÉ] = lu dans le document cité ;
[CALCUL] = dérivé d'un chiffre sourcé ; [POSÉ] = hypothèse, à ne pas lire comme un fait. Temps de la chaîne :
[MESURÉ] (référence v6.4 de la consigne ; AGENTS.md).

## 1. Ce que les sources publient (et ce qui manque)

| Grandeur | Valeur | Source | Réserve |
|---|---|---|---|
| Courant STOP, LPRTC + LPTIMER + LPCMP + BOR + 4 Ko SRAM utilitaire + broches de réveil | 1,7 µA | [page Alif E7](https://alifsemi.com/ensemble-e7-series/) [SOURCÉ] | conditions de tension non données sur la page |
| Idem, brochure | < 1,0 µA, à 3,3 V sur la broche | [Alif MKTG001](https://alifsemi.com/download/MKTG001) (via moteur de recherche, document non relu en entier) | appareil non précisé |
| Rétention TCM 256 Ko / 512 Ko | 2,25 / 4,5 µA | page Alif E7 [SOURCÉ] | – |
| Cortex-M55 actif, dynamique | « jusqu'à 27 µA/MHz » (M55-HE) ; 18 µA/MHz en exécution depuis SRAM | page Alif E7 ; brochure MKTG001 [SOURCÉ] | cœur, tension et fréquence non précisés ; E3 : 29 µA/MHz pour le HE ([ADTS0007](https://alifsemi.com/download/ADTS0007), autre puce) |
| Énergie nette par inférence sur E7 (idle soustrait) | MobileNetV2 0,112 µWh en 8 ms ; FD-MobileNet 0,139 µWh en 10,68 ms ; MiniResNet 0,058 µWh en 5,08 ms ; TinyYolo 1,399 µWh en 83,6 ms | [Fanariotis et al., arXiv 2509.17533](https://arxiv.org/abs/2509.17533), tableau I [SOURCÉ] | cœur (HP/HE) et fréquence non relevés dans le texte lu ; carte de développement, multimètre synchronisé par GPIO |
| Rapport d'énergie NPU/CPU seul | 76× | page Alif E7 (donnée Arm) [SOURCÉ] | relatif, aucune valeur absolue |

**Dérivé du tableau I** [CALCUL] : puissance nette moyenne pendant l'inférence NPU = énergie / durée : TinyYolo
1,399 µWh = 5,04 mJ / 83,6 ms ≈ **60 mW** ; MobileNetV2 ≈ 50 mW ; FD-MobileNet ≈ 47 mW ; MiniResNet ≈ 41 mW.
Soit **40 à 60 mW au-dessus du repos** quand le NPU travaille. Notre détecteur (105 ms de NPU, comparable à TinyYolo
pour l'occupation) se placerait vers le haut de la fourchette.

**Introuvable** (marqué [POSÉ] ci-dessous) : fiche technique complète de l'E7 (puissance par domaine HP/HE, par
Ethos-U55, par banc SRAM), consommation de la MT9M114, du LCD et de leur rétro-éclairage, résultat MLPerf Tiny en
mW pour l'E7 (la recherche n'en a pas trouvé). Le guide AUGD0020 n'est pas dans le dépôt.

## 2. Hypothèses

- Courant × tension : µA/MHz × MHz × 3,3 V si la valeur est « à la broche » [POSÉ] ; donne un ordre de grandeur du
  cœur seul : HP 400 MHz × 18 à 29 µA/MHz = 7,2 à 11,6 mA ≈ **24 à 38 mW** ; HE 160 MHz ≈ 2,9 à 4,6 mA ≈ **9,5 à
  15 mW**, CPU seul, sans NPU ni mémoires [CALCUL, tension POSÉE].
- Socle « puce allumée au repos » (domaines, SRAM, MRAM, DC-DC PWM, rien coupé par le profil du SDK, cf. note du
  2026-12-16) : 20 à 40 mW [POSÉ].
- HP en marche : socle + 40 à 60 mW (NPU, tableau I) ≈ **60 à 100 mW** [POSÉ + CALCUL] ; HE en attente sur scène vide : 5 à 15 mW [POSÉ].
- Caméra MT9M114 en flux : 50 à 150 mW [POSÉ, aucune source trouvée] ; en veille matérielle : 1 à 10 mW [POSÉ].
- Écran LCD et rétro-éclairage : hors périmètre (démonstration seulement) ; il dépasserait seul le budget [POSÉ].
- Régulateurs et J-Link de la carte : hors périmètre ; REQ-034 vise le système MountainEdge, pas l'AppKit.
- Réveil : STOP ≈ 5,6 µW à 3,3 V (1,7 µA) + rétention TCM ≈ 15 µW [CALCUL] ; négligeable.

## 3. Estimation

Temps [MESURÉ] : tour 109,65 ms, NPU HP 105 ms (96 % du tour), HE ≈ 83 ms pour 5 imagettes, inactif sur scène vide ;
HE prêt en 7 + 4 ms (`he_boot_ms`) ; caméra < 3 s (REQ-036, exigence et non mesure).

| Cas | Calcul | Puce seule | Système (puce + caméra) |
|---|---|---|---|
| **(a) continu, 9 img/s, scène vide** | HP 60–100 + HE 5–15 | **65 à 115 mW** | **115 à 265 mW** (centre ≈ 190) |
| (a') continu, animaux présents en permanence | + HE actif 83/110 ms ≈ +10 à +20 mW | 75 à 135 mW | 125 à 285 mW |
| **(b1) 1 img/s, veille entre images**, caméra allumée 0,3 s par image | puce : 0,11 s × (65–115 mW) + veille ≈ 7 à 13 mW ; caméra : 0,3 s × 50–150 mW + veille 1–10 mW ≈ 16 à 55 mW | 7 à 13 mW | **≈ 25 à 70 mW** (centre ≈ 45) |
| **(b2) réveil PIR**, 20 événements/h, 5 s d'activité chacun (3 s de démarrage caméra + chaîne), puce 30–115 mW + caméra 50–150 mW | 20 × 5 s × 80–265 mW / 3600 s ≈ 2 à 7 mW, + veille < 0,1 mW | ≈ 1 à 4 mW | **≈ 2 à 8 mW** |

Le HE reste à froid (7 + 4 ms de démarrage, négligeable) : le surcoût d'un réveil vient de la caméra (3 s), pas du HE.
Pour (b2) l'énergie est proportionnelle au nombre d'événements : 100 événements/h donneraient ≈ 10 à 40 mW.

## 4. Verdict

- **REQ-034 n'est pas tenable en continu à 9 img/s au niveau système** (115 à 265 mW, caméra comprise) ; pour la
  puce seule (65 à 115 mW) elle est plausible mais non démontrée, et avec l'écran elle ne l'est pas.
- **Elle est tenable en mode piège photographique** : (b1) ≈ 25 à 70 mW et (b2) ≈ 2 à 8 mW, soit une marge d'un
  facteur 2 à 20, **à condition** de couper les cœurs entre images (WFI/STOP, pas de boucle active), l'écran, SRAM6–9 et
  le sous-système de débogage, ce que le firmware actuel ne fait pas (note du 2026-12-16, leviers 1, 2, 4, 6, 7).
- Le firmware d'aujourd'hui n'a pas de veille : il mesurerait le cas (a), pas le (b). Le cas (b) demande d'abord du
  code, hors périmètre de cette note.
- Sensibilité : tout repose sur trois chiffres [POSÉ] (socle de la puce, caméra, tension de référence des µA/MHz).
  La caméra domine (b1) et (b2) ; l'incertitude globale est d'un facteur ≈ 2 en plus ou en moins.

## 5. Ce qu'une mesure réelle confirmerait

Voir [2026-12-16-mesure-energie.md](2026-12-16-mesure-energie.md) (instrument USB en série sur J1, J2 débranché,
fenêtre ≥ 60 s). Priorités : (1) scène vide en continu, périmètre carte entière (valide le socle et le cas a) ;
(2) caméra seule en flux et en veille (la plus grosse inconnue) ; (3) firmware d'essai à veille entre images pour
(b1) ; (4) un réveil complet pour la durée et l'énergie du démarrage caméra (b2). Chaque résultat s'enregistre par
`scripts/bench/mesures.py ajouter` (étiquette MESURÉ).
