"""Les deux images du bi-cœur (HP et HE) ensemble dans Renode, sans carte : concurrence, resets, pannes. SIMULÉ.

Les sources de cpp/pipeline_dual/ sont compilées telles quelles, avec leur CMakeLists.txt ; seul le SDK est remplacé
(cpp/pipeline_dual/sdk_simule/, voir son LISEZMOI.md : ce qui est vrai, ce qui est imité, ce qui manque). Chaque
scénario a sa propre machine ; quatre tournent à la fois : 14 scénarios en 80 s environ, 21 avec --long, trois fois plus
d'essais, en 5 min.

    source scripts/board/env.sh                       # arm-none-eabi-gcc
    python3 scripts/dev/simuler_bicoeur.py            # construit les images, joue tous les scénarios
    python3 scripts/dev/simuler_bicoeur.py --long --json build/simu_bicoeur/resultats.json
    python3 scripts/dev/simuler_bicoeur.py --scenario reset_hp reset_hp_resync

Le simulateur E7 Twin (Renode 1.17) est attendu dans external/E7-simu ; le script se relance avec son Python. Sortie 0
si chaque scénario donne le résultat attendu, y compris ceux où l'on attend un défaut de la v6.7 (reset_hp,
reset_hp_he_gele, camera_muette).

Limites : pas de cache, pas de vrai NPU ni de vraie caméra, durées du NPU imposées. Les temps en ms ne valent pas pour
la carte ; le banc juge la logique : qui attend qui, ce qui revient après une panne, et si une espèce est rendue à la
mauvaise image.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SDK_SIMULE = RACINE / "cpp" / "pipeline_dual" / "sdk_simule"
CONSTRUCTION = RACINE / "build" / "simu_bicoeur"
IMAGES = {   # nom -> (cœur, options) ; « hp » et « he » ont les options de l'image livrée (v6.7)
    "hp": ("HP", []),
    "hp_delai": ("HP", ["-DDUAL_CAMERA_DELAI_MS=500"]),
    "he": ("HE", []),
    "he_resync": ("HE", ["-DDUAL_HE_RESYNC=ON"]),
}
ADRESSE = {"hp": 0x80008000, "he": 0x80300000}   # en MRAM, comme sur la carte
CONTROLE = {"hp": 0x63200000, "he": 0x63210000}  # source/controle.h ; le relevé est 0x100 plus loin
G_DUAL = 0x02340000
DUAL = {"he_ready": 12, "hp_posted": 64, "hp_stalls": 72, "hp_dropped": 92, "req_seq": 96, "done_seq": 128,
        "hp_faults": 0x78284, "hp_fault_code": 0x78288}   # contrôlés à la compilation (source/carte_hp.cpp)
ECRAN = (480, 800)
HASARD = 6             # animaux : 0 à 5, varie d'une image à l'autre
REPRISE_MS = 2000      # REQ-035
ECARTS = ("especes_fausses", "boites_fausses", "recadrages_faux", "images_hors_ordre", "resultats_hors_ordre",
          "entrees_modifiees", "incoherences", "faute_cpu", "profil_sans_debug", "sorties_de_main")


def externe(relatif: str) -> Path:
    """external/ n'est pas versionné : dans un worktree, prendre celui du dépôt principal."""
    if not (RACINE / "external" / relatif).exists():
        r = subprocess.run(["git", "-C", str(RACINE), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return Path(r.stdout.strip()).parent / "external" / relatif
    return RACINE / "external" / relatif


# ---------------------------------------------------------------- images

def construire(noms: list[str], sdk: Path, cmsis: Path) -> None:
    if not shutil.which("arm-none-eabi-gcc"):
        sys.exit("arm-none-eabi-gcc introuvable : lancer d'abord `source scripts/board/env.sh`")

    def une(nom: str) -> str | None:
        coeur, options = IMAGES[nom]
        dossier = CONSTRUCTION / nom
        modele = SDK_SIMULE / f"modele_{coeur.lower()}"
        cmd = ["cmake", "-S", str(RACINE / "cpp" / "pipeline_dual"), "-B", str(dossier), f"-DALIF_SDK={SDK_SIMULE}",
               f"-DALIF_SDK_REEL={sdk}", f"-DCMSIS_SRC_PATH={cmsis}", f"-DALIF_SUBSYSTEM={coeur}",
               f"-DMODEL_DIR={modele}", "-DDUAL_DETECTOR=320", f"-DDUAL_SPECIES_DIR={SDK_SIMULE / 'modele_he'}",
               "-DDUAL_REJET_MARGE=-8", *options]
        for etape in (cmd, ["cmake", "--build", str(dossier), "-j", "2"]):
            r = subprocess.run(etape, capture_output=True, text=True)
            if r.returncode:
                return f"{nom} : {(r.stdout + r.stderr)[-3000:]}"
        return None

    CONSTRUCTION.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(len(noms)) as pool:
        erreurs = [e for e in pool.map(une, noms) if e]
    if erreurs:
        sys.exit("\n".join(erreurs))


def image(nom: str, suffixe: str = "mram.bin") -> Path:
    return CONSTRUCTION / nom / f"pipeline_dual_{IMAGES[nom][0].lower()}.{suffixe}"


def champs(structure: str) -> list[str]:
    texte = (SDK_SIMULE / "source" / "controle.h").read_text(encoding="utf-8")
    return re.findall(r"volatile uint32_t (\w+);", re.search(rf"struct {structure} \{{.*?\n\}};", texte, re.S).group())


# ---------------------------------------------------------------- une machine simulée

class Banc:
    """Une machine Renode avec les deux images. Le temps virtuel n'avance que par avancer()."""

    def __init__(self, session, images: dict[str, str], graine: int, fois: int = 1) -> None:
        self.s, self.alea, self.ms, self.resets_defaut = session, random.Random(graine), 0, 0
        self.fois = fois   # --long : nombre d'essais et durées multipliés
        self._controle, self._releve = champs("Controle"), champs("Releve")
        from e7twin.sim import Image
        for coeur, nom in images.items():
            session.load_image(Image(f"m55_{coeur}", image(nom), load_address=ADRESSE[coeur]))
        # Durées du NPU voisines de celles de la carte (MESURÉ v6.7 : détecteur 105 ms ; HE 84 ms pour 5 imagettes)
        self.regler("hp", graine=graine, npu_ms_min=105, npu_ms_max=105, trame_ms=40, animaux=5)
        self.regler("he", graine=graine, npu_ms_min=8, npu_ms_max=8)
        for coeur in images:
            self._lancer(coeur)

    def cmd(self, ligne: str) -> str:
        return self.s._mon.cmd(ligne, timeout=180)

    # -- réglages et lectures
    def regler(self, coeur: str, **valeurs: int) -> None:
        for nom, v in valeurs.items():
            self.cmd(f"sysbus WriteDoubleWord {CONTROLE[coeur] + 4 * self._controle.index(nom):#x} {v:#x}")

    def lire(self, coeur: str) -> dict[str, int]:
        octets = self.s.read_mem(CONTROLE[coeur] + 0x100, 4 * len(self._releve))
        return dict(zip(self._releve, struct.unpack(f"<{len(self._releve)}I", octets)))

    def effacer(self, coeur: str, champ: str) -> None:
        self.cmd(f"sysbus WriteDoubleWord {CONTROLE[coeur] + 0x100 + 4 * self._releve.index(champ):#x} 0")

    def dual(self, champ: str) -> int:
        return int(self.cmd(f"sysbus ReadDoubleWord {G_DUAL + DUAL[champ]:#x}").split()[-1], 0)

    def he_en_service(self) -> bool:
        return self.dual("req_seq") != self.dual("done_seq")

    def ecarts(self) -> dict[str, int]:
        """Ce qui doit rester nul dans tous les scénarios, sur les deux cœurs."""
        releves = {coeur: self.lire(coeur) for coeur in ("hp", "he")}
        return {f"{coeur}.{c}": r[c] for coeur, r in releves.items() for c in ECARTS if r[c]}

    # -- temps
    def avancer(self, ms: int) -> None:
        while ms > 0:
            pas = min(ms, 50)
            self.cmd(f'emulation RunFor "{pas / 1000:.3f}"')
            self.ms += pas
            ms -= pas
            # Fin de l'état Défaut : sur la carte, un SYSRESETREQ du seul HP
            if self.lire("hp")["reset_demande"] > self.resets_defaut:
                self.resets_defaut += 1
                self.reset("hp")

    def attendre(self, condition, limite_ms: int, pas_ms: int = 10) -> int | None:
        """Avance par pas jusqu'à ce que condition() soit vraie : durée en ms, ou None passé la limite."""
        debut = self.ms
        while not condition():
            if self.ms - debut >= limite_ms:
                return None
            self.avancer(pas_ms)
        return self.ms - debut

    def espece_suivante(self, limite_ms: int = REPRISE_MS) -> int | None:
        reference = self.lire("hp")["especes_justes"]
        return self.attendre(lambda: self.lire("hp")["especes_justes"] > reference, limite_ms)

    # -- cœurs : un reset garde la SRAM telle quelle, comme sur la carte (zone partagée NOLOAD)
    def _lancer(self, coeur: str) -> None:
        from e7twin.sim import mpu_prime
        for ligne in (*mpu_prime(self.s.board, f"cpu_{coeur}"), f"cpu_{coeur} VectorTableOffset {ADRESSE[coeur]:#x}",
                      f"cpu_{coeur} IsHalted false"):
            self.cmd(ligne)

    def reset(self, *coeurs: str) -> None:
        for coeur in coeurs:
            self.cmd(f"cpu_{coeur} IsHalted true")
            self.cmd(f"cpu_{coeur} Reset")
            self.cmd(f"nvic_{coeur} Reset")   # sinon une interruption en cours au moment du reset reste active
        for coeur in coeurs:
            self._lancer(coeur)

    def geler(self, coeur: str, gele: bool) -> None:
        self.cmd(f"cpu_{coeur} IsHalted {'true' if gele else 'false'}")

    def ecran(self, fichier: Path) -> None:
        """Écran du firmware simulé -> PNG, remis à l'endroit (la dalle est montée à l'envers : LCD_ROTATE_180)."""
        from e7twin.sim import _elf_symbol
        adresse = _elf_symbol(image("hp", "axf"), "_ZN12_GLOBAL__N_17g_ecranE")
        brut = (self.s._workdir / "ecran.bin").resolve()
        l, h = ECRAN

        def copie() -> bytes:
            self.cmd(f"python \"System.IO.File.WriteAllBytes('{brut.as_posix()}', "
                     f"self.Machine.SystemBus.ReadBytes({adresse:#x}, {2 * l * h}))\"")
            return brut.read_bytes()
        self.regler("hp", animaux=5)
        self.avancer(600)
        avant = copie()
        for _ in range(60):   # le dessin prend une partie du tour : attendre deux copies identiques
            self.avancer(5)
            if (apres := copie()) == avant:
                break
            avant = apres
        pixels = struct.unpack(f"<{l * h}H", avant)[::-1]
        lignes = bytearray()
        for y in range(h):
            lignes.append(0)
            for p in pixels[y * l:(y + 1) * l]:
                lignes += bytes(((p >> 11) * 255 // 31, (p >> 5 & 63) * 255 // 63, (p & 31) * 255 // 31))

        def bloc(nom: bytes, corps: bytes) -> bytes:
            return struct.pack(">I", len(corps)) + nom + corps + struct.pack(">I", zlib.crc32(nom + corps))
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_bytes(b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", l, h, 8, 2, 0, 0, 0))
                            + bloc(b"IDAT", zlib.compress(bytes(lignes), 9)) + bloc(b"IEND", b""))


# ---------------------------------------------------------------- scénarios

SCENARIOS: dict[str, dict] = {}
SEULEMENT_LONG = ("reset_hp_jlink", "reset_hp_he_gele", "reset_hp_he_gele_resync",
                  "chaos_13", "chaos_14", "chaos_15", "chaos_16")


def scenario(titre: str, attendu: str, hp: str = "hp", he: str = "he", graine: int = 1, toleres: tuple[str, ...] = ()):
    def enregistrer(fonction):
        SCENARIOS[fonction.__name__] = {"titre": titre, "attendu": attendu, "images": {"hp": hp, "he": he},
                                        "graine": graine, "toleres": toleres, "fonction": fonction}
        return fonction
    return enregistrer


def compte(b: Banc) -> str:
    r = b.lire("hp")
    return (f"{r['tours']} tours, {r['especes_justes']} espèces justes, {r['especes_fausses']} fausse, "
            f"{r['sans_espece']} absentes")


@scenario("Régime normal, durées des deux NPU et nombre d'animaux au hasard", "aucune espèce fausse ni absente")
def nominal(b: Banc):
    b.regler("hp", npu_ms_min=60, npu_ms_max=130, animaux=HASARD)
    b.regler("he", npu_ms_min=3, npu_ms_max=14)
    b.avancer(2500 * b.fois)
    r = b.lire("hp")
    return r["especes_justes"] > 20 and r["sans_espece"] == 0, compte(b), r


@scenario("Une inférence du détecteur sur trois sans le crochet du NPU (repli de la piste 41)",
          "le repli publie la bonne image")
def sans_crochet(b: Banc):
    b.regler("hp", sans_crochet=3, npu_ms_min=60, npu_ms_max=130, animaux=HASARD)
    b.avancer(2000 * b.fois)
    r = b.lire("hp")
    return r["sans_crochet_faits"] > 3 and r["especes_justes"] > 10 and r["sans_espece"] == 0, \
        f"{r['sans_crochet_faits']} inférences sans crochet ; {compte(b)}", r


@scenario("Une capture sur cinq en échec", "image sautée, aucune espèce fausse")
def captures_ratees(b: Banc):
    b.regler("hp", camera_echec=5, animaux=HASARD)
    b.avancer(2000 * b.fois)
    r = b.lire("hp")
    return r["tours"] > 10 and r["especes_justes"] > 20, compte(b), r


@scenario("Une inférence du classifieur sur 23 en échec", "image sans espèce, aucune espèce fausse")
def classifieur_en_echec(b: Banc):
    b.regler("he", npu_echec=23)
    b.avancer(1500 * b.fois)
    r = b.lire("hp")
    return r["sans_espece"] > 0 and r["especes_justes"] > 0, compte(b), r


@scenario("HE trop lent : 450 ms par image, échéance du HP à 300 ms",
          "le HP continue (REQ-006), puis les espèces reviennent")
def he_lent(b: Banc):
    b.avancer(500)
    b.regler("he", npu_ms_min=45, npu_ms_max=45)
    b.effacer("hp", "tour_max_ms")
    avant = b.lire("hp")["tours"]
    b.avancer(1500)
    r = b.lire("hp")
    b.regler("he", npu_ms_min=8, npu_ms_max=8)
    b.attendre(lambda: not b.he_en_service(), 1000)
    retour = b.espece_suivante()
    return r["tours"] - avant >= 2 and r["tour_max_ms"] <= 500 and retour is not None, \
        f"{(r['tours'] - avant) / 1.5:.1f} tours/s, tour le plus long {r['tour_max_ms']} ms ; " \
        f"espèces de retour en {retour} ms", {**r, "retour_ms": retour}


@scenario("HE arrêté 1 s, puis relancé", "le HP continue seul, puis les espèces reviennent en moins de 2 s")
def he_arrete(b: Banc):
    b.avancer(500)
    b.geler("he", True)
    b.effacer("hp", "tour_max_ms")
    avant = b.lire("hp")["tours"]
    b.avancer(1000)
    r = b.lire("hp")
    b.geler("he", False)
    retour = b.espece_suivante()
    return r["tours"] - avant >= 5 and retour is not None, \
        f"{r['tours'] - avant} tours pendant l'arrêt, le plus long {r['tour_max_ms']} ms ; " \
        f"espèces de retour en {retour} ms", {**r, "retour_ms": retour}


@scenario("Resets du HE seul à un instant quelconque, 5 animaux", "espèces de retour en moins de 2 s à chaque fois")
def reset_he(b: Banc):
    essais = 5 * b.fois
    b.avancer(500)
    retours = []
    for _ in range(essais):
        b.avancer(b.alea.randrange(5, 240, 5))
        b.reset("he")
        b.avancer(150)   # réponses publiées avant le reset : lues, ne comptent pas comme une reprise
        retour = b.espece_suivante()
        retours.append(None if retour is None else retour + 150)
    bons = [r for r in retours if r is not None]
    return len(bons) == essais, \
        f"{len(bons)}/{essais} reprises, {min(bons, default=0)} à {max(bons, default=0)} ms", {"retours_ms": retours}


def _resets_hp(b: Banc, essais: int = 6, arret_hp_ms: int = 0, geler_he: bool = False) -> tuple[list[dict], str]:
    """Resets du HP seul à un instant quelconque. Une boîte saine a done_seq <= req_seq ; s'il passe devant, le HE sert
    des demandes que personne n'a publiées et le HP lit des réponses d'autres images."""
    lignes = []
    b.avancer(500)
    for i in range(essais * b.fois):
        animaux = (3, 5)[i % 2]   # le HE classe la moitié du temps, ou les trois quarts
        b.regler("hp", animaux=animaux)
        b.avancer(150 + b.alea.randrange(5, 240, 5))
        if geler_he:
            b.attendre(b.he_en_service, 500, 5)
            b.geler("he", True)
        en_service = b.he_en_service()
        if arret_hp_ms:
            b.geler("hp", True)
            b.avancer(arret_hp_ms)
        b.reset("hp")
        if geler_he:
            b.avancer(200)
            b.geler("he", False)
        b.avancer(400)
        avant = b.lire("hp")
        b.avancer(350)
        r = b.lire("hp")
        avance = (b.dual("done_seq") - b.dual("req_seq")) & 0xFFFFFFFF
        lignes.append({"animaux": animaux, "he_en_service": en_service, "desaccord": 0 < avance < 1 << 31,
                       "justes": r["especes_justes"] - avant["especes_justes"],
                       "absentes": r["sans_espece"] - avant["sans_espece"]})
        if lignes[-1]["desaccord"]:   # il ne se résorbe pas : repartir d'un état sain
            b.reset("hp", "he")
            b.avancer(200)

    def groupe(en_service: bool) -> str:
        g = [l for l in lignes if l["he_en_service"] == en_service]
        rendues = [f"{sum(l['justes'] for l in h)}/{sum(l['justes'] + l['absentes'] for l in h)} à {n} animaux"
                   for n in (3, 5) if (h := [l for l in g if l["animaux"] == n])]
        return (f"désaccord {sum(l['desaccord'] for l in g)} fois sur {len(g)}, "
                f"espèces rendues {' et '.join(rendues) or 'sans objet'}")
    return lignes, f"HE en service au reset : {groupe(True)} ; HE au repos : {groupe(False)}"


# Service fantôme : le HE lit un emplacement que le HP est en train de remplir ; l'imagette mêle deux trames, sa réponse
# est jetée.
FANTOME = ("he.incoherences", "he.entrees_modifiees")


@scenario("Resets du HP seul, HE de la v6.7 (défaut R1 de l'audit)",
          "défaut attendu : compteurs en désaccord pour de bon si le HE classait au moment du reset", toleres=FANTOME)
def reset_hp(b: Banc):
    lignes, texte = _resets_hp(b)
    ok = any(l["desaccord"] for l in lignes) and all(l["desaccord"] == l["he_en_service"] for l in lignes)
    return ok, texte, {"essais": lignes}


@scenario("Resets du HP seul, HE avec -DDUAL_HE_RESYNC=ON", "aucun désaccord, toutes les espèces de retour",
          he="he_resync")
def reset_hp_resync(b: Banc):
    lignes, texte = _resets_hp(b)
    ok = any(l["he_en_service"] for l in lignes) and not any(l["desaccord"] or l["absentes"] for l in lignes)
    return ok, texte, {"essais": lignes}


@scenario("Reset du HP seul comme reset_dual.py : J-Link, HP arrêté 100 ms puis relancé, HE de la v6.7",
          "aucun désaccord : le HE a fini avant, cette méthode ne peut pas montrer R1")
def reset_hp_jlink(b: Banc):
    lignes, texte = _resets_hp(b, 4, arret_hp_ms=100)
    ok = any(l["he_en_service"] for l in lignes) and not any(l["desaccord"] for l in lignes)
    return ok, texte, {"essais": lignes}


@scenario("Essai proposé pour la carte : HE gelé pendant qu'il classe, HP redémarré, HE relancé ; HE de la v6.7",
          "défaut attendu à chaque essai", toleres=FANTOME)
def reset_hp_he_gele(b: Banc):
    lignes, texte = _resets_hp(b, 4, geler_he=True)
    return all(l["he_en_service"] and l["desaccord"] for l in lignes), texte, {"essais": lignes}


@scenario("Même essai, HE avec -DDUAL_HE_RESYNC=ON", "aucun désaccord, toutes les espèces de retour", he="he_resync")
def reset_hp_he_gele_resync(b: Banc):
    lignes, texte = _resets_hp(b, 4, geler_he=True)
    ok = all(l["he_en_service"] and not l["desaccord"] and not l["absentes"] for l in lignes)
    return ok, texte, {"essais": lignes}


@scenario("Inférence du détecteur en échec (état Défaut, code 9)", "reset du HP après 2 s, espèces de retour")
def defaut_inference(b: Banc):
    reprises = []
    b.regler("hp", animaux=3)
    for i in range(b.fois):
        b.avancer(500)
        b.regler("hp", npu_echec=1)
        b.attendre(lambda: b.dual("hp_faults") > i, 500)
        b.regler("hp", npu_echec=0)
        code = b.dual("hp_fault_code")
        arret = b.attendre(lambda: b.resets_defaut > i, 3000)
        retour = b.espece_suivante()
        reprises.append((code, arret, retour))
    ok = all(c == 9 and a is not None and v is not None for c, a, v in reprises) and b.dual("hp_faults") == b.fois
    texte = " ; ".join(f"code {c}, reset après {a} ms, espèces de retour {v} ms plus tard" for c, a, v in reprises)
    return ok, texte, {"reprises": reprises}


@scenario("Caméra muette 2 s, HP de la v6.7 (réserve de la piste 38)", "défaut attendu : le HP attend sans limite")
def camera_muette(b: Banc):
    b.avancer(500)
    b.regler("hp", camera_muette=1)
    b.avancer(400)
    avant = b.lire("hp")["tours"]
    b.avancer(1600)
    pendant = b.lire("hp")["tours"] - avant
    fautes = b.dual("hp_faults")
    b.regler("hp", camera_muette=0)
    retour = b.espece_suivante()
    return pendant == 0 and fautes == 0 and retour is not None, \
        f"{pendant} tour et {fautes} faute en 1,6 s de silence ; le HP ne repart que si la caméra repart", \
        {"retour_ms": retour}


@scenario("Caméra muette, HP avec -DDUAL_CAMERA_DELAI_MS=500",
          "état Défaut (code 8), puis reprise quand la caméra revient", hp="hp_delai")
def camera_muette_delai(b: Banc):
    b.regler("hp", animaux=3)
    b.avancer(400)
    b.regler("hp", camera_muette=1)   # trou de 300 ms : ne doit pas déclencher l'état Défaut
    b.avancer(300)
    b.regler("hp", camera_muette=0)
    b.avancer(400)
    fautes_trou = b.dual("hp_faults")
    b.regler("hp", camera_muette=1)
    delai = b.attendre(lambda: b.dual("hp_faults") > fautes_trou, 3000)
    code = b.dual("hp_fault_code")
    arret = b.attendre(lambda: b.resets_defaut > 0, 3000)
    b.regler("hp", camera_muette=0)
    retour = b.espece_suivante()
    return fautes_trou == 0 and code == 8 and None not in (delai, arret, retour), \
        f"silence de 300 ms : {fautes_trou} faute ; silence durable : code {code} après {delai} ms, " \
        f"reset {arret} ms plus tard, espèces {retour} ms après", \
        {"delai_ms": delai, "arret_ms": arret, "retour_ms": retour}


def _chaos(b: Banc):
    """Pannes au hasard, puis retour au calme : les espèces doivent revenir."""
    b.regler("hp", npu_ms_min=30, npu_ms_max=140, animaux=HASARD)
    b.regler("he", npu_ms_min=2, npu_ms_max=16)
    b.avancer(500)
    journal: dict[str, int] = {}
    while b.ms < 3500 * b.fois:
        panne = b.alea.choice(["reset_he", "reset_hp", "he_arrete", "camera_muette", "detecteur", "classifieur",
                               "crochet", "capture", "he_lent"])
        journal[panne] = journal.get(panne, 0) + 1
        duree = b.alea.randrange(20, 600, 10)
        reglage = {"camera_muette": ("hp", "camera_muette", 1), "detecteur": ("hp", "npu_echec", 3),
                   "classifieur": ("he", "npu_echec", 2), "crochet": ("hp", "sans_crochet", 2),
                   "capture": ("hp", "camera_echec", 2), "he_lent": ("he", "npu_ms_max", 60)}.get(panne)
        if panne.startswith("reset"):
            b.reset(panne[-2:])
        elif panne == "he_arrete":
            b.geler("he", True)
        else:
            b.regler(reglage[0], **{reglage[1]: reglage[2]})
        b.avancer(duree)
        if panne == "he_arrete":
            b.geler("he", False)
        elif reglage:
            b.regler(reglage[0], **{reglage[1]: 16 if panne == "he_lent" else 0})
        b.avancer(b.alea.randrange(10, 250, 10))
    b.avancer(300)
    retour = b.espece_suivante(4000)   # jusqu'à 2 s d'un état Défaut en cours, puis la reprise
    r = b.lire("hp")
    return retour is not None, \
        f"{sum(journal.values())} pannes ; {compte(b)} ; à la fin, espèces de retour en {retour} ms", \
        {**r, "pannes": journal, "retour_ms": retour}


for _g in range(11, 17):
    def _f(b, g=_g): return _chaos(b)
    _f.__name__ = f"chaos_{_g}"
    scenario(f"Pannes au hasard, images avec les deux options (graine {_g})",
             "aucune espèce fausse, puis retour à la normale", hp="hp_delai", he="he_resync", graine=_g)(_f)


# ---------------------------------------------------------------- lancement

def jouer(nom: str, fois: int, ecran: Path | None) -> dict:
    from e7twin.sim import Session
    sc, debut = SCENARIOS[nom], time.time()
    res = {"scenario": nom, "titre": sc["titre"], "attendu": sc["attendu"], "images": sc["images"],
           "graine": sc["graine"]}
    dossier = None
    try:
        with Session(advance_immediately=True) as session:
            dossier = session._workdir
            b = Banc(session, sc["images"], sc["graine"], fois)
            ok, obtenu, mesures = sc["fonction"](b)
            ecarts = b.ecarts()
            if ecran and nom == "nominal":
                b.ecran(ecran)
            res |= {"conforme": ok and not set(ecarts) - set(sc["toleres"]), "obtenu": obtenu, "ecarts": ecarts,
                    "mesures": mesures, "virtuel_s": b.ms / 1000}
    except Exception as e:   # une machine qui casse ne doit pas arrêter les autres
        res |= {"conforme": False, "obtenu": f"{type(e).__name__} : {e}", "ecarts": {}, "mesures": {}, "virtuel_s": 0}
    if dossier and dossier.is_dir():
        shutil.rmtree(dossier, ignore_errors=True)   # copies des images et journal de cette session
    res["duree_s"] = round(time.time() - debut, 1)
    print(f"{'conforme' if res['conforme'] else 'ÉCART   '} {nom:<23} {res['obtenu']}" +
          (f" | écarts : {res['ecarts']}" if res["ecarts"] else ""), flush=True)
    return res


def isoler_sessions() -> None:
    """Sessions ouvertes en même temps : ne jamais rendre deux fois le même port, ne pas purger les journaux à deux."""
    from e7twin import sim
    libre, journal, pris, verrou = sim._free_port, sim._new_journal, set(), threading.Lock()

    def port() -> int:
        with verrou:
            while (p := libre()) in pris:
                pass
            pris.add(p)
            return p

    def nouveau_journal(*args, **options):
        with verrou:
            return journal(*args, **options)
    sim._free_port, sim._new_journal = port, nouveau_journal


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scenario", nargs="+", metavar="NOM", help="scénarios à jouer (défaut : tous)")
    ap.add_argument("--long", action="store_true", help="trois fois plus d'essais, sept scénarios de plus")
    ap.add_argument("--liste", action="store_true", help="afficher les scénarios")
    ap.add_argument("--sans-construire", action="store_true", help="reprendre les images déjà construites")
    ap.add_argument("--paralleles", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)),
                    help="machines simulées à la fois")
    ap.add_argument("--simulateur", type=Path, default=externe("E7-simu"))
    ap.add_argument("--sdk", type=Path, default=externe("organisateur/alif_aidge_sdk"),
                    help="SDK du porteur (runtime/)")
    ap.add_argument("--cmsis", type=Path,
                    default=externe("alif_ml-embedded-evaluation-kit") / "dependencies" / "cmsis-6")
    ap.add_argument("--json", type=Path, help="résultats détaillés")
    ap.add_argument("--ecran", type=Path, help="PNG de l'écran simulé à la fin du scénario nominal")
    a = ap.parse_args()
    noms = a.scenario or [n for n in SCENARIOS if a.long or n not in SEULEMENT_LONG]
    if inconnus := [n for n in noms if n not in SCENARIOS]:
        ap.error(f"scénario inconnu : {', '.join(inconnus)} (voir --liste)")
    if a.liste:
        for nom in noms:
            print(f"{nom:<23} {SCENARIOS[nom]['titre']} -> {SCENARIOS[nom]['attendu']}")
        return 0
    venv = a.simulateur.resolve() / ".venv"
    if not (venv.exists() and os.path.samefile(sys.prefix, venv)):   # samefile : .venv peut être un lien symbolique
        python = next((p for p in (venv / "bin" / "python", venv / "Scripts" / "python.exe") if p.exists()), None)
        if python is None:
            sys.exit(f"Simulateur absent : {a.simulateur} (option --simulateur)")
        return subprocess.call([str(python), *sys.argv])
    sys.path.insert(0, str(a.simulateur.resolve()))
    debut = time.time()
    if not a.sans_construire:
        images = sorted({i for n in noms for i in SCENARIOS[n]["images"].values()} | {"hp"})
        construire(images, a.sdk.resolve(), a.cmsis.resolve())
    isoler_sessions()
    print("SIMULÉ : logique et concurrence seulement, aucun temps n'est celui de la carte", flush=True)
    with ThreadPoolExecutor(a.paralleles) as pool:
        resultats = list(pool.map(lambda n: jouer(n, 3 if a.long else 1, a.ecran), noms))
    bons = sum(r["conforme"] for r in resultats)
    print(f"{bons}/{len(resultats)} scénarios conformes en {time.time() - debut:.0f} s")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(resultats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if bons == len(resultats) else 1


if __name__ == "__main__":
    sys.exit(main())
