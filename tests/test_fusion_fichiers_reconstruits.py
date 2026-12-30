"""Deux passages du pipeline qui se croisent ne mélangent jamais les fichiers d'équipes (30/12/2026 : Angers et APOEL mêlés)."""
import json
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def _doc(noms):
    return json.dumps({"equipes": [{"cle": n, "matchs": [{"date": f"2026-10-{i:02d}", "buts": 1} for i in range(1, 9)]} for n in noms]}, indent=1)


def _croise(d, chemin, attributs):
    """main avance (passage A) pendant qu'un passage B part de l'ancienne base ; B est publié comme le fait pipeline.yml."""
    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, capture_output=True, text=True, check=True).stdout

    def ecrire(noms, message):
        (d / chemin).parent.mkdir(parents=True, exist_ok=True)
        (d / chemin).write_text(_doc(noms), encoding="utf-8")
        git("add", "-A"); git("commit", "-qm", message)
    d.mkdir()
    git("init", "-q", "-b", "main")
    if attributs:
        (d / ".gitattributes").write_text((RACINE / ".gitattributes").read_text(encoding="utf-8"), encoding="utf-8")
    ecrire(["a", "m", "z"], "base")
    git("checkout", "-qb", "b")
    B = ["a", "b", "c", "m", "z"]
    ecrire(B, "passage B")
    git("checkout", "-q", "main")
    ecrire(["a", "c", "m", "n", "z"], "passage A")
    git("checkout", "-q", "b")
    git("rebase", "-q", "-X", "theirs", "main")
    return (d / chemin).read_text(encoding="utf-8") == _doc(B)


@pytest.mark.parametrize("chemin", ["data/assemblage/equipes.json", "data/correspondances/equipes.json"])
def test_le_fichier_du_dernier_passage_est_pris_entier(tmp_path, chemin):
    assert _croise(tmp_path / "avec", chemin, True)
    assert not _croise(tmp_path / "sans", chemin, False)            # la panne existe bien sans la protection


def test_seuls_les_fichiers_reconstruits_sont_proteges():
    f = ["data/assemblage/equipes.json", "data/correspondances/equipes.json", "data/elites/journal.jsonl", "journal.json", "calculs.py"]
    s = subprocess.run(["git", "check-attr", "merge", "--", *f], cwd=RACINE, capture_output=True, text=True, check=True).stdout.splitlines()
    assert [l.rsplit(": ", 1)[1] for l in s] == ["unset", "unset", "unspecified", "unspecified", "unspecified"]
