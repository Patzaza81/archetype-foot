"""Vérification d'un fait : la citation de Gemini ne suffit pas, on relit la page soi-même.

Un fait est « verifie » seulement si TOUT est vrai :
1. la page citée est lisible ;
2. son domaine fait partie des sources que la recherche Google a réellement renvoyées à Gemini (ancrage) : une URL
   que Gemini n'a pas obtenue par la recherche est suspecte ;
3. la page nomme l'équipe ;
4. la page nomme le joueur (fait sur un joueur), ou au moins 8 titulaires (composition donnée avec ses joueurs) ;
5. la page contient l'extrait cité, ou un mot du type de fait (blessure, suspension, ...) ;
6. la date de publication, si elle est donnée, n'est pas postérieure à la consultation.
Sinon « non_verifie », avec les raisons. Un fait non vérifié n'est jamais transmissible.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Callable
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ENTETE = {"User-Agent": "Mozilla/5.0", "Accept-Language": "fr,en;q=0.8,es;q=0.6,it;q=0.6,de;q=0.6,pt;q=0.6"}

MOTS_GENERIQUES = {"club", "football", "futbol", "fussball", "calcio", "sport", "sports", "sporting", "athletic",
                   "atletico", "athletico", "real", "city", "united", "town", "deportivo", "union", "olympique",
                   "stade", "racing", "association", "sociedad", "esporte", "clube", "sportif", "royal", "county"}

# Racines (début de mot), texte normalisé sans accents, plusieurs langues.
MOTS_PAR_CATEGORIE = {
    "blessure": ["bless", "injur", "lesion", "lesao", "infortun", "verletz", "forfait", "absent", "ausfall", "baja",
                 "indisponib", "unavailable", "sidelined", "ruled out"],
    "suspension": ["suspen", "sospes", "squalif", "gesperrt", "sperre", "sancion", "expuls", "red card",
                   "carton rouge", "accumul"],
    "incertain": ["incertain", "doubt", "dubbio", "duda", "dudoso", "fraglich", "duvida", "incerto", "questionable",
                  "fitness"],
    "retour": ["retour", "return", "rientr", "regres", "rueckkehr", "ruckkehr", "comeback", "reprise", "disponible",
               "available", "recupera", "fit again", "back in"],
    "composition_officielle": ["composition", "lineup", "line up", "line-up", "onze", "starting", "formazione",
                               "alineacion", "aufstellung", "escalacao", "titular", "starting xi"],
    "entraineur": ["entraineur", "coach", "manager", "allenatore", "entrenador", "trainer", "tecnico", "licenci",
                   "sacked", "nomme", "appointed", "esonera", "destitu"],
    "contexte": [],
}
MOTS_PAR_CATEGORIE["composition_probable"] = MOTS_PAR_CATEGORIE["composition_officielle"] + ["probable", "likely",
                                                                                            "possible", "prevista"]
MIN_TITULAIRES = 8


def normaliser(texte: str) -> str:
    t = unicodedata.normalize("NFKD", str(texte or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _contient(page: str, terme: str) -> bool:
    terme = normaliser(terme)
    return bool(terme) and re.search(r"(?:^| )" + re.escape(terme), page) is not None


def domaine(url_ou_titre: str) -> str:
    hote = urlparse(url_ou_titre).hostname if "://" in url_ou_titre else url_ou_titre
    hote = (hote or "").lower().strip().strip(".")
    return hote[4:] if hote.startswith("www.") else hote


def domaine_ancre(url: str, sources: list[dict[str, str]]) -> bool:
    """Le titre d'une source d'ancrage Google est son nom de domaine (ex. « lequipe.fr ») ; l'uri est un lien de
    redirection Google. Le domaine de l'URL citée doit correspondre à l'un d'eux (sous-domaines acceptés)."""
    d = domaine(url)
    if not d:
        return False
    for s in sources:
        for cand in (domaine(s.get("titre") or ""), domaine(s.get("uri") or "")):
            if cand and "." in cand and (d == cand or d.endswith("." + cand) or cand.endswith("." + d)):
                return True
    return False


