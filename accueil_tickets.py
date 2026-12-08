"""Tickets du jour de l'accueil (index.html) — méthode du parieur (Patrick, 08/12/2026). Usage : python accueil_tickets.py

Les moteurs (Élites, Sigma, Sigma Europe, onglet Catégories d'Analyse Verdict) servent de SOURCE D'INFORMATION : ils désignent les matchs.
Le pari de chaque match est ensuite choisi et vérifié comme le ferait un parieur chevronné, sur les vrais matchs des deux équipes
(data/verif_pronostics/page_verif.json, `derniers_matchs` : l'équipe à domicile chez elle, l'équipe à l'extérieur dehors, matchs AVANT ce jour) :

- Paris possibles d'un match : ceux des moteurs, ceux de Catégories et ceux listés par Verdict pour ce match (`paris`), cote BetPawa ≥ 1,26.
- Vérification d'un pari (`verifier`) : on rejoue le pari sur chaque match passé des deux équipes.
    forme  = les 6 derniers de chaque côté : au moins 4 sur 6 de chaque côté ET au moins 10 sur 12 au total ;
    saison = tous les matchs connus à ce lieu : au moins 6 de chaque côté et au moins 70 % de chaque côté.
  Victoires sèches écartées (pari perdu sur tous les nuls : 1, 2, handicaps −0,5…), sauf « pas de match nul » quand les xG des deux équipes
  diffèrent d'au moins 0,4 (dans un match serré, le nul arrive). Pas de bilan Verdict pour le match (ex. Ligue des champions) : pas de pari.
- Ticket 1 — le choix du parieur : pour chaque match désigné, le meilleur pari vérifié (forme, puis saison, puis cote) ; les matchs sont pris
  du plus solide au moins solide jusqu'à une cote totale de 5 au moins (le moins de matchs possible). Cote 5 jamais atteinte : pas de ticket.
- Ticket 2 — Catégories de Verdict vérifiées : d'abord tous les « plus de 1,5 buts » de Catégories, puis le meilleur pari de chaque marché à tour
  de rôle (note de la matrice de Verdict) ; chaque pari doit passer la vérification, sinon on prend le meilleur pari vérifié du même match
  (ex. Sampdoria – Modène : « Modène ou nul et +1,5 » refusé, « plus de 1,5 buts » 12 sur 12 pris) ; 16 matchs au plus ; cote 5 au moins.
  Un même match peut être sur les deux tickets.
- Fenêtre : coup d'envoi le jour du ticket entre 10 h et minuit (heure de Douala, UTC+1), pas encore commencé ; sinon le lendemain.
- Gel : dès que le premier match d'un ticket du jour a commencé, le fichier du jour n'est plus réécrit (data/accueil/historique/<jour>.json).
- Bilan réel : chaque pari est réglé sur le score du match (scores gardés dans data/accueil/scores.json : page Verdict et journaux des moteurs).
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent
DOSSIER = ROOT / "data" / "accueil"
SORTIE = DOSSIER / "tickets_accueil.json"
HISTO = DOSSIER / "historique"
SOURCES = {"elites": ROOT / "data" / "elites", "sigma": ROOT / "data" / "sigma", "sigma_europe": ROOT / "data" / "sigma_europe",
           "verdict": ROOT / "data" / "verif_pronostics"}
NOMS = {"elites": "Élites", "sigma": "Sigma", "sigma_europe": "Sigma Europe", "verdict": "Analyse Verdict"}
FICHIER = {"verdict": "page_verif.json"}                      # les autres moteurs : pronostics.json
SCORES = "scores.json"
COTE_MIN, COTE_MIN_TICKET, HEURE_MIN = 1.26, 5.0, 10
FORME_N, FORME_COTE_MIN, FORME_TOTAL_MIN, SAISON_N_MIN, SAISON_MIN, ECART_XG_12 = 6, 4, 10, 6, 0.70, 0.4
CAT_PLUS15, CAT_MAX = "total_plus_1.5", 16
DOUALA = timedelta(hours=1)
TICKETS = (("accueil_1", "Le choix du parieur"), ("accueil_2", "Catégories de Verdict vérifiées"))
ELITES_EN_VERDICT = {"victoire_domicile": "1", "plus_1_5": "total_plus_1.5", "dc_moins_4_5": "1N&total_moins_4.5", "double_chance_1x": "1N"}


# ── Marchés : une seule condition sur le score (domicile, extérieur) pour toutes les sources ─────────────────────────────────────────────
def predicat(source: str, cle: str) -> Callable[[int, int], bool] | None:
    try:
        if source in ("sigma", "sigma_europe"):
            from moteur_sigma.regle import predicat as P
            marche, issue = cle.split("|", 1)
            return P(marche, issue)
        from verif_pronostic import CATALOGUE
        return CATALOGUE.get(ELITES_EN_VERDICT.get(cle, cle) if source == "elites" else cle)
    except Exception:                                          # noqa: BLE001 — marché inconnu : pas de pari
        return None


def victoire_seche(f: Callable[[int, int], bool]) -> bool:
    """Pari perdu sur tous les nuls (1, 2, 12, handicaps −0,5, « 1 et … ») : un nul suffit à le perdre."""
    return not any(f(k, k) for k in range(4))


# ── Lecture ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _ko(x: Any) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except Exception:                                          # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _lire(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return None


def _local(c: dict[str, Any]) -> datetime | None:
    ko = _ko(c.get("coup_d_envoi_utc"))
    return ko + DOUALA if ko else None


def libelle_elites(f: dict[str, Any]) -> str:
    d = f["domicile"]
    return {"victoire_domicile": f"{d} gagne", "plus_1_5": "Plus de 1,5 buts", "dc_moins_4_5": f"{d} ou nul et moins de 4,5 buts",
            "double_chance_1x": f"{d} ou nul"}.get(f["marche"], f.get("libelle") or f["marche"])


def _pari(src: str, mid: str, f: dict[str, Any], marche: str, libelle: str, cote: Any, **extra) -> dict[str, Any] | None:
    try:
        cote = float(cote)
    except (TypeError, ValueError):
        return None
    if cote < COTE_MIN - 1e-9:
        return None
    return {"match_id": str(mid), "source": src, "moteur": NOMS[src], "marche_cle": marche, "marche": libelle, "cote": cote,
            "coup_d_envoi_utc": f.get("coup_d_envoi_utc"), "domicile": f["domicile"], "exterieur": f["exterieur"],
            "competition": " ".join(str(f.get("competition") or "").split()), **extra}


def designations(pages: dict[str, Any]) -> list[dict[str, Any]]:
    """Paris proposés par les moteurs (matchs à venir) : Élites, Sigma, Sigma Europe, Catégories de Verdict."""
    out = []
    for src in ("elites", "sigma", "sigma_europe"):
        for f in (pages.get(src) or {}).get("a_venir") or []:
            p = _pari(src, f["match_id"], f, f["marche"], libelle_elites(f) if src == "elites" else f.get("libelle") or f["marche"], f.get("cote"))
            if p:
                out.append(p)
    for m in (pages.get("verdict") or {}).get("matchs") or []:
        if m.get("statut") != "a_venir":
            continue
        for q in (m.get("categories") or {}).get("paris") or []:
            p = _pari("verdict", m["match_id"], m, q["marche"], q.get("libelle") or q["marche"], q.get("cote"), categorie=True,
                      note=(q.get("matrice") or {}).get("note"), taux=(q.get("categorie") or {}).get("taux_vu"))
            if p:
                out.append(p)
    return out


def options_verdict(m: dict[str, Any]) -> list[dict[str, Any]]:
    """Tous les paris que Verdict liste pour ce match (familles de `paris` et Catégories), cote ≥ 1,26."""
    out, vus = [], set()
    listes = [q for L in (m.get("paris") or {}).values() if isinstance(L, list) for q in L] + list((m.get("categories") or {}).get("paris") or [])
    for q in listes:
        if not isinstance(q, dict) or q.get("marche") in vus:
            continue
        lib = {"cage_dom_non": f"{m['exterieur']} marque", "cage_ext_non": f"{m['domicile']} marque",
               "cage_dom_oui": f"{m['domicile']} n'encaisse aucun but", "cage_ext_oui": f"{m['exterieur']} n'encaisse aucun but"}.get(q["marche"])
        p = _pari("verdict", m["match_id"], m, q["marche"], lib or q.get("libelle") or q["marche"], q.get("cote"))
        if p:
            vus.add(q["marche"])
            out.append(p)
    return out


# ── Vérification d'un pari sur les vrais matchs des deux équipes ──────────────────────────────────────────────────────────────────────
def verifier(p: dict[str, Any], m: dict[str, Any] | None) -> dict[str, Any] | None:
    """Bilan du pari `p` sur les matchs passés (domicile chez lui, extérieur dehors). None : pas de bilan ou marché inconnu."""
    f = predicat(p["source"], p["marche_cle"])
    if f is None or not m:
        return None
    jour = str(m.get("date") or (p.get("coup_d_envoi_utc") or "")[:10])
    dm = m.get("derniers_matchs") or {}
    def passe(liste, chez_lui):
        L = sorted((x for x in liste or [] if str(x.get("date", "")) < jour and x.get("marques") is not None and x.get("encaisses") is not None),
                   key=lambda x: x["date"], reverse=True)
        return [bool(f(x["marques"], x["encaisses"]) if chez_lui else f(x["encaisses"], x["marques"])) for x in L]
    d, e = passe(dm.get("dom"), True), passe(dm.get("ext"), False)
    fd, fe = d[:FORME_N], e[:FORME_N]
    xg = m.get("buts_attendus") or [None, None]
    seche = victoire_seche(f)
    ecart = abs(xg[0] - xg[1]) if None not in xg[:2] else 0.0
    r = {"forme": [sum(fd), len(fd), sum(fe), len(fe)], "saison": [sum(d), len(d), sum(e), len(e)]}
    r["ok"] = bool(len(d) >= SAISON_N_MIN and len(e) >= SAISON_N_MIN and len(fd) == FORME_N and len(fe) == FORME_N
                   and sum(fd) >= FORME_COTE_MIN and sum(fe) >= FORME_COTE_MIN and sum(fd) + sum(fe) >= FORME_TOTAL_MIN
                   and sum(d) / len(d) >= SAISON_MIN and sum(e) / len(e) >= SAISON_MIN
                   and (not seche or (p["marche_cle"] == "12" and ecart >= ECART_XG_12)))
    r["cle"] = ((sum(fd) + sum(fe)) / (len(fd) + len(fe)) if fd and fe else 0, (sum(d) + sum(e)) / (len(d) + len(e)) if d and e else 0)
    return r


def _avec_preuve(p: dict[str, Any], v: dict[str, Any], moteurs: list[str]) -> dict[str, Any]:
    a, b, c, dd = v["forme"]
    s = v["saison"]
    return {**p, "moteur": " + ".join(moteurs), "verif": v["forme"] + v["saison"],
            "preuve": f"6 derniers : {a}/{b} ({p['domicile']} à domicile) et {c}/{dd} ({p['exterieur']} à l'extérieur) ; "
                      f"saison : {s[0]}/{s[1]} et {s[2]}/{s[3]}"}


def _rang(x: dict[str, Any]) -> tuple:
    v = x["_v"]
    return (-v["cle"][0], -v["cle"][1], -x["cote"], x["coup_d_envoi_utc"] or "", x["domicile"])


def _dans_fenetre(p: dict[str, Any], jour: str, maintenant: datetime) -> bool:
    loc, ko = _local(p), _ko(p.get("coup_d_envoi_utc"))
    return bool(loc and ko and loc.strftime("%Y-%m-%d") == jour and loc.hour >= HEURE_MIN and ko > maintenant)


def _heure(p: dict[str, Any]) -> dict[str, Any]:
    loc = _local(p)
    return {**p, "date": loc.strftime("%Y-%m-%d"), "heure": loc.strftime("%H:%M")}


def meilleur_verifie(options: list[dict[str, Any]], m: dict[str, Any] | None) -> dict[str, Any] | None:
    ok = []
    for p in options:
        v = verifier(p, m)
        if v and v["ok"]:
            ok.append({**p, "_v": v})
    return min(ok, key=_rang) if ok else None


def _jusqu_a_cote(L: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sel = []
    for p in L:
        sel.append(p)
        if _cote_totale(sel) >= COTE_MIN_TICKET - 1e-9:
            return sel
    return []


def ticket_parieur(des: list[dict[str, Any]], matchs: dict[str, dict], jour: str, maintenant: datetime) -> list[dict[str, Any]]:
    """Ticket 1 : le meilleur pari vérifié de chaque match désigné par un moteur, du plus solide au moins solide, jusqu'à la cote 5."""
    par: dict[str, list[dict]] = {}
    for p in des:
        if _dans_fenetre(p, jour, maintenant):
            par.setdefault(p["match_id"], []).append(p)
    choix = []
    for mid, L in par.items():
        m = matchs.get(mid)
        b = meilleur_verifie(L + (options_verdict(m) if m else []), m)
        if b:
            choix.append(_avec_preuve(_heure(b), b["_v"], sorted({NOMS[x["source"]] for x in L})) | {"_v": b["_v"]})
    choix.sort(key=_rang)
    return [{k: v for k, v in c.items() if k != "_v"} for c in _jusqu_a_cote(choix)]


