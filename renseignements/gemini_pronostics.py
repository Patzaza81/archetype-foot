"""Page « Gemini pronostics » (Patrick, 24/12/2026) : une liste de paris, comme un coupon, est donnée à Gemini.

La liste vient de l'onglet Catégories : un pari par match, avec sa cote BetPawa. Gemini cherche les informations sur
chaque match (absents, classement, style de jeu, confrontations…) et répond RETENU ou NON RETENU ; s'il écarte le pari,
il choisit un remplacement parmi les marchés BetPawa du même match. La cote affichée est toujours celle d'ARCHETYPE,
jamais celle de Gemini. Aucun moteur ne lit ces données. Navigateur invité : ni compte Google, ni API.
Lancer : python -m renseignements.gemini_pronostics --listes 3
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from renseignements import gemini_navigateur as G

DOSSIER = Path("data/gemini_pronostics")
SORTIE = DOSSIER / "pronostics.json"
JOURNAL = DOSSIER / "journal.jsonl"      # en ajout seulement : une ligne par match, écrite avant le coup d'envoi
TAILLE_LISTE = 10                        # matchs par liste
COTE_MIN = 1.23                          # demande de Patrick (24/12/2026) : « une cote jouable au moins 1.23 »
ESSAIS_MAX = 3                           # une analyse incomplète est redemandée deux fois au plus
ATTENTE_LISTE = 480                      # secondes laissées à Gemini pour écrire l'analyse d'une liste
RANG = {"TIENT": 0, "TIENT AVEC RÉSERVE": 1}
URL = re.compile(r"https?://[^\s)\]>\"']+")
LIGNE = re.compile(r"M(\d{1,2})\s*\|\s*(NON\s+RETENU|RETENU)\s*\|\s*([A-Z]\d{0,2}|AUCUN)\s*\|\s*([^\n]+)", re.I)


def utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def pari_du_match(m: dict) -> dict | None:
    """Un seul pari par match, comme sur un coupon : le mieux noté de l'onglet Catégories (jamais un « NE TIENT PAS »)."""
    P = [p for p in G.extraire_marches_categories(m) if p.get("verdict") in RANG and (p.get("cote") or 0) >= COTE_MIN]
    return min(P, key=lambda p: (RANG[p["verdict"]], -(p.get("taux") or 0))) if P else None


def remplacements(m: dict, pari: dict) -> list[dict]:
    """Les autres marchés BetPawa du match, avec leur vraie cote : Gemini choisit dedans, il n'invente pas de cote."""
    vus, R = {pari["marche"]}, []
    for l in (m.get("paris") or {}).values():
        for p in l or []:
            if p.get("marche") in vus or (p.get("cote") or 0) < COTE_MIN or p.get("verdict") not in RANG:
                continue
            vus.add(p["marche"])
            R.append({"marche": p["marche"], "libelle": p["libelle"], "cote": p["cote"]})
    return sorted(R, key=lambda p: p["cote"])


def selection(page: dict, anciens: list[dict], maintenant: dt.datetime) -> list[dict]:
    """Matchs à donner à Gemini : à venir, avec un pari Catégories, pas encore analysés ; le plus proche d'abord."""
    deja = {r["match_id"]: r for r in anciens}
    S = []
    for m in page.get("matchs", []):
        ko = G.date_utc(m.get("coup_d_envoi_utc"))
        if m.get("statut") != "a_venir" or not m.get("match_id") or ko is None or ko <= maintenant:
            continue
        r = deja.get(m["match_id"])
        if r and (r["statut"] == "COMPLET" or r.get("essais", 0) >= ESSAIS_MAX):
            continue
        pari = pari_du_match(m)
        if pari:
            S.append({"match_id": m["match_id"], "date": m.get("date"), "coup_d_envoi_utc": m["coup_d_envoi_utc"],
                      "competition": " ".join(str(m.get("competition") or "").split()), "domicile": m["domicile"], "exterieur": m["exterieur"],
                      "pari": {k: pari.get(k) for k in ("marche", "libelle", "cote")}, "remplacements": remplacements(m, pari),
                      "essais": (r or {}).get("essais", 0)})
    return sorted(S, key=lambda x: (x["coup_d_envoi_utc"], x["match_id"]))


