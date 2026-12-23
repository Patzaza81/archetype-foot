"""Les équipes sont assemblées après le pré-calcul et avant l'archive et les moteurs (23/12/2026 : matchs à J+3 ignorés un jour)."""
import os

W = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "pipeline.yml"), encoding="utf-8").read()


def test_ordre_pre_calcul_assemblage_archive_moteurs():
    i = W.index("python assemblage_equipes.py")
    assert W.index("run: python precalcul.py") < i < W.index("run: python enregistre_scores_historique.py")
    for m in ("moteur_elites.suivi", "moteur_sigma.suivi", "pat_selection.suivi", "moteur_trident.suivi"):
        assert i < W.index(f"run: python -m {m} pipeline"), m


def test_contrat_rompu_garde_la_version_precedente():
    bloc = W[W.index("python assemblage_equipes.py"):W.index("run: python enregistre_scores_historique.py")]
    assert "contrat_moteur.py --verifier" in bloc and "on conserve la version précédente" in bloc and "git checkout -- " in bloc