def ticket_categories(des: list[dict[str, Any]], matchs: dict[str, dict], jour: str, maintenant: datetime) -> list[dict[str, Any]]:
    """Ticket 2 : Catégories de Verdict ; tous les plus de 1,5 buts, pris tels quels (94 % réels), puis le meilleur de chaque marché à tour de rôle ;
    ces autres paris sont vérifiés, sinon remplacés par le meilleur pari vérifié du même match ; 16 matchs au plus ; cote 5 au moins."""
    cats = [p for p in des if p.get("categorie") and _dans_fenetre(p, jour, maintenant)]
    cle = lambda c: (-(c.get("note") if c.get("note") is not None else -1), -(c.get("taux") or 0), -c["cote"], c["coup_d_envoi_utc"] or "")
    par: dict[str, list[dict]] = {}
    for c in sorted(cats, key=cle):
        par.setdefault(c["marche_cle"], []).append(c)
    pris: dict[str, dict] = {}
    def prendre(c, direct=False):
        m = matchs.get(c["match_id"])
        v = verifier(c, m)
        if direct:                                            # +1,5 de Catégories : 15 sur 16 gagnés (27/11-07/12), assez sûr pour entrer tel quel
            v = v or {"forme": [0, 0, 0, 0], "saison": [0, 0, 0, 0]}
            x = _avec_preuve(_heure(c), v, ["Analyse Verdict"])
            pris[c["match_id"]] = {**x, "preuve": "+1,5 de Catégories (pris tel quel) — " + x["preuve"]}
            return
        b = {**c, "_v": v} if v and v["ok"] else meilleur_verifie(options_verdict(m) if m else [], m)
        if b:
            pris[c["match_id"]] = {k: v for k, v in _avec_preuve(_heure(b), b["_v"], ["Analyse Verdict"]).items() if k != "_v"}
    for c in par.pop(CAT_PLUS15, []):
        if c["match_id"] not in pris and len(pris) < CAT_MAX:
            prendre(c, direct=True)
    ordre = sorted(par, key=lambda mk: -max((x.get("taux") or 0) for x in par[mk]))
    vus = set(pris)
    while len(pris) < CAT_MAX and any(par.values()):
        for mk in ordre:
            while par[mk] and par[mk][0]["match_id"] in vus:
                par[mk].pop(0)
            if par[mk] and len(pris) < CAT_MAX:
                c = par[mk].pop(0)
                vus.add(c["match_id"])
                prendre(c)
    sel = list(pris.values())
    return sel if sel and _cote_totale(sel) >= COTE_MIN_TICKET - 1e-9 else []


