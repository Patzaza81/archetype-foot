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


def test_la_source_d_un_pari_reste_interne():
    # le nom court du moteur est montré sur la plaque (Patrick, 01/01/2027) ; la source technique du journal n'est pas publiée
    assert not [f.name for f in (SITE / "donnees").iterdir() if '"source"' in f.read_text(encoding="utf-8")]


def test_chaque_moteur_du_menu_est_servi():
    js, servis = (SITE / "app.js").read_text(encoding="utf-8"), json.loads((RACINE / "netlify" / "atelier.json").read_text(encoding="utf-8"))
    liens = re.findall(r'^    \["([\w-]+\.html)", "', js, flags=re.M)
    assert len(liens) == 18 and all(("index.html" if l == "accueil.html" else l) in servis and (RACINE / ("index.html" if l == "accueil.html" else l)).is_file() for l in liens)


def test_affichage_des_equipes_identique_a_l_origine():
    """Patrick, 30/12/2026 : « utilise exactement l'ancienne présentation ». Les fonctions sont celles d'archetype_verif.js, au caractère près."""
    origine, copie = (RACINE / "archetype_verif.js").read_text(encoding="utf-8"), (SITE / "equipes.js").read_text(encoding="utf-8")
    bloc = lambda t, a, b: t[t.index(a):t.index(b)]
    for a, b in (("function tableau(m)", "const ONGLETS = "), ("function derniers(m)", "const MOIS = ")):
        assert bloc(origine, a, b) == bloc(copie, a, b)
    assert bloc(origine, "function blocRens(m)", "function carte(m, onglet)").replace("RENS[m.match_id]", "m.fotmob") in copie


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


def test_plaque_identique_aux_moteurs():
    """Patrick, 01/01/2027 : même configuration et même structure que dans les moteurs, donc mêmes classes que `pmCarte`."""
    js, moteur = (SITE / "app.js").read_text(encoding="utf-8"), (RACINE / "archetype_moteurs.js").read_text(encoding="utf-8")
    css = (SITE / "plaque.css").read_text(encoding="utf-8")
    for c in ("ax-carte", "ax-replie", "ax-match", "ax-ligne-match", "ax-equipe ax-dom", "ax-horaire", "ax-equipe ax-ext", "ax-match-bas", "ax-competition", "om-corps", "vf-cat-marches", "vf-cat-chip",
              "vf-cat-nom", "vf-cat-cote", "pt-cle", "pt-voir", "pt-detail", "ax-details", "ax-details-corps", "el-regle"):
        assert c in js and c in moteur and "." + c.split()[0] in css, c


def test_acces_et_reserve_coherents():
    P, O = (json.loads((SITE / "donnees" / f).read_text(encoding="utf-8")) for f in ("pronostics.json", "offre.json"))
    assert P["acces"] == O["acces"] and P["acces"] in ("ouvert", "abonnes")
    assert all("pari" not in p and "paris" not in p for p in P["paris"] if p.get("reserve"))
    assert P["acces"] == "abonnes" or not any(p.get("reserve") for p in P["paris"])