def equipe_nommee(page: str, nom_equipe: str) -> bool:
    mots = [m for m in normaliser(nom_equipe).split() if len(m) >= 4 and m not in MOTS_GENERIQUES]
    if not mots:
        return _contient(page, nom_equipe)
    return any(_contient(page, m) for m in mots)


def joueur_nomme(page: str, joueur: str) -> bool:
    mots = [m for m in normaliser(joueur).split() if len(m) >= 3]
    if not mots:
        return _contient(page, joueur)
    return _contient(page, mots[-1])          # le nom de famille (dernier mot) suffit, les prénoms varient


def extrait_present(page: str, extrait: str | None) -> str | None:
    """'exact', 'approche' (au moins 85 % des mots de 4 lettres et plus) ou None."""
    e = normaliser(extrait or "")
    if len(e) < 15:
        return None
    if e in page:
        return "exact"
    mots = {m for m in e.split() if len(m) >= 4}
    if len(mots) >= 4 and sum(1 for m in mots if _contient(page, m)) >= 0.85 * len(mots):
        return "approche"
    return None


def telecharger(url: str, delai: float = 20, taille_max: int = 3_000_000) -> tuple[str | None, str | None, str | None]:
    """(texte normalisé de la page, URL finale, erreur). Ne lève jamais."""
    try:
        with requests.get(url, headers=ENTETE, timeout=delai, allow_redirects=True, stream=True) as r:
            if r.status_code != 200:
                return None, r.url, f"HTTP {r.status_code}"
            brut = r.raw.read(taille_max, decode_content=True)
            encodage = r.encoding or r.apparent_encoding or "utf-8"
            html = brut.decode(encodage, errors="replace")
            final = r.url
    except (requests.RequestException, OSError, LookupError) as e:
        return None, None, f"page illisible : {type(e).__name__}"
    texte = BeautifulSoup(html, "html.parser").get_text(" ")
    return normaliser(texte), final, None


def verifier(fait: dict[str, Any], match: dict[str, Any], sources: list[dict[str, str]], consulte_le: str,
             lire_page: Callable[[str], tuple[str | None, str | None, str | None]] = telecharger) -> dict[str, Any]:
    raisons: list[str] = []
    url = fait["source_url"]
    if not domaine_ancre(url, sources):
        raisons.append("domaine absent des sources de la recherche Google")
    dp = fait.get("date_publication")
    if dp and dp > consulte_le[:10]:
        raisons.append("date de publication postérieure à la consultation")
    page, url_finale, erreur = lire_page(url)
    preuves: dict[str, Any] = {}
    if page is None:
        raisons.append(erreur or "page illisible")
    else:
        nom_eq = match["domicile"] if fait["equipe"] == "domicile" else match["exterieur"]
        if not equipe_nommee(page, nom_eq):
            raisons.append("équipe absente de la page")
        cat = fait["categorie"]
        joueurs = fait.get("joueurs") or []
        if fait.get("joueur"):
            if not joueur_nomme(page, fait["joueur"]):
                raisons.append("joueur absent de la page")
        elif cat in ("composition_officielle", "composition_probable") and joueurs:
            n = sum(1 for j in joueurs if joueur_nomme(page, j))
            preuves["titulaires_trouves"] = n
            if n < MIN_TITULAIRES:
                raisons.append(f"composition : {n} titulaires trouvés sur la page (minimum {MIN_TITULAIRES})")
        ex = extrait_present(page, fait.get("extrait"))
        mots = [m for m in MOTS_PAR_CATEGORIE.get(cat, []) if _contient(page, m)]
        preuves.update({"extrait": ex, "mots_trouves": mots[:5]})
        if ex is None and not mots:
            raisons.append("ni l'extrait cité ni un mot du type de fait sur la page")
    return {"resultat": "non_verifie" if raisons else "verifie", "raisons": raisons, "url_finale": url_finale,
            "preuves": preuves}