def _cote_totale(sel: list[dict[str, Any]]) -> float | None:
    return round(math.prod(c["cote"] for c in sel), 4) if sel else None


def construire(pages: dict[str, Any], maintenant: datetime) -> dict[str, Any]:
    des = designations(pages)
    matchs = {m["match_id"]: m for m in (pages.get("verdict") or {}).get("matchs") or []}
    auj = (maintenant + DOUALA).strftime("%Y-%m-%d")
    jour = auj
    if not any(_dans_fenetre(p, auj, maintenant) for p in des):
        jour = (maintenant + DOUALA + timedelta(days=1)).strftime("%Y-%m-%d")
    t1, t2 = ticket_parieur(des, matchs, jour, maintenant), ticket_categories(des, matchs, jour, maintenant)
    tickets = [{"cle": k, "nom": n, "selection": s, "cote_totale": _cote_totale(s)} for (k, n), s in zip(TICKETS, (t1, t2))]
    return {"jour": jour, "methode": "parieur", "cote_min": COTE_MIN_TICKET, "max_categories": CAT_MAX, "sources": list(NOMS.values()),
            "recommande": {"cle": "accueil_recommande", "nom": "", "selection": [], "cote_totale": None}, "tickets": tickets}


def _tous(d: dict[str, Any]) -> list[dict[str, Any]]:
    return [d["recommande"]] + list(d["tickets"])


