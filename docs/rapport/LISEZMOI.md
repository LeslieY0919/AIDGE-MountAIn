# Rapport AIDGE MountAIn — chaîne de génération

Document A4 en HTML/CSS exporté en PDF, publié sous CC BY 4.0. Style : rigueur d'article, mise en page de plaquette.

## Régénérer

```sh
source scripts/board/env.sh && python scripts/rapport/generer.py
# avec captures PNG de pages (examen visuel) :
python scripts/rapport/generer.py --captures _captures/rapport-maquette --pages 1 2 3
```

Sortie : `docs/rapport/sortie/rapport.pdf` (dossier non versionné).

## Outil PDF

Google Chrome en mode headless (`--print-to-pdf`), trouvé dans `C:\Program Files\Google\Chrome`. Edge est le repli ;
`NAVIGATEUR_PDF` force un autre exécutable. Rien à installer. Absents du poste : playwright, weasyprint, pymupdf,
pypdfium2. Faute de rasteriseur de PDF, les captures PNG sont des captures d'écran de Chrome, page par page, depuis le
HTML (mêmes styles que le PDF).

## Contenu

- `rapport.html` : pages `<section class="page">` de 210 × 297 mm ; en-têtes et pieds en CSS, numéros par compteur.
  16 pages : plan complet (message clé par page) ; pages rédigées (classe `redige`) : synthèse, architecture bi-cœur
  (2 pages), performances. Les autres portent « À RÉDIGER ».
- `style.css` : charte (palette montagne, HP bleu / HE vert / zone partagée orange, étiquettes MESURÉ / PC / POSÉ).
- `figures/` : SVG générés (schémas d'architecture, figures matplotlib). Ne pas éditer à la main.
- `scripts/rapport/figures_style.py` : thème matplotlib et palette communs ; `schemas.py` : trois schémas SVG d'après
  `AGENTS.md` (« Bi-cœur ») ; `generer.py` : tout assembler.
- `FAITS.md` : dossier de chiffres sourcés (agent 06). Aucun chiffre du rapport ne doit en sortir.
- `scripts/rapport/donnees.py` : valeurs des figures, avec étiquette et source ; `figures_perf.py` : figures de performances.

## Contrôle des chiffres

`generer.py` vérifie que chaque nombre des pages `redige` figure dans `FAITS.md` (ou dans `donnees.CALCULES`, avec sa
formule) et s'arrête sinon. Le contrôle est lexical (sous-chaîne) : il ne vérifie pas que le nombre est au bon endroit.
`_assemble.html` (non versionné) est la copie de `rapport.html` avec espaces insécables dans les nombres.
