"""Tests du prototype hors ligne (stockage sur disque). Hors de tests/ : ne peut pas bloquer le pipeline. python -m pytest stockage_r2"""
import os
import re

import pytest

import stockage_r2.archetype_donnees as ad

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ecrit(base, chemin, octets):
    p = os.path.join(base, *chemin.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(octets)


def lit(base, chemin):
    return open(os.path.join(base, *chemin.split("/")), "rb").read()


@pytest.fixture
def env(tmp_path):
    s = ad.StockageDossier(str(tmp_path / "r2"))
    a = str(tmp_path / "passage_a")
    ecrit(a, "precalcul.json", b'{"genere_le": "1"}\n')
    ecrit(a, "data/sigma/journal.jsonl", b'{"m": 1}\n')
    ecrit(a, "data/archive_test/2026-12-14.json.gz", bytes(range(256)) * 10)
    chemins = ["precalcul.json", "data/sigma/journal.jsonl", "data/archive_test/2026-12-14.json.gz"]
    ad.publier(s, a, chemins, "pipeline#1")
    return s, a, chemins, tmp_path


def test_materialise_aux_chemins_actuels_octet_pour_octet(env):
    s, a, chemins, tmp = env
    b = str(tmp / "passage_b")
    r = ad.materialiser(s, b, cache=str(tmp / "cache"))
    assert sorted(r["stockage"]) == sorted(chemins)
    for c in chemins:
        assert lit(b, c) == lit(a, c)
    assert ad.verifier(s) == []
    # deuxième fois : tout est déjà là, rien n'est relu
    assert sorted(ad.materialiser(s, b, cache=str(tmp / "cache"))["deja_la"]) == sorted(chemins)


def test_versions_et_catalogue_parent(env):
    s, a, chemins, tmp = env
    v1, _ = ad.lire_courant(s)
    ecrit(a, "precalcul.json", b'{"genere_le": "2"}\n')
    v2 = ad.publier(s, a, chemins, "pipeline#2")
    assert v2.parent == v1.version and v2.entrees["precalcul.json"].version == 2
    assert v2.entrees["data/sigma/journal.jsonl"].version == 1
    assert ad.publier(s, a, chemins, "pipeline#3") is None    # rien de changé = rien de publié
    # l'ancienne version reste lisible (objet immuable)
    assert s.lire(ad.cle_objet(v1.entrees["precalcul.json"].sha256)) == b'{"genere_le": "1"}\n'


def test_objet_jamais_ecrase(env):
    s, *_ = env
    cle = ad.cle_objet("ab" * 32)
    s.ecrire_si_absent(cle, b"un")
    assert s.ecrire_si_absent(cle, b"un") is False
    with pytest.raises(ad.Conflit):
        s.ecrire_si_absent(cle, b"autre")


def test_deux_passages_concurrents_pas_d_ecrasement_silencieux(env):
    s, a, chemins, tmp = env
    b = str(tmp / "passage_b")
    ad.materialiser(s, b)
    lu_par_b = s.version(ad.POINTEUR)
    ecrit(a, "data/sigma/journal.jsonl", b'{"m": 1}\n{"m": 2}\n')
    ad.publier(s, a, chemins, "pipeline#2")
    # b a lu l'ancien pointeur : sa mise à jour conditionnelle est refusée
    with pytest.raises(ad.Conflit):
        s.ecrire_si_version(ad.POINTEUR, b'{"catalogue": "x"}', lu_par_b)
    # publier() relit le pointeur : b republie par-dessus le catalogue de a, sans perdre la ligne de a
    ecrit(b, "precalcul.json", b'{"genere_le": "b"}\n')
    cat = ad.publier(s, b, ["precalcul.json"], "journal#7")
    assert cat.entrees["data/sigma/journal.jsonl"].sha256 == ad.sha256(b'{"m": 1}\n{"m": 2}\n')


def test_meme_fichier_change_par_deux_passages_conflit(env):
    s, a, chemins, tmp = env
    b = str(tmp / "passage_b")
    ad.materialiser(s, b)
    base_b, _ = ad.lire_courant(s)
    ecrit(a, "precalcul.json", b'{"genere_le": "a2"}\n')
    ad.publier(s, a, chemins, "pipeline#2")
    ecrit(b, "precalcul.json", b'{"genere_le": "b"}\n')
    with pytest.raises(ad.Conflit):
        ad.publier(s, b, ["precalcul.json"], "journal#7", base=base_b)
    assert ad.lire_courant(s)[0].entrees["precalcul.json"].sha256 == ad.sha256(b'{"genere_le": "a2"}\n')
    # un fichier que l'autre passage n'a pas touché se publie normalement
    ecrit(b, "data/sigma/journal.jsonl", b'{"m": 1}\n{"m": "b"}\n')
    assert ad.publier(s, b, ["data/sigma/journal.jsonl"], "journal#7", base=base_b) is not None


def test_fichier_immuable_refuse_une_nouvelle_version(tmp_path):
    s = ad.StockageDossier(str(tmp_path / "r2"))
    a = str(tmp_path / "a")
    ecrit(a, "historique_pronostics/2026-11.json", b"[]")
    ad.publier(s, a, ["historique_pronostics/2026-11.json"], "p#1", immuables={"historique_pronostics/2026-11.json"})
    ecrit(a, "historique_pronostics/2026-11.json", b"[1]")
    with pytest.raises(ad.Conflit):
        ad.publier(s, a, ["historique_pronostics/2026-11.json"], "p#2")


def test_contenu_corrompu_refuse_et_fichier_local_intact(env):
    s, a, chemins, tmp = env
    b = str(tmp / "b")
    ecrit(b, "precalcul.json", b"ancien bon fichier")
    cat, _ = ad.lire_courant(s)
    p = os.path.join(s.racine, *ad.cle_objet(cat.entrees["precalcul.json"].sha256).split("/"))
    open(p, "wb").write(b"abime")
    with pytest.raises(ad.Corrompu):
        ad.materialiser(s, b, chemins=["precalcul.json"])
    assert lit(b, "precalcul.json") == b"ancien bon fichier"
    assert ad.verifier(s) == ["precalcul.json : SHA-256 faux"]


def test_stockage_en_panne_cache_puis_no_go(env):
    s, a, chemins, tmp = env
    cache = str(tmp / "cache")
    ad.materialiser(s, str(tmp / "b"), cache=cache)            # remplit le cache
    secours, _ = ad.lire_courant(s)
    s.panne = True
    c = str(tmp / "c")
    r = ad.materialiser(s, c, cache=cache, catalogue_secours=secours)
    assert r["source_catalogue"] == "secours" and sorted(r["cache"]) == sorted(chemins)
    assert all(lit(c, x) == lit(a, x) for x in chemins)
    # panne sans cache : NO GO, rien de partiel
    with pytest.raises(ad.PasDeDonnees):
        ad.materialiser(s, str(tmp / "d"), cache=str(tmp / "vide"), catalogue_secours=secours)
    with pytest.raises(ad.PasDeDonnees):
        ad.materialiser(s, str(tmp / "e"))
    # cache altéré : ignoré (SHA-256 vérifié), donc NO GO pendant la panne
    for racine, _, fichiers in os.walk(cache):
        for f in fichiers:
            open(os.path.join(racine, f), "wb").write(b"x")
    with pytest.raises(ad.PasDeDonnees):
        ad.materialiser(s, str(tmp / "f"), cache=cache, catalogue_secours=secours)


def test_chemin_exige_absent_du_catalogue_no_go(env):
    s, a, chemins, tmp = env
    with pytest.raises(ad.PasDeDonnees):
        ad.materialiser(s, str(tmp / "b"), chemins=["data/inconnu.json"])


def test_aucun_secret_dans_le_prototype():
    texte = open(os.path.join(RACINE, "stockage_r2", "archetype_donnees.py"), encoding="utf-8").read()
    assert not re.search(r"(?i)(secret|access_key|token)\s*=\s*['\"][^'\"]+", texte)
    assert "boto" not in texte and "http" not in texte.lower().replace("https://", "")
