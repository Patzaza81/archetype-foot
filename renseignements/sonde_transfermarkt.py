"""Sonde Transfermarkt — ESSAI EN LECTURE SEULE (décision de Patrick du 11/12/2026, docs/CLAUDE_DATA.md).

Pour quelques matchs à venir de l'onglet Catégories (page Analyse Verdict), cherche chaque club sur Transfermarkt,
lit sa page « blessures et suspensions » et en extrait les lignes du tableau. Tout est écrit dans un dossier de sortie
(pages brutes + `resume.json`) que le workflow garde en artefact : RIEN n'est écrit dans `data/`, rien n'alimente un
moteur. Sert à voir, sur de vraies pages, ce que Transfermarkt donne et si les clubs sont retrouvés.

    python -m renseignements.sonde_transfermarkt --matchs 4 --sortie sonde_tm

Petit volume : une recherche et une page par club, pause entre deux pages.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

BASE = "https://www.transfermarkt.com"
ENTETE = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/124.0 Safari/537.36", "Accept-Language": "en-GB,en;q=0.9"}
CLUB = re.compile(r"^/([^/]+)/startseite/verein/(\d+)")


def matchs_categories(page_verdict: str, maintenant: datetime.datetime, n: int) -> list[dict[str, Any]]:
    """Les n prochains matchs à venir de Catégories, une seule fois par compétition (pour varier les championnats)."""
    page = json.loads(Path(page_verdict).read_text(encoding="utf-8"))
    vus, sel = set(), []
    for m in sorted(page.get("matchs") or [], key=lambda m: str(m.get("coup_d_envoi_utc"))):
        ce = str(m.get("coup_d_envoi_utc") or "")
        compet = " ".join(str(m.get("competition") or "").split())
        if (m.get("statut") != "a_venir" or not (m.get("categories") or {}).get("paris") or not ce
                or ce <= maintenant.strftime("%Y-%m-%dT%H:%M:%SZ") or compet in vus):
            continue
        vus.add(compet)
        sel.append({"match_id": m["match_id"], "domicile": m["domicile"], "exterieur": m["exterieur"],
                    "competition": compet, "coup_d_envoi_utc": ce})
        if len(sel) >= n:
            break
    return sel


def clubs_de_la_recherche(html: str) -> list[dict[str, str]]:
    """Liens de club (« /<nom>/startseite/verein/<id> ») de la page de recherche, dans l'ordre, sans doublon."""
    soup = BeautifulSoup(html, "html.parser")
    vus, clubs = set(), []
    for a in soup.find_all("a", href=True):
        m = CLUB.match(a["href"])
        if m and m.group(2) not in vus:
            vus.add(m.group(2))
            clubs.append({"slug": m.group(1), "id": m.group(2), "texte": a.get_text(" ", strip=True)})
    return clubs


def lignes_absences(html: str) -> list[list[str]]:
    """Lignes du tableau principal (« items ») de la page blessures et suspensions : texte de chaque cellule.
    Lecture volontairement brute : le format exact se règle sur les pages réelles gardées par la sonde."""
    soup = BeautifulSoup(html, "html.parser")
    lignes = []
    for table in soup.select("table.items"):
        corps = table.find("tbody") or table
        for tr in corps.find_all("tr", recursive=False):
            cellules = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.find_all("td", recursive=False)]
            if any(cellules):
                lignes.append(cellules)
    return lignes


MARQUES_CONTROLE = ("awswaf", "challenge", "captcha", "cf-chl", "cloudflare", "gokuprops", "are you a robot",
                    "verify you are human", "access denied")


def apercu(code: int, html: str) -> dict[str, Any]:
    """Ce qu'il faut pour reconnaître la page reçue (contrôle anti-robot ou vraie page), sans la télécharger."""
    titre = re.search(r"<title[^>]*>(.*?)</title>", html or "", re.S | re.I)
    bas = (html or "").lower()
    return {"http": code, "taille": len(html or ""), "titre": " ".join(titre.group(1).split())[:120] if titre else None,
            "controle_anti_robot": [m for m in MARQUES_CONTROLE if m in bas]}


def lire(url: str, session: Any) -> tuple[int, str]:
    try:
        r = session.get(url, headers=ENTETE, timeout=30)
        return r.status_code, r.text
    except requests.RequestException as e:
        return 0, f"{type(e).__name__}"


def sonder(matchs: list[dict], sortie: Path, session: Any = None, pause: Callable[[float], None] = time.sleep,
           attente: float = 4) -> dict[str, Any]:
    session = session or requests.Session()
    sortie.mkdir(parents=True, exist_ok=True)
    resume: dict[str, Any] = {"genere_le": datetime.datetime.now(datetime.timezone.utc).isoformat(), "matchs": []}
    n = 0
    for m in matchs:
        res = {**m, "equipes": {}}
        for cote in ("domicile", "exterieur"):
            nom = m[cote]
            e: dict[str, Any] = {"nom": nom}
            if n:
                pause(attente)
            n += 1
            url = f"{BASE}/schnellsuche/ergebnis/schnellsuche?query={quote(nom)}"
            code, html = lire(url, session)
            fichier = f"{m['match_id']}_{cote}_recherche.html"
            (sortie / fichier).write_text(html, encoding="utf-8")
            clubs = clubs_de_la_recherche(html) if code == 200 else []
            e.update({"recherche_http": code, "recherche_fichier": fichier, "clubs_trouves": clubs[:5],
                      "recherche_apercu": apercu(code, html)})
            if clubs:
                c = clubs[0]
                pause(attente)
                url = f"{BASE}/{c['slug']}/sperrenundverletzungen/verein/{c['id']}"
                code, html = lire(url, session)
                fichier = f"{m['match_id']}_{cote}_absences.html"
                (sortie / fichier).write_text(html, encoding="utf-8")
                e.update({"club_retenu": c, "absences_url": url, "absences_http": code, "absences_fichier": fichier,
                          "absences_apercu": apercu(code, html),
                          "lignes": lignes_absences(html) if code == 200 else []})
            res["equipes"][cote] = e
        resume["matchs"].append(res)
    (sortie / "resume.json").write_text(json.dumps(resume, ensure_ascii=False, indent=1), encoding="utf-8")
    return resume


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--matchs", type=int, default=4)
    ap.add_argument("--sortie", default="sonde_tm")
    ap.add_argument("--page", default="data/verif_pronostics/page_verif.json")
    a = ap.parse_args(argv)
    matchs = matchs_categories(a.page, datetime.datetime.now(datetime.timezone.utc), max(1, min(a.matchs, 6)))
    print(f"[sonde] {len(matchs)} match(s) de Catégories")
    r = sonder(matchs, Path(a.sortie))
    for m in r["matchs"]:
        print(f"\n{m['coup_d_envoi_utc']}  {m['domicile']} - {m['exterieur']}  ({m['competition']})")
        for cote, e in m["equipes"].items():
            club = e.get("club_retenu") or {}
            print(f"  {cote:9} {e['nom']!r} : recherche HTTP {e['recherche_http']}, club retenu "
                  f"{club.get('texte')!r} (id {club.get('id')}), page absences HTTP {e.get('absences_http')}, "
                  f"{len(e.get('lignes') or [])} ligne(s)")
            for k in ("recherche_apercu", "absences_apercu"):
                if e.get(k):
                    print(f"      {k} : {json.dumps(e[k], ensure_ascii=False)}")
            for l in (e.get("lignes") or [])[:12]:
                print("      | " + " | ".join(l)[:220])
    return 0


if __name__ == "__main__":
    sys.exit(main())
