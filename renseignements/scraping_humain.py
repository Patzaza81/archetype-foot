"""Recherche web multi-sources, match par match, indépendante des moteurs ARCHETYPE.

Le collecteur interroge un moteur de recherche public, ouvre les pages trouvées, conserve
des extraits vérifiables et classe les éléments par thème. Il ne transforme jamais une
absence de résultat en absence de blessure et ne modifie aucun pronostic moteur.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, quote_plus, urlparse

import requests
from bs4 import BeautifulSoup

PAGE = Path("data/verif_pronostics/page_verif.json")
SORTIE = Path("data/renseignements/scraping_humain.json")
REGISTRE = Path("data/renseignements/scraping_humain")
BASE_RECHERCHE = "https://html.duckduckgo.com/html/?q="
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
           "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8,es;q=0.7,it;q=0.6"}
MAX_PAGES_MATCH = 8
PAUSE = 1.2

THEMES = {
    "absences": '("injury" OR injured OR "out of" OR suspended OR suspension OR blessé OR blessure OR suspendu OR indisponible)',
    "classement_enjeux": '(standings OR table OR classement OR points OR relegation OR promotion OR title race OR qualification)',
    "forme_style": '("last matches" OR form OR results OR "home record" OR "away record" OR tactics OR formation OR pressing)',
    "confrontations": '("head to head" OR H2H OR "previous meetings" OR confrontations)',
    "buts_mitemps_cartons": '("half time" OR "first half" OR "second half" OR cards OR bookings OR yellow cards OR goals)',
}
MOTS_THEME = {
    "absences": ("injur", "injured", "injury", "suspend", "unavailable", "doubtful", "bless", "forfait", "absent", "lesion"),
    "classement_enjeux": ("standings", "table", "points", "ranking", "classement", "relegation", "promotion", "qualification", "title"),
    "forme_style": ("form", "forme", "last matches", "results", "résultats", "tactic", "tactique", "formation", "pressing", "home record", "away record"),
    "confrontations": ("head to head", "h2h", "previous meetings", "confrontation"),
    "buts_mitemps_cartons": ("half time", "first half", "second half", "mi-temps", "mi temps", "cards", "bookings", "yellow cards", "cartons", "buts", "goals"),
}
OFFICIELS = (".gov", "uefa.com", "fifa.com", "premierleague.com", "laliga.com", "bundesliga.com",
             "legaseriea.it", "ligue1.com", "thefa.com", "fifa.com")
PRESSE_RECONNUE = ("reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "espn.com", "skysports.com",
                   "theguardian.com", "lequipe.fr", "francefootball.fr", "marca.com", "as.com", "kicker.de",
                   "gazzetta.it", "theathletic.com", "goal.com", "getfootballnews", "soccerway.com",
                   "worldfootball.net", "transfermarkt.com")


def normaliser(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or ""))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split())


def _domaine(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def niveau_source(url: str) -> str:
    d = _domaine(url)
    if any(d == x or d.endswith("." + x) or d.endswith(x) for x in OFFICIELS):
        return "officielle"
    if any(x in d for x in PRESSE_RECONNUE):
        return "presse_reconnue"
    return "a_recouper"


def _url_resultat(href: str) -> str:
    p = urlparse(href)
    if "duckduckgo.com" in (p.hostname or ""):
        cible = parse_qs(p.query).get("uddg", [])
        if cible:
            return cible[0]
    return href


def analyser_resultats_recherche(html: str) -> list[dict]:
    soup = BeautifulSoup(html or "", "html.parser")
    resultats, vus = [], set()
    for a in soup.select("a.result__a, a[data-testid='result-title-a']"):
        url = _url_resultat(a.get("href", ""))
        if not url.startswith("http") or _domaine(url) in ("duckduckgo.com", "html.duckduckgo.com") or url in vus:
            continue
        bloc = a.find_parent(class_=re.compile("result")) or a.parent
        snip = bloc.select_one(".result__snippet, [data-result='snippet']")
        resultats.append({"titre": a.get_text(" ", strip=True), "url": url,
                          "extrait_recherche": snip.get_text(" ", strip=True) if snip else ""})
        vus.add(url)
    return resultats


def extraire_page(html: str, url: str) -> dict:
    soup = BeautifulSoup(html or "", "html.parser")
    titre = soup.title.get_text(" ", strip=True) if soup.title else ""
    date_pub = None
    for sel, attr in (("meta[property='article:published_time']", "content"),
                      ("meta[name='date']", "content"), ("time[datetime]", "datetime")):
        el = soup.select_one(sel)
        if el and el.get(attr):
            date_pub = el.get(attr)
            break
    for el in soup.select("script,style,nav,footer,header,aside,noscript,form"):
        el.decompose()
    corps = soup.select_one("article") or soup.select_one("main") or soup.body or soup
    texte = " ".join(corps.stripped_strings)
    texte = re.sub(r"\s+", " ", texte).strip()
    return {"titre_page": titre, "date_publication": date_pub, "texte": texte[:50000], "url_finale": url}


def _avant_coup_d_envoi(date_pub: str | None, coup: str | None, consulte: str) -> bool:
    """Anti-fuite : date absente ou seulement égale au jour du match = pas de preuve pré-match."""
    if not date_pub or not coup:
        return False
    try:
        publication = dt.datetime.fromisoformat(date_pub.replace("Z", "+00:00"))
        kickoff = dt.datetime.fromisoformat(coup.replace("Z", "+00:00"))
        lecture = dt.datetime.fromisoformat(consulte.replace("Z", "+00:00"))
        if publication.tzinfo is None:
            return publication.date() < kickoff.date() and publication.date() <= lecture.date()
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=dt.timezone.utc)
        return publication <= kickoff and publication <= lecture
    except (TypeError, ValueError):
        return False


def _extrait(texte: str, mots: tuple[str, ...], max_chars: int = 360) -> str | None:
    bas = texte.lower()
    positions = [bas.find(m) for m in mots if m and bas.find(m) >= 0]
    if not positions:
        return None
    pos = min(positions)
    debut = max(0, pos - 150)
    fin = min(len(texte), pos + max_chars - 150)
    return texte[debut:fin].strip()


def _marches_categories(match: dict) -> list[dict]:
    c = match.get("categories") or []
    if isinstance(c, dict):
        c = c.get("paris") or []
    if isinstance(c, dict):
        c = [p for v in c.values() for p in (v if isinstance(v, list) else [])]
    return [p for p in c if isinstance(p, dict) and p.get("marche") and p.get("libelle")]


def _requete(match: dict, theme: str) -> str:
    dom, ext = match["domicile"], match["exterieur"]
    comp = match.get("competition") or ""
    return f'"{dom}" "{ext}" {comp} football {THEMES[theme]}'


class Scraper:
    def __init__(self, session: Any = None, pause: Callable[[float], None] = time.sleep,
                 maintenant: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc)):
        self.http = session or requests.Session()
        self.pause, self.maintenant = pause, maintenant

    def get(self, url: str) -> str | None:
        try:
            r = self.http.get(url, headers=HEADERS, timeout=18)
            if r.status_code != 200:
                return None
            return r.text
        except requests.RequestException:
            return None

    def rechercher(self, requete: str) -> list[dict]:
        html = self.get(BASE_RECHERCHE + quote_plus(requete))
        if not html:
            return []
        return analyser_resultats_recherche(html)

    def match(self, m: dict) -> dict:
        consulte = self.maintenant().astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
        preuves, erreurs, urls_vues = [], [], set()
        for theme in THEMES:
            requete = _requete(m, theme)
            resultats = self.rechercher(requete)
            if not resultats:
                erreurs.append({"theme": theme, "raison": "recherche indisponible ou aucun résultat"})
                continue
            pages_lues = 0
            for r in resultats:
                if r["url"] in urls_vues or pages_lues >= 2 or len(urls_vues) >= MAX_PAGES_MATCH:
                    continue
                urls_vues.add(r["url"])
                self.pause(PAUSE)
                html = self.get(r["url"])
                pages_lues += 1
                if not html:
                    erreurs.append({"theme": theme, "url": r["url"], "raison": "page source inaccessible"})
                    continue
                page = extraire_page(html, r["url"])
                txt = normaliser(page["texte"])
                noms = [normaliser(m["domicile"]), normaliser(m["exterieur"])]
                # Une page doit nommer au moins une équipe et contenir un indice lié au thème.
                equipe_presente = any(n and (n in txt or any(w in txt for w in n.split() if len(w) >= 5)) for n in noms)
                extrait = _extrait(page["texte"], MOTS_THEME[theme])
                if not equipe_presente or not extrait:
                    continue
                avant_match = _avant_coup_d_envoi(page["date_publication"], m.get("coup_d_envoi_utc"), consulte)
                preuves.append({
                    "theme": theme, "titre": page["titre_page"] or r["titre"], "url": page["url_finale"],
                    "domaine": _domaine(page["url_finale"]), "niveau_source": niveau_source(page["url_finale"]),
                    "date_publication": page["date_publication"], "consulte_le": consulte,
                    "extrait": extrait, "extrait_recherche": r["extrait_recherche"],
                    "equipe_identifiee": True, "motif_theme": True,
                    "preuve_pre_match": avant_match,
                    "limite_temporelle": None if avant_match else "date absente, non précise ou postérieure au coup d'envoi",
                })
            if len(urls_vues) >= MAX_PAGES_MATCH:
                break
            self.pause(PAUSE)
        preuves_pre_match = [p for p in preuves if p["preuve_pre_match"]]
        domaines_fiables = {p["domaine"] for p in preuves_pre_match if p["niveau_source"] in ("officielle", "presse_reconnue")}
        themes_couverts = sorted({p["theme"] for p in preuves_pre_match})
        return {
            "match_id": m["match_id"], "date": m.get("date"), "coup_d_envoi_utc": m.get("coup_d_envoi_utc"),
            "competition": m.get("competition"), "domicile": m["domicile"], "exterieur": m["exterieur"],
            "consulte_le": consulte, "themes_recherches": list(THEMES), "themes_documentes": themes_couverts,
            "preuves": preuves, "erreurs_collecte": erreurs,
            "couverture": {"pages_lues": len(urls_vues), "preuves_brutes": len(preuves),
                           "preuves_pre_match": len(preuves_pre_match),
                           "sources_fiables_distinctes": len(domaines_fiables), "themes_documentes": len(themes_couverts)},
            "marches_categories": _marches_categories(m),
            "moteurs_modifies": False,
        }


def construire(page: dict, existant: dict | None = None, max_matchs: int | None = None) -> list[dict]:
    deja = {x.get("match_id"): x for x in (existant or {}).get("matchs", [])}
    futurs = [m for m in page.get("matchs", []) if m.get("statut") == "a_venir" and m.get("match_id")]
    futurs.sort(key=lambda x: (x.get("coup_d_envoi_utc") or "", str(x.get("match_id"))))
    manquants = [m for m in futurs if str(m["match_id"]) not in deja]
    return manquants[:max_matchs] if max_matchs else manquants


def _charger(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--max", type=int, default=8, help="nombre de nouveaux matchs traités pendant ce passage")
    ap.add_argument("--rejouer", action="store_true", help="recherche à nouveau tous les matchs à venir")
    a = ap.parse_args(argv)
    page = _charger(PAGE)
    if not page:
        raise SystemExit("page_verif.json absent ou illisible")
    ancien = {} if a.rejouer else _charger(SORTIE)
    selection = construire(page, ancien, a.max)
    scraper = Scraper()
    faits = list(ancien.get("matchs", [])) if not a.rejouer else []
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    REGISTRE.mkdir(parents=True, exist_ok=True)
    if not SORTIE.exists():
        SORTIE.write_text(json.dumps({"genere_le": scraper.maintenant().isoformat(),
                                      "moteurs_modifies": False, "matchs": []}, ensure_ascii=False), encoding="utf-8")
    for i, m in enumerate(selection, 1):
        print(f"[scraping-humain] {i}/{len(selection)} {m.get('domicile')} - {m.get('exterieur')}")
        rapport = scraper.match(m)
        faits = [x for x in faits if x.get("match_id") != rapport["match_id"]] + [rapport]
        SORTIE.parent.mkdir(parents=True, exist_ok=True)
        tmp = SORTIE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"genere_le": scraper.maintenant().isoformat(), "moteurs_modifies": False,
                                   "methode": "recherche web publique + lecture des pages sources",
                                   "matchs": faits}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(SORTIE)
        REGISTRE.mkdir(parents=True, exist_ok=True)
        with (REGISTRE / f"{rapport['date'] or 'sans-date'}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rapport, ensure_ascii=False) + "\n")
    print(f"[scraping-humain] nouveaux matchs traités : {len(selection)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