def _en_jeu(d: dict[str, Any], maintenant: datetime) -> bool:
    """Un match du ticket a commencé et un autre n'est pas fini (coup d'envoi il y a moins de 2 h ou à venir)."""
    kos = [_ko(c.get("coup_d_envoi_utc")) for t in _tous(d) for c in t.get("selection") or []]
    kos = [k for k in kos if k]
    return bool(kos) and min(kos) <= maintenant and max(kos) + timedelta(hours=2) > maintenant


def premier_coup_d_envoi(d: dict[str, Any]) -> datetime | None:
    kos = [_ko(c.get("coup_d_envoi_utc")) for t in _tous(d) for c in t.get("selection") or []]
    kos = [k for k in kos if k]
    return min(kos) if kos else None


# ── Résultats : scores réels, gardés (la page Verdict ne garde qu'une semaine) ─────────────────────────────────────────────────────────
def scores(pages: dict[str, Any], sources: dict[str, Path], cache: Path) -> dict[str, list[int]]:
    connus = _lire(cache) or {}
    for m in (pages.get("verdict") or {}).get("matchs") or []:
        r = m.get("resultat") or {}
        if m.get("statut") == "termine" and r.get("buts_dom") is not None and r.get("buts_ext") is not None:
            connus[str(m["match_id"])] = [int(r["buts_dom"]), int(r["buts_ext"])]
    for src in ("elites", "sigma", "sigma_europe"):
        j = sources.get(src, Path("/nonexistent")) / "journal.jsonl"
        if not j.exists():
            continue
        for l in j.read_text(encoding="utf-8").splitlines():
            x = json.loads(l) if l.strip() else {}
            if x.get("type") == "resultat" and isinstance(x.get("score"), list) and len(x["score"]) == 2:
                connus[str(x["match_id"])] = [int(x["score"][0]), int(x["score"][1])]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(connus, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return connus


def gagne(c: dict[str, Any], sc: dict[str, list[int]]) -> bool | None:
    s, f = sc.get(str(c["match_id"])), predicat(c["source"], c["marche_cle"])
    return None if s is None or f is None else bool(f(*s))


def bilan(histo: Path, avant: str, sc: dict[str, list[int]]) -> dict[str, dict[str, Any]]:
    """Par ticket (clé) : tickets réglés (tous leurs matchs réglés), gagnés, paris réglés, rendement moyen pour une mise de 1.
    Seuls les jours faits avec la méthode du parieur (« methode » : « parieur ») comptent : les clés ont changé de sens le 08/12/2026."""
    B: dict[str, dict] = {}
    for f in sorted(histo.glob("*.json")) if histo.exists() else []:
        if f.stem >= avant:
            continue
        d = _lire(f)
        if not d or d.get("methode") != "parieur":
            continue
        for t in _tous(d):
            sel = t.get("selection") or []
            if not sel:
                continue
            b = B.setdefault(t["cle"], {"tickets": 0, "gagnes": 0, "paris": 0, "paris_gagnes": 0, "gain": 0.0})
            r = [gagne(c, sc) for c in sel]
            b["paris"] += sum(x is not None for x in r)
            b["paris_gagnes"] += sum(x is True for x in r)
            if all(x is not None for x in r):
                b["tickets"] += 1
                g = all(r)
                b["gagnes"] += g
                b["gain"] += (t["cote_totale"] if g else 0) - 1
    return {k: {**{x: v for x, v in b.items() if x != "gain"}, "rendement_par_ticket": round(b["gain"] / b["tickets"], 4) if b["tickets"] else None}
            for k, b in B.items()}


def pipeline(maintenant: datetime | None = None, sources: dict[str, Path] | None = None, dossier: Path | None = None) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    sources = sources or SOURCES
    dossier = dossier or DOSSIER
    histo = dossier / "historique"
    pages = {k: _lire(p / FICHIER.get(k, "pronostics.json")) for k, p in sources.items()}
    d = construire(pages, maintenant)
    auj = _lire(histo / f"{(maintenant + DOUALA).strftime('%Y-%m-%d')}.json")
    if auj and auj.get("methode") == "parieur" and _en_jeu(auj, maintenant):
        d = auj                                               # le ticket du jour reste affiché tant que ses matchs se jouent
    ancien = _lire(histo / f"{d['jour']}.json")
    pk = premier_coup_d_envoi(ancien) if ancien else None
    if ancien and pk and pk <= maintenant:                    # premier match commencé : le ticket du jour est gelé, on ne le réécrit plus
        d = ancien
    else:
        d["genere_le"] = maintenant.isoformat(timespec="seconds")
        histo.mkdir(parents=True, exist_ok=True)
        (histo / f"{d['jour']}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pk = premier_coup_d_envoi(d)
    B = bilan(histo, (maintenant + DOUALA).strftime("%Y-%m-%d"), scores(pages, sources, dossier / SCORES))
    out = {**d, "gele": bool(pk and pk <= maintenant), "recommande": {**d["recommande"], "bilan": B.get("accueil_recommande")},
           "tickets": [{**t, "bilan": B.get(t["cle"])} for t in d["tickets"]]}
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "tickets_accueil.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = pipeline()
    print(f"accueil : tickets du {o['jour']} ; " + ", ".join(f"{t['cle']} {len(t['selection'])} matchs (cote {t['cote_totale']})" for t in o["tickets"]))