def construire_prompt(liste: list[dict]) -> str:
    L = []
    for i, x in enumerate(liste, 1):
        choix = " ; ".join(f"R{j} = {p['libelle']} ({p['cote']})" for j, p in enumerate(x["remplacements"], 1)) or "aucun"
        L.append(f"M{i}. {x['domicile']} – {x['exterieur']} | {x['competition']} | coup d'envoi {x['coup_d_envoi_utc']} (UTC)\n"
                 f"   Pari proposé : {x['pari']['libelle']} | cote BetPawa {x['pari']['cote']}\n   Remplacements possibles : {choix}")
    n = len(liste)
    return f"""Voici une liste de {n} matchs de football à venir, chacun avec un pari proposé et sa cote BetPawa.

{chr(10).join(L)}

Donne-moi toutes tes informations possibles sur chacun des matchs de cette liste : blessures, impact des absents, cartons et suspensions, classement, écart de points au classement, style de jeu, conséquences pour les équipes, forme à domicile et à l'extérieur, historique des confrontations, enjeu, nouvelles récentes. Fais une recherche Google pour chaque match. Chaque information doit provenir d'une source fiable et vérifiable. Écris « non trouvé » quand tu ne trouves pas : n'invente rien.

Chaque pari proposé doit être examiné et un verdict doit être donné : RETENU ou NON RETENU. S'il n'est pas retenu, trouve le meilleur pronostic adapté et robuste, uniquement parmi les remplacements possibles de ce match.

Réponds en français, dans cet ordre exact :

1) Commence par le tableau des verdicts, une ligne par match, les {n} lignes, sans en oublier, chaque ligne exactement sous cette forme :
M1 | RETENU | A | raison principale en une phrase
M2 | NON RETENU | R3 | raison principale en une phrase
(A = le pari proposé est gardé ; R3 = le code du remplacement choisi ; AUCUN si aucun remplacement n'est bon.)

2) Ensuite, pour chaque match, une partie courte qui commence par « MATCH M1 », puis « MATCH M2 », etc. :
Absents : …
Classement : …
Forme et style de jeu : …
Confrontations : …
Pour : …
Contre : …
Sources : les adresses complètes (https://…) des pages lues pour ce match."""


def decouper(reponse: str, n: int) -> dict[int, dict]:
    """Lit la réponse : le verdict de chaque match et sa partie détaillée. Un match absent ou contradictoire reste sans verdict."""
    V, conflits = {}, set()
    for num, verdict, code, raison in LIGNE.findall(reponse):
        i, v = int(num), {"verdict": " ".join(verdict.upper().split()), "code": code.upper(), "raison": raison.strip(" |")}
        if i in V and (V[i]["verdict"], V[i]["code"]) != (v["verdict"], v["code"]):
            conflits.add(i)
        V.setdefault(i, v)
    bornes = [(int(m.group(1)), m.start(), m.end()) for m in re.finditer(r"MATCH\s+M(\d{1,2})\b", reponse, re.I)]
    D = {}
    for k, (i, _, fin) in enumerate(bornes):
        suite = bornes[k + 1][1] if k + 1 < len(bornes) else len(reponse)
        D.setdefault(i, reponse[fin:suite].strip(" :–-—\n"))
    return {i: {**({} if i in conflits else V.get(i, {})), "detail": D.get(i, "")} for i in range(1, n + 1)}


def juger(x: dict, lu: dict, liens: list[dict]) -> dict:
    """Résultat d'un match. COMPLET = verdict lisible, choix valable, partie détaillée et au moins une source propre au match."""
    detail, manques, final = lu.get("detail") or "", [], None
    verdict, code = lu.get("verdict"), lu.get("code") or ""
    if not verdict:
        manques.append("verdict")
    elif verdict == "RETENU":
        final = x["pari"] if code in ("A", "") else None
        if final is None:
            manques.append("choix")
    elif code != "AUCUN":
        j = int(code[1:]) if re.fullmatch(r"R\d{1,2}", code) else 0
        final = x["remplacements"][j - 1] if 1 <= j <= len(x["remplacements"]) else None
        if final is None:
            manques.append("choix")
    if len(detail) < 200:
        manques.append("analyse")
    urls = list(dict.fromkeys(u.rstrip(".,;:") for u in URL.findall(detail)))
    urls += [s["url"] for s in liens if s["url"] not in urls and len(s["titre"]) > 12 and s["titre"] in detail]
    if not urls:
        manques.append("sources")
    return {**{k: v for k, v in x.items() if k != "remplacements"}, "statut": "INCOMPLET" if manques else "COMPLET", "manques": manques,
            "verdict": verdict, "raison": lu.get("raison"), "pronostic": final, "analyse": detail, "sources": urls[:12],
            "essais": x["essais"] + 1, "analyse_le": utc().isoformat(timespec="seconds")}


def resultats(fiches: list[dict], page: dict, catalogue: dict) -> None:
    """Score et résultat du pronostic final, dès que le match est terminé dans ARCHETYPE."""
    scores = {m["match_id"]: m["resultat"] for m in page.get("matchs", []) if m.get("statut") == "termine" and m.get("resultat")}
    for f in fiches:
        r = scores.get(f["match_id"])
        if not r or f.get("score"):
            continue
        h, a = r["buts_dom"], r["buts_ext"]
        f["score"] = [h, a]
        for p in (f["pari"], f.get("pronostic")):
            if p and p["marche"] in catalogue:
                p["resultat"] = "WIN" if catalogue[p["marche"]](h, a) else "LOSS"


