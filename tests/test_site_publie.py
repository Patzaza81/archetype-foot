"""Ce qui est servi au public : seulement site/, sans code interne, sans nom de moteur, sans promesse de gain (30/12/2026)."""
import json
import re
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SITE = RACINE / "site"
TEXTES = [f for f in SITE.rglob("*") if f.suffix in {".html", ".js", ".css", ".json", ".svg"}]


def test_les_deux_hebergeurs_ne_servent_que_site():
    T = tomllib.loads((RACINE / "netlify.toml").read_text(encoding="utf-8"))
    assert T["build"]["publish"] == "site"
    W = json.loads(re.sub(r"^\s*//.*$", "", (RACINE / "wrangler.jsonc").read_text(encoding="utf-8"), flags=re.M))
    assert W["assets"]["directory"] == "./site"


def test_rien_d_interne_dans_site():
    assert {f.suffix for f in SITE.rglob("*") if f.is_file()} <= {".html", ".js", ".css", ".json", ".svg", ".woff2", ".txt", ""}
    assert {f.name for f in (SITE / "donnees").iterdir()} == {"pronostics.json", "resultats.json", "offre.json"}


def test_aucun_moteur_nomme_au_parieur():
    noms = re.compile(r"Sigma|Élites|Robustes|Trident|(?<!query)Selector|Best sélection|Verdict")
    assert not [f for f in ("index.html", "app.js") if noms.search((SITE / f).read_text(encoding="utf-8"))]
    # dans les données, « Sigma » peut être un club (Sigma Olomouc) : c'est la clé qui trahirait la source
    assert not [f.name for f in (SITE / "donnees").iterdir() if '"source' in f.read_text(encoding="utf-8")]


def test_aucune_promesse_de_gain():
    texte = " ".join((SITE / f).read_text(encoding="utf-8").lower() for f in ("index.html", "app.js"))
    assert not re.search(r"garanti|sans risque|gagnez|100 ?% (?:sûr|fiable)|devenez riche", texte)
    assert "un pari peut toujours perdre" in texte


def test_politique_de_contenu_respectee():
    for f in SITE.glob("*.html"):                       # aucun script ni style écrit dans la page : la politique du site les bloque
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"<script(?![^>]*\bsrc=)|<style|\sstyle=|\son\w+=", t), f.name
    for f in SITE.glob("*.js"):
        assert not re.search(r"\sstyle=\\?[\"']|\beval\(|new Function", f.read_text(encoding="utf-8")), f.name


def test_acces_et_reserve_coherents():
    P, O = (json.loads((SITE / "donnees" / f).read_text(encoding="utf-8")) for f in ("pronostics.json", "offre.json"))
    assert P["acces"] == O["acces"] and P["acces"] in ("ouvert", "abonnes")
    assert all("pari" not in p for p in P["paris"] if p.get("reserve"))
    assert P["acces"] == "abonnes" or not any(p.get("reserve") for p in P["paris"])
