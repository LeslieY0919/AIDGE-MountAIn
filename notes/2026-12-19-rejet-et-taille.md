# Le rejet du fond frappe-t-il la taille ou l'espèce inconnue ? (cycle 119)

Mesure [PC], référence TOSA `fond12` (miroir, marge de recadrage 0,1), détecteur 512 int8 à 0,25. Script :
`scripts/classifier/rejet_et_taille.py` (résultats : `artifacts/res/rejet-et-taille.json`). Rien n'est codé dans le
firmware. Rejet : `c[fond] − max(c[espèces]) ≥ marge`.

## 1. Hors domaine : Missouri, vrais animaux retrouvés (marge −8)

Côté = min(largeur, hauteur) de la boîte annotée dans la vue 512. « Connue » : cerf, sanglier, chevreuil, lièvre, renard,
écureuil roux (espèces de `fond12`) ; « inconnue » : agouti, pécari, paca, ocelot, opossum, etc.

| Côté (px) | Animaux | Rejetés | dont connues | dont inconnues |
|---|---|---|---|---|
| < 48 | 28 | 10 (36 %) | 7/18 (39 %) | 3/10 (30 %) |
| 48–96 | 205 | 53 (26 %) | 8/61 (13 %) | 45/144 (31 %) |
| 96–192 | 239 | 43 (18 %) | 6/61 (10 %) | 37/178 (21 %) |
| > 192 | 77 | 10 (13 %) | 3/28 (11 %) | 7/49 (14 %) |
| Total | 549 | 116 (21 %) | 24/168 (14 %) | 92/381 (24 %) |

## 2. Dans le domaine : iNat, 10 espèces, taille simulée (marge −8)

Boîte « vérité » : celle du détecteur sur l'image d'origine (`frames_test.jsonl`), faute de vérité annotée. L'image
d'origine est réduite par `board_view` pour que le côté de la boîte fasse 128, 64 ou 32 px dans la vue 512, puis posée au
centre d'un fond en miroir (512 × 512), recadrée et classée comme la chaîne. Seules les images dont la boîte native
est au moins aussi grande que la cible entrent (d'où 396 images à 128 px).

| Côté | Imagettes | Rejetées | Top-1 non rejetées | Top-1 sans rejet |
|---|---|---|---|---|
| natif (moyen 201) | 586 | 13 (2,2 %) | 509/573 = 88,8 % | 512/586 = 87,4 % |
| 128 | 396 | 11 (2,8 %) | 341/385 = 88,6 % | 343/396 = 86,6 % |
| 64 | 579 | 15 (2,6 %) | 502/564 = 89,0 % | 507/579 = 87,6 % |
| 32 | 586 | 29 (4,9 %) | 480/557 = 86,2 % | 493/586 = 84,1 % |

## 3. Conclusion

**Les deux, mais l'espèce inconnue et le domaine d'images pèsent bien plus que la taille.** Dans le domaine, le rejet à
32 px est de 4,9 % (2,2 % en taille native) et le top-1 des imagettes gardées ne baisse que de 2,6 points : les petits
animaux des Alpes ne sont pas écartés en masse. Sur Missouri, même les espèces connues sont rejetées à 10–13 % entre 48
et 192 px (contre 2–3 % dans le domaine) : c'est le changement de domaine (pièges tropicaux, infrarouge). La taille
joue un peu (Missouri < 48 px : 36 %, mais 28 boîtes seulement ; 7/18 connues).

**Marge par taille.** Attention au sens : on rejette si `diff ≥ marge`, donc −16 ou −24 est plus *strict* que −8
(il rejette davantage). Une marge plus permissive est une valeur plus haute. Chiffres avec −8 au-dessus de 48 px
(côté de la boîte détectée) :

| Marge sous 48 px | Rejet dans le domaine à 32 px | Imagettes gardées, top-1 à 32 px | Vides Missouri signalées |
|---|---|---|---|
| −24 | 46 (7,8 %) | 472/540 | 16/329 |
| −16 | 35 (6,0 %) | 476/551 | 25/329 |
| −8 (aujourd'hui) | 29 (4,9 %) | 480/557 | 28/329 |
| 0 | 23 (3,9 %) | 482/563 | 30/329 |
| +8 | 16 (2,7 %) | 486/570 | 34/329 |
| +16 | 12 (2,0 %) | 489/574 | 38/329 |

Passer à +8 sous 48 px sauve 13 imagettes sur 586 à 32 px (2,2 points) pour 6 vides signalées de plus (+1,8 point des
images vides) ; le gain est faible et le top-1 des gardées baisse (86,2 → 85,3 %). **Pas recommandé** : la taille n'est
pas la cause principale, et la marge −8 reste. Sans rejet, 81/329 images vides sont signalées.

## Limites

- Boîte « vérité » iNat = détecteur ; réduction simulée (pas un vrai animal lointain : même texture, mêmes
  couleurs, fond miroir de l'image réduite, qui n'est pas un décor naturel).
- Missouri : 28 boîtes sous 48 px seulement (10 inconnues, 18 connues) ; séquences corrélées.
- Le côté de Missouri est mesuré dans la vue 512 (`cotes_px`), celui des vides sur la boîte détectée.
