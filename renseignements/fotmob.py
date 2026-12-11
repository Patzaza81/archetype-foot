"""Lecture des pages publiques de FotMob : absents (blessure, suspension) et compositions (probable ou officielle).

Décision de Patrick du 11/12/2026 : « On utilise la piste qui fonctionne ». Les PAGES de FotMob (pas son API, interdite
par son robots.txt et protégée par une signature) contiennent leurs données dans le bloc `__NEXT_DATA__` du HTML :
une simple requête suffit, sans navigateur ni contournement. Les données sont déjà en champs (joueur, type, retour
prévu) : aucune IA, rien à interpréter.

Une page de championnat (`/leagues/{id}/fixtures/x`) donne la liste des rencontres avec leur lien ; une page de match
(`/matches/{lien}`) donne la composition (`lineupType` : `predicted` = probable, `standard` = officielle) et les
absents (`unavailable`) de chaque équipe.
"""
from __future__ import annotations

import datetime
import difflib
import json
import re
from typing import Any, Callable

import requests

from renseignements.verification import normaliser

BASE = "https://www.fotmob.com"
ENTETE = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en"}
_NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

# Mots sans valeur distinctive pour rapprocher deux noms de club (« AC Horsens » = « Horsens »).
_GENERIQUES = {"fc", "cf", "sc", "ac", "afc", "fk", "sk", "nk", "cd", "ud", "sd", "ca", "club", "de", "del", "la",
               "the", "calcio", "us", "as", "ss", "ssc", "sv", "vfb", "vfl", "tsv", "bk", "if", "ik", "kv", "kaa",
               "rc", "rcd", "sporting", "cp", "sad", "1", "u", "and"}

Lecteur = Callable[[str], tuple[dict | None, str | None]]


def lire_next_data(html: str) -> dict | None:
    m = _NEXT.search(html or "")
    if not m:
        return None
    try:
        return json.loads(m.group(1)).get("props", {}).get("pageProps")
    except ValueError:
        return None


def lire_page(chemin: str, delai: float = 20, session: requests.Session | None = None) -> tuple[dict | None, str | None]:
    """(données de la page, erreur). Ne lève jamais. `chemin` commence par « / »."""
    url = BASE + chemin.split("#")[0]
    try:
        r = (session or requests).get(url, headers=ENTETE, timeout=delai)
    except (requests.RequestException, OSError) as e:
        return None, f"page illisible : {type(e).__name__}"
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}"
    donnees = lire_next_data(r.text)
    return (donnees, None) if donnees else (None, "données absentes de la page")


def _utc(texte: Any) -> datetime.datetime | None:
    try:
        t = datetime.datetime.fromisoformat(str(texte).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def rencontres(page_ligue: dict) -> list[dict]:
    """Rencontres d'une page de championnat : lien, équipes, coup d'envoi UTC."""
    sortie = []
    for f in ((page_ligue or {}).get("fixtures") or {}).get("allMatches") or []:
        st = f.get("status") or {}
        if st.get("cancelled") or not f.get("pageUrl"):
            continue
        sortie.append({"id": str(f.get("id")), "lien": f["pageUrl"], "domicile": (f.get("home") or {}).get("name"),
                       "exterieur": (f.get("away") or {}).get("name"), "coup_d_envoi_utc": st.get("utcTime")})
    return sortie


def _mots(nom: str) -> list[str]:
    return [m for m in normaliser(nom).split() if m not in _GENERIQUES]


def _sous_suite(a: str, b: str) -> bool:
    it = iter(b)
    return all(c in it for c in a)


def mot_proche(a: str, b: str) -> bool:
    """« utd » ~ « united », « r » ~ « rangers », « hanovre » ~ « hannover » ; « city » ≠ « united »."""
    if a == b:
        return True
    court, long_ = sorted((a, b), key=len)
    if long_.startswith(court):
        return True
    if len(court) >= 3 and court[0] == long_[0] and _sous_suite(court, long_):
        return True
    return len(court) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def ressemblance(a: str, b: str) -> float:
    """0 à 1 : part des mots distinctifs du nom le plus court qui se retrouvent dans l'autre nom (chaque mot de
    l'autre nom ne sert qu'une fois). Au moins un mot de plus d'une lettre doit correspondre."""
    ma, mb = _mots(a), _mots(b)
    if not ma or not mb:
        return 0.0
    court, long_ = sorted((ma, mb), key=len)
    libres, trouves, plein = list(long_), 0, False
    for m in court:
        for i, x in enumerate(libres):
            if mot_proche(m, x):
                trouves += 1
                plein = plein or min(len(m), len(x)) > 1
                del libres[i]
                break
    return trouves / len(court) if plein else 0.0


def trouver_rencontre(match: dict, liste: list[dict], seuil: float = 0.75,
                      tolerance_minutes: int = 180) -> tuple[dict | None, str]:
    """(rencontre, résultat) avec résultat « ok », « introuvable » ou « ambigu ».

    Il faut le même coup d'envoi (à `tolerance_minutes` près) ET les DEUX équipes reconnues, chacune à sa place. Deux
    candidats possibles = « ambigu » : le doute n'est jamais tranché au hasard.
    """
    ce = _utc(match.get("coup_d_envoi_utc"))
    if ce is None:
        return None, "introuvable"
    cand = []
    for r in liste:
        t = _utc(r.get("coup_d_envoi_utc"))
        if t is None or abs((t - ce).total_seconds()) > tolerance_minutes * 60:
            continue
        sd, se = ressemblance(match["domicile"], r["domicile"] or ""), ressemblance(match["exterieur"], r["exterieur"] or "")
        if sd >= seuil and se >= seuil:
            cand.append((sd + se, r))
    if not cand:
        return None, "introuvable"
    cand.sort(key=lambda x: -x[0])
    if len(cand) > 1 and cand[1][0] >= cand[0][0] - 0.05:
        return None, "ambigu"
    return cand[0][1], "ok"


def _absent(u: dict) -> dict:
    ind = u.get("unavailability") or {}
    return {"joueur": u.get("name"), "type": ind.get("type"), "retour_prevu": ind.get("expectedReturn"),
            "retour_date": ind.get("expectedReturnDate")}


def lire_match(page_match: dict) -> dict:
    """Composition et absents d'une page de match, tels que FotMob les publie."""
    g = (page_match or {}).get("general") or {}
    st = ((page_match or {}).get("header") or {}).get("status") or {}
    lineup = ((page_match or {}).get("content") or {}).get("lineup") or {}
    equipes = {}
    for cote, cle in (("domicile", "homeTeam"), ("exterieur", "awayTeam")):
        t = lineup.get(cle) or {}
        equipes[cote] = {
            "nom": t.get("name") or (g.get(cle) or {}).get("name"),
            "formation": t.get("formation"),
            "titulaires": [s.get("name") for s in t.get("starters") or [] if s.get("name")],
            "entraineur": (t.get("coach") or {}).get("name"),
            "absents": [_absent(u) for u in t.get("unavailable") or []],
        }
    return {"fotmob_id": str(g.get("matchId") or ""), "championnat": g.get("leagueName"),
            "coup_d_envoi_utc": g.get("matchTimeUTCDate") or st.get("utcTime"),
            "commence": bool(g.get("started") or st.get("started")), "termine": bool(g.get("finished") or st.get("finished")),
            "type_composition": lineup.get("lineupType"), "fournisseur": lineup.get("source"), "equipes": equipes}