def interroger(listes: list[list[dict]]) -> list[dict]:
    """Une conversation Gemini neuve par liste ; capture et vidéo gardées dans la session GitHub Actions."""
    G.CAPTURES.mkdir(parents=True, exist_ok=True)
    G.VIDEOS.mkdir(parents=True, exist_ok=True)
    G.ATTENTE_MAX_SECONDES = ATTENTE_LISTE
    F = []
    with G.sync_playwright() as p:
        nav = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = nav.new_context(viewport={"width": 1440, "height": 1100}, locale="fr-FR", timezone_id="Africa/Douala",
                              record_video_dir=str(G.VIDEOS), record_video_size={"width": 1440, "height": 1100})
        page = ctx.new_page()
        for k, liste in enumerate(listes, 1):
            etat, reponse, liens = "ERREUR", "", []
            try:
                page.goto(G.GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(6000)
                DIAG = DOSSIER / "essai"; DIAG.mkdir(parents=True, exist_ok=True)
                vieux = G.time.sleep; T = {"t0": G.time.monotonic(), "n": 0}
                def espion(x):
                    vieux(x)
                    e = G.time.monotonic() - T["t0"]
                    if e > 45 * (T["n"] + 1):
                        T["n"] += 1
                        try:
                            info = page.evaluate("""() => ({url: location.href, mr: [...document.querySelectorAll('model-response')].map(x => [x.innerText.length, x.textContent.length]), tags: [...new Set([...document.querySelectorAll('main *')].map(x => x.tagName).filter(x => x.includes('-')))], boutons: [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => b.getAttribute('aria-label') || b.innerText).slice(0, 60), texte: (document.querySelector('main') || document.body).innerText.slice(-6000)})""")
                            (DIAG / f"l{k}-{T['n']:02d}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
                            if T["n"] in (1, 3, 6): page.screenshot(path=str(DIAG / f"l{k}-{T['n']:02d}.png"))
                        except Exception as x2: print("diag", x2)
                G.time.sleep = espion
                etat, reponse, liens, _ = G.envoyer_prompt(page, construire_prompt(liste), len(liste))
                page.screenshot(path=str(G.CAPTURES / f"liste-{k:02d}.png"), full_page=True)
            except Exception as exc:  # une liste en échec n'arrête pas les autres
                etat = f"ERREUR {type(exc).__name__}"
            (G.CAPTURES / f"liste-{k:02d}.txt").write_text(reponse, encoding="utf-8")
            lu = decouper(reponse, len(liste))
            fiches = [juger(x, lu[i], liens) for i, x in enumerate(liste, 1)]
            print(f"[gemini] liste {k} : {etat}, {len(reponse)} caractères, {len(liens)} liens, "
                  f"{sum(f['statut'] == 'COMPLET' for f in fiches)}/{len(liste)} complets ; manques : {[(i, f['manques']) for i, f in enumerate(fiches, 1) if f['manques']]}", flush=True)
            F += fiches
            if etat in ("AUTH_REQUIRED", "BOT_CHECK", "SIGN_IN_REQUIRED"):   # refus de Google : on s'arrête, sans contourner
                break
        ctx.close()
        nav.close()
    return F


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--listes", type=int, default=3)
    n = ap.parse_args().listes
    page = G.charger(G.PAGE)
    if not page:
        raise SystemExit("page_verif.json absent ou illisible")
    from verif_pronostic import CATALOGUE
    maintenant, ancien = utc(), G.charger(SORTIE).get("matchs", [])
    a_faire = selection(page, ancien, maintenant)
    # une liste ne mélange pas deux jours
    listes, jour = [], None
    for x in a_faire:
        if x["date"] != jour or len(listes[-1]) >= TAILLE_LISTE:
            listes.append([])
            jour = x["date"]
        listes[-1].append(x)
    print(f"[gemini] {len(a_faire)} matchs à analyser, {len(listes)} listes, {min(n, len(listes))} pour cette session", flush=True)
    nouveaux = interroger(listes[:n]) if listes and n > 0 else []
    fiches = {f["match_id"]: f for f in ancien}
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with JOURNAL.open("a", encoding="utf-8") as j:
        for f in nouveaux:
            fiches[f["match_id"]] = f
            if f["statut"] == "COMPLET" and G.date_utc(f["coup_d_envoi_utc"]) > utc():
                j.write(json.dumps(f, ensure_ascii=False) + "\n")
    limite = (maintenant - dt.timedelta(days=7)).isoformat()
    F = sorted((f for f in fiches.values() if f["coup_d_envoi_utc"] >= limite[:19]), key=lambda f: (f["coup_d_envoi_utc"], f["match_id"]))
    resultats(F, page, CATALOGUE)
    SORTIE.write_text(json.dumps({"genere_le": utc().isoformat(timespec="seconds"), "restants": len(a_faire) - sum(f["statut"] == "COMPLET" for f in nouveaux),
                                  "cote_min": COTE_MIN, "matchs": F}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
