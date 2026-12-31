# Plan : passe Aidge qui réduit les Rescale du détecteur 512 (2026-12-19, agent 09, lecture seule)

Suite de `notes/2026-12-19-vela-placement.md` (section « Diagnostic des 60 Rescale »). Modèle :
`exports/npu/exp-resolution-2026-12-16-sq512/model.tosa` (101,24 ms sous Vela 5.1.0, 71,42 ms sous 5.2.0). Tout est
estimé sur PC ; aucun chiffre ne vient de la carte. Gains **[POSÉ]**, déduits des cycles par couche de Vela
(`exports/npu/rescale-diag-2026-12-19/ref/` pour la 5.1, `ref_vela52_verbose/` pour la 5.2).

## Ce qui change par rapport au diagnostic du cycle 75

Le levier L1 (« composer chaque chaîne Res × Scaling en **un RESCALE** ») ne rendait pas les mêmes codes. Il
existe une variante **exacte** : un RESCALE int8 → int8 (multiplicateur, décalage, arrondi, saturation) ne dépend
que du code int8 qu'il reçoit. Une chaîne de 2 à 4 RESCALE séparés par des Concat (simple placement mémoire) est
donc une fonction de 256 valeurs, qu'une **TABLE int8** de TOSA reproduit exactement. C'est le même argument que
`scripts/npu/silu_table.py` (4 opérateurs → 1 TABLE, validé sur la carte à l'octet près).

Une TABLE a deux avantages sur un RESCALE composé, pour un coût par élément semblable (Vela 5.1 fait des deux un
AvgPool NOP, avec ou sans LUT : `tosa_graph_optimiser.convert_table_to_lut`, `rewrite_rescale`) :
- elle se compose **exactement** avec la TABLE du SiLU qui la précède (table de table) ;
- Vela la replie comme LUT dans l'opérateur qui la précède (convolution, sans doute ADD **[POSÉ]**), s'il est
  son seul consommateur.

La variante avec perte (L1 sous forme de RESCALE) n'a donc plus d'intérêt : même volume restant, sans repli
possible, et elle oblige à refaire la référence TOSA.

## 1. Les 60 Rescale autonomes par origine

Rattachement de `categories.py`, coûts sous Vela 5.1 (101,24 ms) et sous Vela 5.2 (71,42 ms). La commande est
celle du diagnostic, avec en plus le CSV de la 5.2. Le TOSA compte 66 RESCALE int8 → int8 (10,70 M éléments) ;
Vela en garde 60 autonomes.

| Classe | Origine dans le graphe quantifié d'Aidge | n | Vela 5.1 | Vela 5.2 |
|---|---|---|---|---|
| A | Quantizer « Res » : alignement d'une entrée de Concat (moitiés du Split de cv1, sorties TABLE) | 20 | 4,63 ms | 2,32 ms |
| A' | idem, entrée issue d'un RESCALE (sortie d'ADD résiduel) | 2 | 0,49 | 0,25 |
| B | « _Scaling » d'un Concat binaire interne vers le Concat externe (découpage n-aire → binaire de la PTQ) | 12 | 5,85 | 2,93 |
| C | « _Scaling » en sortie du Concat externe, devant la convolution cv2 | 12 | 8,48 | 4,24 |
| D | « Res » du résiduel des bottlenecks (int8 → int8 saturant, puis int8 → int32 de l'ADD) | 7 | 1,82 | 0,91 |
| E | SPPF : max-pool → Concat (2) et max-pool → max-pool (`--rescale-maxpool`, 1) | 3 | 0,26 | 0,13 |
| F | PSA : Split de qkv → Transpose | 2 | 0,25 | 0,25 |
| G | upsample → Concat, facteur exactement 1 (2^30 >> 30) | 2 | 0,99 | 0,49 |
| **Total** | | **60** | **22,77** | **11,52** |

Aucune Rescale autonome ne vient d'un SiLU (TABLE fusionnée dans la convolution), ni d'une sortie de MatMul.
A, A', B, C, une partie de E et G viennent de **14 Concat externes** (11 C2f/C2fCIB, SPPF, 2 Concat du cou) :
chacun est un arbre de Concat binaires dont chaque feuille traverse 1 à 4 RESCALE.

Les feuilles de ces 14 arbres, avec le traitement que leur réserve la passe P1 (calcul du 2026-12-19 sur
`graph.pkl`, script en annexe) :

| Feuille | Volume | Traitement exact proposé |
|---|---|---|
| chaîne identité (G, résiduel du PSA) | 0,56 M | aucune : la feuille entre directement dans le Concat |
| sortie TABLE (SiLU) dont le Concat est le seul consommateur | 0,33 M | chaîne composée dans la table du SiLU : **coût nul** |
| sortie d'ADD (RESCALE int32 → int8) à un seul consommateur | 0,55 M | TABLE autonome ; Vela la replie peut-être en LUT de l'ADD **[POSÉ]** |
| moitiés du Split de cv1 (SLICE) | 1,60 M | TABLE autonome (la sortie de cv1 a 2 ou 3 consommateurs) |
| sortie TABLE ou max-pool à 2 consommateurs (cou, SPPF) | 1,19 M | TABLE autonome |
| **reste en TABLE autonome** | **3,34 M** (2,79 M si repli dans l'ADD) | contre 10,70 M éléments de RESCALE aujourd'hui |

Coût moyen d'un RESCALE autonome, mesuré par Vela sur ce modèle : 2,13 ms par million d'éléments (5.1), 1,08 ms
(5.2). Une TABLE autonome est supposée coûter autant **[POSÉ]**, ce que l'étape 0 vérifie.

## 2. Passe par classe : exactitude, emplacement, gain [POSÉ]

| Id | Classes | Mécanisme | Exact à l'octet ? | Où | Gain Vela 5.1 | Gain Vela 5.2 |
|---|---|---|---|---|---|---|
| **P1** | A, A', B, C, E (Concat), G | aplatir chaque arbre de Concat en **un** Concat n-aire ; remplacer la chaîne de chaque feuille par **une TABLE** (rien si c'est l'identité) | **oui**, par construction | graphe Aidge, juste après la PTQ (enveloppe `sdk.quantize`, comme `rescale_maxpool.py`), puis export en TABLE (méta-opérateur, comme `silu_table.py`) | **12,5 ms** (19,6 − 7,1) ; 14,7 ms si repli dans l'ADD et si la copie de G disparaît | **6,2 ms** (9,8 − 3,6) ; 7,3 ms au mieux |
| **P1b** | (inclus dans P1) | table de la feuille composée dans la `QuantizedSiLU` qui la produit | oui | crochet de `silu_table.py`, après `fusionner` | inclus dans P1 (0,33 M éléments, ≈ 0,7 ms) | ≈ 0,35 ms |
| P2 | A (moitié y0) | couper cv1 en deux convolutions (y0, y1) pour que la table de y0 se compose dans son SiLU | oui | graphe Aidge avant la PTQ ou après (poids découpés) | ≤ 1,6 ms **moins** la relecture de l'entrée de cv1 : à mesurer par Vela | ≤ 0,8 ms, idem |
| P3 (= L3) | D | reporter 1/a sur la table de m.cv2 et a sur l'échelle de sortie de l'ADD | **non** : supprime la saturation du résiduel (codes > 73 écrêtés par ×1,744) | graphe Aidge après la PTQ (échelles des Quantizer) | 1,8 ms | 0,9 ms |
| P4 (≈ L4) | les TABLE restantes sur les SLICE | sortir la table SiLU de cv1 directement à l'échelle du Concat ; corriger l'échelle d'entrée de m.cv1 et du résiduel | non : nouvel arrondi et saturation sur la branche bottleneck | graphe Aidge après la PTQ (la PTQ C++ n'est pas modifiable) | ≤ 3,4 ms | ≤ 1,7 ms |
| P5 | F | facteur reporté dans les multiplicateurs par canal du RESCALE de la convolution qkv (sans activation) | non (deux arrondis deviennent un) | graphe Aidge ou TOSA | 0,25 ms | 0,25 ms |
| – | D seul | TABLE exacte à la place du Res saturant | oui | – | 0 | 0 |
| – | fusion dans une convolution en entrée | – | impossible exactement : l'U55 ne change l'échelle qu'en sortie, et l'arrondi précède la convolution | – | – | – |

Détail du chiffrage de P1 :
- volume retiré : A + A' + B + C + E (Concat) = 19,62 ms en 5.1 et 9,83 ms en 5.2. G n'est pas compté : le
  prototype du cycle 75 montre que Vela garde une copie derrière l'upsample.
- volume ajouté : 3,34 M éléments de TABLE, soit 7,1 ms (5.1) ou 3,6 ms (5.2).

Il reste 0,99 / 0,49 ms possibles si la sortie de l'upsample s'écrit directement dans le Concat aplati, et
1,2 / 0,6 ms si Vela replie la TABLE dans l'ADD.

Report sur la carte **[POSÉ]**, avec un rapport carte/Vela d'environ 1,03 :
- **Vela 5.1** : détecteur 104 → ≈ 91 ms, tour 164,1 → ≈ 151 ms (6,6 img/s) ;
- **Vela 5.2** : −6 ms environ sur le détecteur que mesurera la carte (mesure en cours, agent 03).

**Recommandation : P1 + P1b seulement.** C'est le seul levier exact. Il n'exige ni nouvelle référence TOSA, ni
nouveau rappel. P3 et P4 n'ajoutent que 0,9 à 2,6 ms sous Vela 5.2 et doivent refaire le rappel Missouri (≈ 3,7 h
chacun) : à garder pour plus tard. P2 et P5 : seulement si un prototype Vela les montre positifs.

## 3. Plan de code (pour Sonnet)

Agent : 03 (détecteur et export). Fichiers nouveaux : `scripts/npu/concat_table.py`. Fichiers modifiés :
`scripts/npu/silu_table.py`, `scripts/npu/sdk_eval_detector.py`, `scripts/npu/check_reecritures_tosa.py`.
Rien n'est modifié dans les dépôts du porteur.

### Étape 0 — vérifier le coût d'une TABLE autonome dans Vela (30 min, avant d'écrire la passe)

Les deux hypothèses à vérifier : une TABLE autonome coûte autant qu'un RESCALE autonome, et un Concat n-aire alimenté
par des TABLE ne crée pas de `MemoryCopy`. Le plus court est de les tester sur le petit réseau de
`check_reecritures_tosa.py`, une fois l'étape 4 faite. Si la TABLE autonome coûte nettement plus (plus de 1,3 fois
le RESCALE), arrêter et le signaler : le gain de P1 tombe vers 8 ms (5.1).

### Étape 1 — `scripts/npu/concat_table.py` : le calcul des tables

```python
# En-tête dans le style de rescale_maxpool.py : défaut visé, argument d'exactitude, usage, contrôle.
import numpy as np, aidge_core
from aidge_tosa.operators.Quantizer import quantizer_scales
from silu_table import CODES, rescale            # même arithmétique entière que l'export du fork

def table_chaine(echelles, nom):
    """Codes int8 de sortie, pour chacun des 256 codes d'entrée, d'une suite de RESCALE int8 -> int8."""
    x = CODES.copy()
    for e in echelles:
        x = rescale(x, e, nom)                     # scale32, arrondi simple, zéros nuls, saturation int8
    return x.astype(np.int8)

def est_identite(echelles, nom):
    return np.array_equal(table_chaine(echelles, nom), CODES.astype(np.int8))
```

`rescale()` de `silu_table.py` reproduit le RESCALE que le fork émet pour un Quantizer (validé par l'identité de
`--silu-table`). Aucune autre sémantique n'est à réécrire.

### Étape 2 — repérer les arbres et leurs feuilles

```python
def q88(n):   # Quantizer int8 -> int8 à échelle unique et positive
    if n.type() != "Quantizer": return False
    op = n.get_operator(); i8 = aidge_core.dtype.int8
    e = quantizer_scales(n)
    return op.get_input(0).dtype == i8 and op.get_output(0).dtype == i8 and len(e) == 1 and e[0] > 0

def descendre(t):          # depuis la sortie d'un Concat : Quantizers q88 à un seul enfant, jusqu'au vrai consommateur
    post = []
    while len(enfants(t)) == 1 and q88(enfant(t)): post.append(enfant(t)); t = enfant(t)
    return t, post         # t = dernier nœud de l'arbre ; ses enfants = consommateurs (conv cv2…)

def concats_externes(g):   # Concat dont la sortie (après Quantizers q88) ne va pas dans un autre Concat
    ...

def feuilles(concat, chemin=()):
    """[(nœud source, sortie de la source, [échelles de la feuille à la sortie de l'arbre])], de gauche à droite,
    ce qui conserve l'ordre des canaux. On remonte les q88 à un seul enfant et les Concat internes à un seul
    enfant ; tout autre nœud est une feuille."""
```

Conditions de refus (on laisse l'arbre tel quel et on le compte dans `bilan["refus"]`) :
- un Concat interne ou un q88 intermédiaire a un autre consommateur ;
- les axes diffèrent ;
- un Quantizer a une échelle par canal.

Les échelles d'une feuille sont celles de ses q88 propres, puis celles des « _Scaling » des Concat qu'elle
traverse (post du Concat interne, puis post du Concat externe).

### Étape 3 — réécrire (crochet après `sdk.quantize`, comme `rescale_maxpool.installer`)

Pour chaque Concat externe accepté :
1. Créer `nouveau = aidge_core.Concat(len(feuilles), axis=<axe du Concat externe>, name=f"{externe.name()}_plat")`.
   Lui donner le même backend et le même type que l'ancien (`set_backend`, `set_datatype(int8)`), puis l'ajouter au
   graphe (`graphe.add(nouveau)`).
2. Pour chaque feuille *i* (source, sortie *s*, échelles) :
   - **identité** (`est_identite`) : brancher la source directement, `source.add_child(nouveau, s, i)` ;
   - **sinon** : créer un nœud `ConcatTable` à une entrée, qui garde la table, et le placer entre la source et
     `nouveau`. Le nœud est un `GenericOperator("ConcatTable", nb_data=1, nb_param=0, nb_out=1)`, de type int8 ;
     sa table est rangée dans un dict du module, `TABLES[nom] = table_chaine(...)`, sous un nom unique
     `f"{externe.name()}_t{i}"`.
3. Rebrancher les consommateurs : pour chaque `(enfant, entrée)` du dernier nœud de l'arbre, faire
   `nouveau.add_child(enfant, 0, entrée)`.
4. Retirer du graphe les Concat internes, l'externe et tous les q88 de l'arbre (`graphe.remove(n)`, après
   `remove_child` côté sources).
5. `graphe.forward_dims(allow_data_dependency=True)` et `forward_dtype()`. Vérifier que la forme de sortie de
   `nouveau` est celle de l'ancien externe (`assert`).

Bilan : `{"concats": n, "tables": n, "identites": n, "refus": n}`.

Repli si `GenericOperator` passe mal la relocalisation NHWC ou les passes du fork : faire de chaque feuille un
**méta-opérateur** de 1 à 4 clones des Quantizer de sa chaîne, posés à la suite (`node.clone()`, puis
`aidge_core.fuse_to_metaop`), sur le modèle de `QuantizedSiLU`. Son exporteur recalcule alors la table depuis les
`quantizer_scales` du micro-graphe, et la recette est retirée de `_fusion_registry` comme dans `silu_table.py`.

### Étape 4 — export TOSA du nœud `ConcatTable`

C'est la copie de `QuantizedSiLU.export` dans `silu_table.py` :
- `@ExportLibTOSA.register("ConcatTable", ImplSpec int8 → int8)` ;
- `tosa_graph.addConst([256], INT8, TABLES[nom])`, puis `addOperator(ts.Op.TABLE, [entrée, table], [sortie],
  TableAttribute())`.

Le calcul de référence d'Aidge (`forward` sur CPU, utilisé par `sdk_eval_detector` pour le flottant et la
calibration) n'intervient plus après la PTQ. Vérifier seulement que l'export n'appelle pas `forward()` sur le
graphe quantifié. Si c'est le cas, enregistrer une implémentation CPU Python qui fait `table[x + 128]`.

### Étape 5 — P1b : composer dans la table du SiLU (`silu_table.py`)

Dans `abaisser_sigmoides_puis_silu`, après `fusionner(graphe)` :

```python
for n in [n for n in graphe.get_nodes() if n.type() == "ConcatTable"]:
    p = n.get_parent(0)
    if p is not None and p.type() == TYPE and len(list(p.get_children())) == 1:
        A_COMPOSER[p.name()] = concat_table.TABLES[n.name()]      # table appliquée après celle du SiLU
        # retirer n : p.add_child(enfant_de_n, 0, entrée) ; graphe.remove(n)
        bilan["silu_composees"] += 1
```

Et dans `QuantizedSiLU.__init__` :
`if node.name() in A_COMPOSER: self.table = A_COMPOSER[node.name()][self.table.astype(np.int64) + 128]`.

Le nom du nœud doit être fixé avant la composition (`fusionner` le fait). Le repli dans un ADD est laissé à
Vela : rien à coder.

### Étape 6 — branchement et contrôle

- `sdk_eval_detector.py` : option `--concat-table`, qui appelle `concat_table.installer()` **après**
  `rescale_maxpool.installer()` (les deux enveloppent `sdk.quantize` ; l'ordre garantit que le Quantizer du SPPF
  est déjà déplacé). Ajouter `result["concat_en_table"] = bilan`.
- `check_reecritures_tosa.py` :
  - ajouter au petit réseau un C2f (conv cv1 → SiLU → Split en 2 ; bottleneck à résiduel sur la 2e moitié ;
    Concat à 3 entrées → cv2) et un Concat du cou (upsample + SiLU à 2 consommateurs) ;
  - l'exporter avec et sans `--concat-table` ;
  - ajouter `--images <dossier> -n N`, pour comparer sur de vraies images (codes calculés par
    `mountain.chain.image_codes`, comme `reference_des_sondes`) et pas seulement sur des tirages au hasard.
- Test pytest rapide (sans Aidge) : `table_chaine` sur des échelles tirées au hasard comparée à l'application
  successive de `rescale`, et `est_identite([1.0])` vrai.

## 4. Commandes de validation

Les exports se font sous Windows dans le venv du dépôt, `OMP_NUM_THREADS=4` (déjà dans `env.sh`). Chaque sortie
porte un nom unique.

```sh
source scripts/board/env.sh &&
# (a) petit réseau : mêmes codes TOSA avec et sans les réécritures, et bilan Vela des deux
python scripts/npu/check_reecritures_tosa.py --out exports/npu/orch03-concat-table-check-2026-12-XX

# (b) export 512 avec la passe (mêmes options que la référence sq512, + --concat-table)
python scripts/npu/sdk_eval_detector.py --onnx models/detector/MDV6-yolov10-c_brut_512_plancher8.onnx --size 512 \
  --dataset data/datasets/inat/faune --eval 40 --cls-range 16 --silu-table --rescale-maxpool --concat-table \
  --out exports/npu/orch03-concat-table-sq512-2026-12-XX

# (c) contrôle d'identité : les 6 sorties TOSA identiques à l'octet, sur 16 tirages puis 32 vraies images
python scripts/npu/check_reecritures_tosa.py --compare exports/npu/exp-resolution-2026-12-16-sq512 \
  exports/npu/orch03-concat-table-sq512-2026-12-XX -n 16
python scripts/npu/check_reecritures_tosa.py --compare exports/npu/exp-resolution-2026-12-16-sq512 \
  exports/npu/orch03-concat-table-sq512-2026-12-XX --images data/datasets/inat/faune -n 32

# (d) gain Vela, même TOSA, sous les deux versions (5.1.0 = vela.exe du venv principal ; 5.2.0 = vela du PATH)
INI=C:/Dev/AIDGE/alif_aidge_sdk/alif_aidge_sdk/vela/ensemble_vela.ini
OPTS="--accelerator-config=ethos-u55-256 --memory-mode=Shared_Sram --system-config=RTSS_HP_SRAM_MRAM --config $INI --verbose-performance"
/c/Dev/AIDGE/AIDGE-MountAIn/.venv/Scripts/vela.exe $OPTS --output-dir exports/npu/orch03-concat-table-sq512-2026-12-XX/v51 \
  exports/npu/orch03-concat-table-sq512-2026-12-XX/model.tosa > exports/npu/orch03-concat-table-sq512-2026-12-XX/v51/vela.log
vela $OPTS --output-dir exports/npu/orch03-concat-table-sq512-2026-12-XX/v52 \
  exports/npu/orch03-concat-table-sq512-2026-12-XX/model.tosa > exports/npu/orch03-concat-table-sq512-2026-12-XX/v52/vela.log
# attendu [POSÉ] : 101,24 -> ≈ 88,7 ms (5.1) ; 71,42 -> ≈ 65,2 ms (5.2). Lire inference_time dans model_summary_*.csv.
```

Critères :
1. (c) dit **OK** sur les 6 sorties. Le rappel est alors celui de la référence par construction (81,31 % sur
   Missouri 1006), et la référence TOSA `exports/npu/ref-win-2026-12-16-replay50.json` reste valable.
2. (d) : sous Vela 5.1, Rescale + MemoryCopy + TABLE autonomes ≤ 12 ms (contre 22,8 ms), et aucune
   `Concat/MemoryCopy` nouvelle.
3. Sur la carte (agent 02 ou 03) : flasher par `carte.py`, rejouer les 48 images (`replay_chain.py --axf`,
   58/58 et codes à l'octet), puis relire `g_stats` (`lire_dual.py`). La mesure est à enregistrer par
   `mesures.py ajouter --etiquette MESURÉ`.

Rappel Missouri, **seulement si (c) échoue ou pour P3/P4**, ≈ 3,7 h, à lancer en tâche de fond :

```sh
source scripts/board/env.sh && python scripts/detector/eval_camera_traps.py \
  --detector exports/npu/orch03-concat-table-sq512-2026-12-XX --dataset data/datasets/camera_traps/missouri \
  --jobs 4 --out artifacts/res/ct1006-concat-table-512.json
# seuil : rappel >= 81,3 % (référence 81,31 %, ct1006-tosa-int8-512, -0,5 pt toléré seulement pour P3/P4)
```

## 5. Risques

| Risque | Effet | Parade |
|---|---|---|
| L'exporteur du fork émet pour un Quantizer autre chose qu'un RESCALE scale32 à arrondi simple (zéro non nul, double arrondi) | tables fausses, donc des codes différents | (c) le détecte ; `rescale()` est déjà validé sur 69 SiLU |
| Relocalisation NHWC du nouveau Concat : axe | sortie permutée | `aidge_core` réécrit l'axe des Concat (`export_utils.py:608`) ; (c) le détecte |
| `GenericOperator` refusé par les passes du fork | export en échec | repli sur le méta-opérateur de Quantizer clonés (étape 3) |
| La TABLE autonome coûte plus qu'un RESCALE dans Vela | gain ramené vers 8 ms (5.1) | étape 0 |
| Vela garde une copie devant le Concat aplati (entrée identité issue d'un upsample) | −1 ms sur le gain | déjà exclu du chiffrage |
| Le flux de commandes de Vela 5.2 n'est pas accepté par le pilote | sans lien avec la passe | mesure en cours (agent 03) |

## Annexe : reproduire l'analyse

- Classes sous Vela 5.2 : `categories.py` exécuté avec `ref_vela52_verbose/model_per-layer.csv`, constante 101,24
  remplacée par 71,42.
- Feuilles des Concat : parcours de `graph.pkl`. Pour chaque CONCAT externe, on remonte les CONCAT et les RESCALE
  int8 → int8 jusqu'aux feuilles ; on note le type du producteur, le nombre de consommateurs, l'identité de la
  chaîne (multiplicateur 2^30, décalage 30) et le volume. Total des feuilles non identité et non repliables :
  3 342 336 éléments ; repliables dans un SiLU : 327 680 éléments.
