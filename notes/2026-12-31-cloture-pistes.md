# Clôture des pistes ouvertes, sans la carte (2026-12-31)

**Auteur** : Runze Yuan. **Date** : 2026-12-31. **État** : [SIMULÉ] pour les deux cœurs et la boucle du HP, [PC] pour
Vela ; rien n'a été refait sur la carte. Firmware de référence inchangé : v6.7 (HP `750109f7…`, HE `316a2b34…`).

But : donner un verdict aux pistes encore marquées « à faire » ou « en cours » dans `docs/autopilote/PISTES.md`, et dire
franchement lesquelles ne peuvent pas être fermées sans carte ni caméra.

## En bref

| Sujet | Verdict | Étiquette |
|---|---|---|
| **R1 de l'audit** : HP redémarré seul pendant que le HE classe | **reproduit** pour la première fois (10 fois sur 10), **corrigé** par `-DDUAL_HE_RESYNC=ON` (0 sur 10) ; OFF par défaut | SIMULÉ |
| **Caméra muette** (réserve de la piste 38) | la v6.7 **attend pour toujours** ; `-DDUAL_CAMERA_DELAI_MS=500` la fait passer en Défaut (code 8), puis redémarrer ; 0 par défaut | SIMULÉ |
| **Repli de la piste 41** (crochet du NPU jamais appelé) | **testé par injection**, fonctionne : 19 inférences sans crochet, aucune espèce fausse ni absente | SIMULÉ |
| **Piste 43**, trame fraîche | l'ordre écrit dans la fiche **ralentit** le tour (109,7 → 119,4 ms) ; un autre ordre donne −77 ms d'âge d'image à cadence égale, marge trop juste (2 ms) pour l'adopter sans mesure | SIMULÉ |
| **Piste 45**, Vela 5.3 | **abandonnée** : 98 % des commandes du NPU sont identiques, c'est surtout le modèle de coût qui a changé | PC |
| Autres pistes | statuts mis à jour (tableau plus bas) | – |

Les deux options sont désactivées par défaut. Sans elles, l'image compilée avec le vrai SDK est **identique à l'octet**
avant et après nos changements : HP en 416 `c123a123…`, HE `3fd269a7…` (modèles présents sur ce Mac, d'où des empreintes
différentes de la v6.7). Le gel du 2026-12-20 est respecté.

## 1. Les deux cœurs ensemble dans un simulateur

`scripts/dev/simuler_bicoeur.py` compile les vraies sources de `cpp/pipeline_dual/` pour les deux cœurs, avec leur
`CMakeLists.txt`, et les fait tourner ensemble dans Renode. Seul le SDK est remplacé (`cpp/pipeline_dual/sdk_simule/`,
voir son `LISEZMOI.md`). Chaque trame porte son numéro dans ses couleurs : une espèce rendue à la mauvaise image se voit
tout de suite.

**Limites.** Pas de cache (un défaut comme R4 ne se voit pas), pas de vrai NPU ni de vraie caméra, durées imposées. Les
millisecondes ci-dessous disent que la logique repart, pas combien de temps la carte mettrait.

```sh
source scripts/board/env.sh
python3 scripts/dev/simuler_bicoeur.py                 # 14 scénarios, 80 s environ
python3 scripts/dev/simuler_bicoeur.py --long --json build/simu_bicoeur/resultats.json   # 21 scénarios, 5 min
```

Résultats de `--long` (203 s simulées, 21 scénarios sur 21 conformes, **aucune espèce fausse**) :

| Scénario | Résultat |
|---|---|
| Régime normal, durées et nombre d'animaux au hasard | 78 tours, 92 espèces justes, 0 absente |
| Une inférence sur trois sans le crochet du NPU (piste 41) | 19 replis, 77 justes, 0 absente |
| Une capture sur cinq en échec | 101 justes, 0 absente |
| Une inférence du classifieur sur 23 en échec | 140 justes, 65 absentes : une seule imagette en échec retire les espèces de **toute** l'image |
| HE trop lent (450 ms par image) | le HP continue à 7,3 tours/s ; espèces de retour ensuite |
| HE arrêté 1 s | 9 tours pendant l'arrêt ; espèces de retour en 280 ms |
| 15 resets du HE seul | 15 reprises, 160 à 260 ms (carte : 0,43 à 0,64 s, MESURÉ, v6.3) |
| 3 inférences du détecteur en échec | code 9, reset 2 s plus tard, espèces de retour (carte : 5/5, MESURÉ, v6.4) |
| 141 pannes au hasard, six tirages, images avec les deux options | 504 justes, **0 fausse** ; retour à la normale à chaque fois |

### R1 : le HP redémarre pendant que le HE classe

L'audit du 2026-12-19 l'avait prévu en lisant le code
([notes/2026-12-19-audit-he-mailbox.md](2026-12-19-audit-he-mailbox.md)). Le HP remet les compteurs de la boîte aux
lettres à zéro, puis le HE, qui finissait son travail, écrit son ancien compteur par-dessus. `done_seq` passe devant
`req_seq` : le HE sert alors des demandes que personne n'a publiées.

