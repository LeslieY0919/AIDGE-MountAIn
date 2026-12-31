"""Verrou de la carte partagée et racine partagée des worktrees (sans carte ni modèle)."""

from __future__ import annotations

import json
import os
import socket
import time
from pathlib import Path

import pytest

from mountain import carte, paths


@pytest.fixture
def dossier(tmp_path, monkeypatch):
    d = tmp_path / "carte"
    monkeypatch.setattr(carte, "DOSSIER", d)
    monkeypatch.setattr(carte, "VERROU", d / "verrou.json")
    monkeypatch.setattr(carte, "ETAT", d / "etat.json")
    monkeypatch.setattr(carte, "JOURNAL", d / "journal.log")
    monkeypatch.delenv(carte.JETON_ENV, raising=False)
    return d


def test_verrou_pris_puis_rendu(dossier):
    with carte.verrou("essai", qui="agent-a") as v:
        assert carte.lire_verrou()["qui"] == "agent-a"
        assert os.environ[carte.JETON_ENV] == v["jeton"]
    assert carte.lire_verrou() is None
    assert carte.JETON_ENV not in os.environ


def test_verrou_reentrant_pour_les_enfants(dossier):
    with carte.verrou("parent", qui="agent-a") as v:
        with carte.verrou("enfant", qui="agent-b", attente=0) as w:  # même jeton : rien n'est pris
            assert w["jeton"] == v["jeton"]
        assert carte.lire_verrou()["qui"] == "agent-a"  # l'enfant n'a pas rendu le verrou du parent
    assert carte.lire_verrou() is None


def test_carte_occupee(dossier):
    dossier.mkdir()
    occupant = {"qui": "agent-x", "quoi": "rejeu", "pid": os.getpid(), "hote": socket.gethostname(),
                "depuis": time.time(), "jeton": "autre"}
    carte.VERROU.write_text(json.dumps(occupant), encoding="utf-8")
    with pytest.raises(carte.CarteOccupee, match="agent-x"):
        with carte.verrou("moi", attente=0):
            pass
    assert carte.lire_verrou()["qui"] == "agent-x"


def test_verrou_orphelin_repris(dossier):
    dossier.mkdir()
    mort = {"qui": "agent-mort", "quoi": "flash", "pid": 2**22 + 12345, "hote": socket.gethostname(),
            "depuis": time.time() - 600, "jeton": "vieux"}
    carte.VERROU.write_text(json.dumps(mort), encoding="utf-8")
    with carte.verrou("moi", qui="agent-b", attente=5):
        assert carte.lire_verrou()["qui"] == "agent-b"
    assert "détenteur mort" in carte.JOURNAL.read_text(encoding="utf-8")


def test_pid_vivant():
    assert carte._pid_vivant(os.getpid())
    assert not carte._pid_vivant(2**22 + 12345)


def test_racine_partagee_d_un_worktree(tmp_path):
    principal = tmp_path / "depot"
    (principal / ".git" / "worktrees" / "02-bi-coeur").mkdir(parents=True)
    wt = tmp_path / "depot.agents" / "02-bi-coeur"
    wt.mkdir(parents=True)
    (wt / ".git").write_text(f"gitdir: {principal / '.git' / 'worktrees' / '02-bi-coeur'}\n", encoding="utf-8")
    assert paths._find_shared_root(wt) == principal
    assert paths._find_shared_root(principal) == principal


def test_racine_partagee_du_depot():
    # Dans le dépôt principal (ou si MOUNTAIN_SHARED_ROOT pointe dessus), modèles et exports sont sous la racine.
    assert paths.MODELS == paths.SHARED_ROOT / "models"
    assert paths.CONFIGS == paths.ROOT / "configs"
    assert Path(paths.SAMPLES).is_relative_to(paths.ROOT)
