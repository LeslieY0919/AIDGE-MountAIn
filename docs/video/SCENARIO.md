# Scénario de la vidéo de démonstration (2 min 30 visées)

Livrable du défi, publié sous CC BY 4.0, à rendre avant le **2026-12-31**. Le tournage est fait par l'humain ; ce
document est préparé sur PC, sans toucher la carte (cycle 121). Tout chiffre ci-dessous vient d'`AGENTS.md` (section
bi-cœur, puces v6.3 et Rapide 416) avec son étiquette ; ce qui n'y figure pas est marqué « à vérifier ».

## (a) Message

> Une chaîne complète **MegaDetector (MDv6-YOLOv10-c) → MobileNetV2** tourne sur les **deux cœurs** de l'Alif E7 :
> le détecteur sur le M55-HP + Ethos-U55-256, le classifieur sur le M55-HE + Ethos-U55-128, reliés par une
> zone de mémoire partagée. Image caméra → boîtes → espèce affichée sur l'écran, en direct, sur la carte.

## (b) Découpage en plans

| Plan | Durée | On filme | Voix off (courte) | Firmware |
|---|---|---|---|---|
| 1 | 10 s | La carte AppKit seule, câble PRG USB, caméra et LCD en gros plan | « Voici l'Alif Ensemble E7 : deux cœurs Cortex-M55, deux NPU Ethos-U55, 4,5 Mo de MRAM. » | aucun (éteinte ou v6.3) |
| 2 | 15 s | Schéma de la chaîne (image fixe, hors carte) : caméra → redimensionner → détecter → découper → classifier | « Le défi MountAIn : détecter puis identifier un animal de montagne, avec Eclipse AIDGE. Le détecteur tourne sur le cœur HP, le classifieur sur le cœur HE. » | – |
| 3 | 25 s | Caméra de la carte face à une scène sans animal : l'écran montre l'image et les statistiques, aucune boîte | « Scène vide : le cas le plus fréquent sur le terrain. Un tour complet en 109,65 ms, 9,06 images par seconde. » | **v6.3** (A) |
| 4 | 40 s | Caméra face à des images d'animaux (écran ou tirages) : boîtes, noms d'espèces, scores | « Dès qu'un animal entre dans le champ, le détecteur le localise, le HE classe l'imagette, l'espèce s'affiche au-dessus de la boîte. » (rappeler le décalage d'un tour prévu pour l'espèce, N-1) | **v6.3** (A) |
| 5 | 20 s | Plan large d'un animal imprimé, caméra à 0,5 m, puis passage à la version rapide | « En résolution 416 au lieu de 512, la même chaîne passe à 12,45 images par seconde. » | **Rapide 416** (B) |
| 6 | 15 s | Plusieurs animaux à l'écran (4 à 5), si le selftest est utilisé | « Quatre animaux dans l'image : tous classés, latence de bout en bout 187,7 ms en moyenne. » | **selftest 416** (C) |
| 7 | 15 s | Reset du cœur HE seul (J-Link ou bouton), la chaîne reprend (option, voir §e) | « Si le cœur HE redémarre, la chaîne reprend en moins d'une seconde : 0,43 à 0,64 s mesurés. » | **v6.3** (A) |
| 8 | 10 s | Tableau de chiffres + logos / licences | « 58 détections sur 48 images de test : mêmes boîtes et mêmes espèces que la référence. Code sous AGPL v3, vidéo sous CC BY 4.0. » | – |