| 18 resets du HP seul par image | HE de la v6.7 | HE avec `DUAL_HE_RESYNC` |
|---|---|---|
| HE en train de classer au moment du reset | désaccord **10 fois sur 10** | 0 sur 10 |
| HE au repos | 0 sur 8 | 0 sur 8 |
| Espèces rendues ensuite, quand le HE classait | 33/63 (3 animaux), 14/45 (5 animaux) | 45/45 et 75/75 |

- Le désaccord ne se résorbe pas seul. L'audit écrivait « plus aucune espèce n'arrive » : en fait il en sort encore une
  partie. Aucune n'est attribuée à la mauvaise image, car le HP jette les réponses dont le numéro d'image ne correspond
  pas.
- **Pourquoi la carte ne l'avait pas montré.** `reset_dual.py --mode hp-seul` arrête d'abord le HP par la J-Link, puis
  le relance. Pendant cet arrêt le HE finit, et les compteurs sont remis à zéro après. Le même geste au simulateur (HP
  arrêté 100 ms [POSÉ]) ne montre rien non plus : 0 désaccord sur 8. En gelant plutôt le HE pendant qu'il classe, le
  défaut sort **12 fois sur 12**, et 0 sur 12 avec l'option. C'est l'essai à refaire sur la carte (§5).
- **Portée réelle : faible sur la v6.7.** L'état Défaut attend 2 s avant de réinitialiser le HP, et le HE a fini bien
  avant (84 ms par image avec 5 animaux, MESURÉ, deux images au plus en attente). Il faut donc un reset immédiat du HP
  seul, par exemple un chien de garde ; la v6.7 n'en a pas.
- Correctif : `DualMailbox::resync()` à la poignée de main, et un second contrôle de `boot_id` avant `complete()`. Test
  hôte S8 dans `cpp/dual_mailbox/host_test/host_he_resume.cpp` (`python tests/check_mailbox_cpp.py`).

### Caméra muette (REQ-035)

`while (!camera_image_ready())` et `wait_for_capture()` du SDK n'ont pas de limite, et le pilote ne signale pas ses
erreurs. Si la caméra cesse d'envoyer ses trames, le HP attend pour toujours : 0 tour et 0 faute en 1,6 s de silence, et
il ne repart que si la caméra repart d'elle-même. REQ-035 n'est donc **pas** tenue dans ce cas.

Avec `-DDUAL_CAMERA_DELAI_MS=500` : un trou de 300 ms ne déclenche rien ; un silence durable donne l'état Défaut (code
8) après deux délais de suite, le reset 2 s plus tard, et les espèces reviennent quand la caméra est revenue.
Test hôte : `python tests/check_double_tampon_cpp.py`. **Reste** : si la caméra ne répond plus du tout au redémarrage
(câble débranché), `hal_camera_init()` du SDK boucle en faisant clignoter la LED. C'est dans le SDK du porteur, non
modifié.

## 2. Piste 43, trame fraîche

`python3 scripts/bench/simuler_tour_hp.py` rejoue la boucle du HP à partir des durées MESURÉES. Une seule inconnue est
calée : la période de la caméra. **39,8 ms (25,1 trames/s)** explique cinq mesures de la carte à 0,2 ms près ; les 33,3
ms supposées jusqu'ici se trompent de 12,7 ms. Cela explique aussi le plafond d'environ 79,5 ms en 416 comme en 320 :
deux trames de la caméra.

| Ordre du travail sous le NPU (512) | Tour, scène vide | Âge de l'image quand le NPU démarre | Tour, 5 animaux |
|---|---|---|---|
| v6.7 | 109,7 ms | 136 ms (116 à 156) | 118,0 ms |
| A : ordre de la fiche 43 | **119,4 ms**, déborde à chaque tour | 56 ms | 119,4 ms |
| B : lancer la caméra, recadrer, afficher, puis attendre et redimensionner | 109,7 ms | **59 ms** (39 à 79) | 118,0 ms |

L'ordre B vieillit moins l'image, sans coût. Au pire cas, il lui reste 2 ms sous le NPU en scène vide. Cette marge ne
dépend que de la période de la caméra, connue seulement par calage : elle disparaît à 41 ms au lieu de 39,8. Le gain (77
ms) est petit devant REQ-003 (230,7 ms MESURÉS pour 1 000 permis). **Non adoptée** : à reprendre avec la carte, après
avoir mesuré la période VSYNC.

## 3. Piste 45, Vela 5.3

`scripts/npu/comparer_vela.py` compile le même `.tosa` avec plusieurs versions de Vela et compare le flux de commandes
du NPU, commande par commande, avec les seuls registres que chacune lit.

| Détecteur | | 5.1.0 | 5.2.0 | 5.3.0 |
|---|---|---|---|---|
| 512 | temps estimé | 101,24 ms | 71,42 ms | 71,43 ms |
| | commandes du NPU | 2 679 | 2 685 | 2 689 |
| | dont identiques à 5.1.0 | – | 2 670 | 2 648 |
| | opérateurs `Rescale` | 60 | 60 | 60 |
| 416 | temps estimé | 59,36 ms | 43,12 ms | 43,12 ms |
| | commandes / identiques à 5.1.0 | 1 978 | 1 985 / 1 965 | 1 989 / 1 943 |

Sur le 512, les 2 046 commandes de *pooling* sont **toutes** identiques entre 5.1 et 5.3, alors que leur temps estimé
est divisé par deux. C'est donc surtout la formule de coût qui a changé : le programme du NPU est le même à 98 % des
commandes, qui produisent 95 % des valeurs calculées. Vela 5.2 l'avait déjà montré sur la carte (104 ms avec les deux
versions, MESURÉ, piste 48) ; la 5.3 n'a pas été flashée. La condition posée par la fiche pour flasher était « si le
nombre de `Rescale` baisse » : il ne baisse pas. **Abandonnée.** Garder Vela 5.1.0, dont le total est à moins de 3 % de
la carte (piste 46).

## 4. État de chaque piste encore ouverte

**Fermées : la réponse existait déjà, seul le statut était resté en arrière**

| Piste | Réponse |
|---|---|
| 2 Chaîne complète | rejeu sur ce poste identique à la référence jusqu'à la v6.7 (MESURÉ) |
| 3 Classifieur | `fond12` adopté : top-1 int8 83,7 %, 85,0 % avec le miroir (PC) |
| 5 Boîte douteuse, 23 zoom | seconde passe abandonnée (piste 29) ; classe « fond » adoptée (piste 30) |
| 7 Affichage | sous le NPU depuis la v5 : plus de coût visible sur le tour (MESURÉ) |
| 9 Tuiles | abandonnées (piste 27) |
| 11 Cinq animaux | tour 118,05 ms, bout en bout 230,7 ms en moyenne et 262,3 au plus, HE 84,2 ms (MESURÉ) |
| 13 Arène en SRAM6–9 | SRAM0 aussi rapide que SRAM1, SRAM8 8,8 fois plus lente (MESURÉ, E0) : non |
| 14 Seuil 0,30 | 0,25 gardé : 0,30 perd 2 points sur 24–48 px (416, PC), 0,15 écarté (piste 50) |
| 25 Jour / nuit | séparés et mesurés (pistes 31 et 32, PC) |
| 26 Démonstration | `docs/video/SCENARIO.md` et mode démo |
| 33 Prétraitement Helium | adopté en v4 ; image RGB en DTCM : aucun gain, OFF |
| 37 `Rescale` et PSA | passe `Rescale` sans gain sur la carte (piste 44) ; PSA : il faudrait réentraîner |
| 46 Étalonnage de Vela | total juste à moins de 3 % ; mais le gain par famille ne l'est pas (−14,3 ms estimés, 0 mesuré, piste 44) |
| 51 Écrêtage du 640 | close avec le 640 |
| 6 Statistiques, 8 disque externe | non faites : aucune exigence ne les demande |

**Limites à dire telles quelles** : 20 (17 % seulement des espèces inconnues rejetées, PC, pas sur la carte) ; 21 (vote
seulement dans `cpp/pipeline_runner`, pas dans le firmware à deux cœurs ; pas de suivi des boîtes) ; 24 (audit à la main
des images vides non fait) ; 31 (leviers pour la nuit non essayés).

**Impossible sans la carte et la caméra** : 15 et 47 (mode réduit du capteur, scène noire à éclairer), 17 (banc avec de
vraies prises de vue), 36 (capture continue, refusée par le HAL, environ 1 ms à gagner).

## 5. À faire quand la carte est disponible

Tout flash est à faire valider avant (AGENTS.md). Une seule commande `carte.py executer` par série de mesures. Compiler
chaque variante dans un dossier neuf : CMake garde les options d'une compilation à l'autre, et l'image « sans option »
d'un dossier déjà utilisé peut encore les contenir.

1. **`DUAL_HE_RESYNC`** : HP de la v6.7 en variante selftest à 5 animaux (le HE classe environ 7 instants sur 10), et HE
   de la v6.7 puis HE avec l'option. Dix fois de suite : arrêter le HE par la J-Link et le tenir arrêté
   (`jlink/he_halt_tient.jlink`, avec une attente de quelques secondes au lieu de 75), redémarrer le HP pendant cet
   arrêt (`reset_dual.py --mode hp-seul`), laisser repartir le HE, puis lire deux fois `lire_dual.py`. Défaut présent si
   `he_served` avance plus vite que `hp_posted`. Attendu : plusieurs fois sans l'option, jamais avec ;
   `g_dual_he_resync` compte les corrections (`.axf` du HE). Finir par le rejeu de 48 images, qui doit être identique.
   `r1_hp_seul.py` seul ne suffit pas : il ne gèle pas le HE.
2. **`DUAL_CAMERA_DELAI_MS=500`** : 40 lectures en scène vide (tour 109,65 ms inchangé, `hp_faults` à 0), puis masquer
   ou couper la caméra : code 8, reset, et retour des images. Vérifier surtout que 500 ms ne déclenche rien quand
   l'exposition s'allonge dans le noir.
3. **Piste 43** : relever la période entre deux trames (elle fixe la marge), puis relancer
   `simuler_tour_hp.py --trame <ms>` avant d'écrire du code.