Total : 150 s. Les plans 3, 4 et 7 se tournent à la suite sans reflasher (firmware A) ; 5 puis 6 demandent un flash
chacun (≈ 70 s par flash d'après AGENTS.md, à ne pas monter en direct). Ordre de tournage conseillé : A (3, 4, 7),
B (5), C (6), puis montage dans l'ordre du tableau.

## (c) Firmwares, commandes `carte.py flasher` et archives

Toutes les commandes se lancent depuis la racine du dépôt, après `source scripts/board/env.sh`, chemins relatifs.

**A. Référence v6.3 (512, `fond12`)** — dossier `artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/`
(HP `0183bb0d0516b562…` 2 030 800 o, HE `4c812b8d704823a3…` 839 040 o) :

```sh
python scripts/board/carte.py flasher \
  --hp artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/pipeline_dual_hp.mram.bin \
  --he artifacts/firmware/bicoeur-512-fond12-v6.3-reprise-he-2026-12-19/pipeline_dual_he.mram.bin@0x80300000 \
  --note "video: plans 3, 4, 7 (v6.3)"
```

**B. Rapide 416 sur v6.3** — dossier `artifacts/firmware/rapide-416-v6.3-2026-12-19/`
(HP `hp_416` `ba832e4f135ca6cf…` 1 984 992 o, HE identique à la v6.3) :

```sh
python scripts/board/carte.py flasher \
  --hp artifacts/firmware/rapide-416-v6.3-2026-12-19/hp_416.mram.bin \
  --he artifacts/firmware/rapide-416-v6.3-2026-12-19/pipeline_dual_he.mram.bin@0x80300000 \
  --note "video: plan 5 (rapide 416)"
```

**C. Selftest 416, image d'essai à 4 animaux** (même dossier que B ; HP `b444f07a5331ebb1…` 2 504 192 o) :

```sh
python scripts/board/carte.py flasher \
  --hp artifacts/firmware/rapide-416-v6.3-2026-12-19/hp_416_selftest.mram.bin \
  --he artifacts/firmware/rapide-416-v6.3-2026-12-19/pipeline_dual_he.mram.bin@0x80300000 \
  --note "video: plan 6 (selftest 416, 4 animaux)"
```

Le selftest injecte une image fixe à la place de la caméra : à annoncer comme tel dans le montage (ne pas le
présenter comme une prise de vue). **Variante selftest 512 sur v6.3 : absente** du dossier v6.3 (seule la v6.3 sans
option y figure) ; une image selftest 512 existait pour le HP `82fda458…` de l'ancienne référence terrain03, non
rejouée sur le HE v6.3 : à vérifier avant tout usage, sinon rester sur le 416.

## (d) Chiffres en surimpression (repris d'AGENTS.md uniquement)

| Plan | Texte à l'écran | Étiquette | Source (AGENTS.md) |
|---|---|---|---|
| 3 | Tour 109,65 ms — 9,06 img/s (scène vide, 512, détecteur 105 ms) | MESURÉ | puce v6.3, cycle 111 |
| 5 | 12,45 img/s — tour 79,75 ms (scène vide, 416) | MESURÉ | puce Rapide 416, cycle 115 |
| 6 | Latence de bout en bout `e2e_us` : 187,7 ms en moyenne, 216 ms au plus (selftest 416, 4 animaux) ; tour 94,8 ms (10,5 img/s) | MESURÉ | puce Rapide 416 |
| 6 | Classification HE : 66,6 ms (4 animaux, 416) | MESURÉ | puce Rapide 416 |
| 7 | Reprise du HE après reset : 0,43 / 0,485 / 0,64 s (min / moy / max), 10/10 (REQ-035 ≤ 2 s tenue) | MESURÉ | puce v6.3 |
| 8 | Rejeu 48 images : 58 boîtes, espèces et logits identiques à la référence ; rappel 0,8958, chaîne 0,7917 (416) | MESURÉ | puces v6.3 et Rapide 416 |
| 8 | Contre la référence TOSA (416) : décisions et espèces 58/58, codes 52/58 | PC | puce Rapide 416 |

À ne **pas** afficher : `e2e_us` de la v6.3 en 512 (non relevé sur la v6.3 : la dernière valeur d'AGENTS.md est
273,7 ms sur la v6.2, selftest 5 animaux, ne pas la présenter comme v6.3) ; la consommation (REQ-034 non mesurée,
aucun instrument) ; toute précision en nature (gain 24–48 px attesté sur PC seulement).

## (e) Gestes physiques réservés à l'humain

- **Cadrage** : carte fixée (trépied ou serre-joint), axe de la caméra perpendiculaire à l'écran ou au tirage,
  distance de départ conseillée 0,5 m (POSÉ, notes/2026-12-16-inventaire-terrain.md §3). Le LCD est filmé de face :
  éviter les reflets, un seul tampon d'affichage = scintillement possible à la caméra de téléphone (inventaire §2),
  donc régler la vitesse d'obturation / fréquence d'image du téléphone en essai.
- **Éclairage** : pièce tamisée, sans reflet sur l'écran qui présente les animaux ; luminosité de l'écran à 50 %
  (notée), veille désactivée.
- **Images devant la caméra** : écran d'au moins 24″ ou tirages. Images du jeu de test `data/datasets/inat/faune`
  (CC0, CC BY, CC BY-SA ; **citer l'auteur** de chaque image visible, colonne `attribution` de `sources.csv`).
  Ne pas utiliser les images des pièges photographiques (licence non vérifiée). Le banc `scripts/board/banc_camera.py`
  (page plein écran) peut servir de diaporama ; il n'a **pas été testé sur la carte** (à vérifier).
- **Plan 7 (reset du HE)** : geste ou commande `scripts/board/r2_reset_he.py` / `reset_dual.py --mode he-seul` via la J-Link
  (verrou de carte) ; demander à l'humain de le déclencher en cadrage.
- **Cavaliers J15** : seulement si la console série (REQ-023, UART2, 115 200 bauds) est filmée : les passer de
  SEUART à UART2, **les remettre sur SEUART avant tout flash**. Sans console, les laisser sur SEUART et filmer le LCD ;
  les temps peuvent s'afficher par la J-Link (`lire_dual.py`, aucun geste). Câble sur **J2 « PRG USB »**, jamais J1 seul.
- Câble de données (pas de charge seule), interrupteur J-Link EN-DIS sur EN.

## (f) Matériel et check-list avant tournage

Matériel : carte AppKit E7 (MT9M114, LCD 480×800), câble USB de données sur PRG USB, trépied ou serre-joint, écran
≥ 24″ ou tirages, téléphone ou caméra de tournage avec pied, éclairage tamisé / lampe sans reflet, PC avec le venv
et la J-Link, micro pour la voix off, (option) adaptateur pour filmer la console.

Check-list :

1. `source scripts/board/env.sh && python scripts/board/carte.py statut` : verrou libre, et quel firmware est
   dessus (`artifacts/carte/etat.json`). La carte doit être sur la v6.3 ou sera reflashée (A). Si le verrou est tenu
   (code 75), attendre : ne jamais forcer.
2. Vérifier les sha256 des images contre les LISEZMOI des dossiers d'archive.
3. Flasher A, puis `python scripts/board/lire_dual.py` (ou équivalent) pour contrôler : tour ≈ 109,65 ms, `hp_stalls` et
   `hp_dropped` à 0 sur scène vide (comparer aux valeurs MESURÉ ; écart notable = ne pas filmer).
4. Cavaliers J15 sur SEUART (avant tout flash) ; PRG USB branché ; J-Link détectée.
5. Préparer les images (jeu de test inat, auteurs notés) ; test de cadrage ; réglage de l'écran de présentation.
6. Essai de prise de vue du LCD : scintillement, lisibilité des noms d'espèces (police 8×12, fine : prévoir un
   plan rapproché ou un zoom au montage).
7. Après tournage : `carte.py statut`, remettre la carte sur la v6.3, noter l'état dans le compte rendu.

## À vérifier avant le tournage

- `e2e_us` et temps de classification du 512 sur la v6.3 (non relevés dans AGENTS.md pour cette version).
- Existence d'un selftest 512 à 4-5 animaux compatible HE v6.3 (non archivé ici).
- Lecture de l'écran à la caméra de tournage (scintillement, espèce N-1) ; durée réelle du flash (≈ 70 s indiqué).
- Banc caméra (`banc_camera.py`) jamais exécuté sur la carte.
- Scène réelle (pas d'écran) : aucun chiffre de détection en nature ne doit apparaître.
