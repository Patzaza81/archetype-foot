"""Tickets du jour de l'accueil (index.html), faits avec les pronostics d'Élites, de Sigma et de Sigma Europe (07/12/2026, ménage des moteurs :
le moteur alpha, qui les faisait, est retiré), et depuis le 08/12/2026 avec l'onglet Catégories d'Analyse Verdict (data/verif_pronostics/page_verif.json :
marchés de m.categories.paris, réussite d'étude = categorie.taux_vu, réussite sur les matchs jamais vus). Usage : python accueil_tickets.py

- Candidats : les pronostics à venir des trois moteurs (data/elites, data/sigma, data/sigma_europe : pronostics.json, gelés par chaque moteur),
  cote BetPawa de 1,26 ou plus, coup d'envoi le jour du ticket entre 10 h et minuit (heure de Douala, UTC+1), pas encore commencé.
- Un pari par match : celui dont la réussite d'étude est la plus haute (Élites : étude de son marché ; Sigma, Sigma Europe : étude de la règle).
- Classement par réussite d'étude décroissante. Cote 5 MINIMUM pour tout ticket (Patrick, 08/12/2026, format multibet BetPawa) :
  ticket recommandé = les mieux classés, dans l'ordre, jusqu'à ce que la cote totale atteigne 5 (le moins de matchs possible) ;
  puis 3 tickets de 10 matchs au plus (les 10 premiers, les 10 suivants, les 10 suivants), publiés seulement si leur cote atteint 5.
- Jour du ticket : aujourd'hui s'il reste des matchs à jouer entre 10 h et minuit, sinon demain.
- Gel : dès que le premier match d'un ticket du jour a commencé, le fichier du jour n'est plus réécrit (data/accueil/historique/<jour>.json).
- Bilan réel : tickets des jours passés dont tous les matchs sont réglés dans le journal de leur moteur (lignes « resultat »).
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DOSSIER = ROOT / "data" / "accueil"
SORTIE = DOSSIER / "tickets_accueil.json"
HISTO = DOSSIER / "historique"
SOURCES = {"elites": ROOT / "data" / "elites", "sigma": ROOT / "data" / "sigma", "sigma_europe": ROOT / "data" / "sigma_europe",
           "verdict": ROOT / "data" / "verif_pronostics"}
NOMS = {"elites": "Élites", "sigma": "Sigma", "sigma_europe": "Sigma Europe", "verdict": "Analyse Verdict"}
FICHIER = {"verdict": "page_verif.json"}                      # les autres moteurs : pronostics.json
RES_VERDICT = "resultats_verdict.json"                         # résultats de Verdict gardés ici (la page Verdict ne garde qu'une semaine de matchs)
COTE_MIN, COTE_MIN_TICKET, PAR_TICKET, HEURE_MIN = 1.26, 5.0, 10, 10
DOUALA = timedelta(hours=1)
TICKETS = (("accueil_1", "les mieux classés"), ("accueil_2", "Catégories de Verdict"),
           ("accueil_3", "la suite du classement"))
# Ticket 2 (Patrick, 08/12/2026) : onglet Catégories d'Analyse Verdict seulement. D'abord tous les « plus de 1,5 buts » (marché le plus sûr),
# puis, tour après tour, le meilleur pari restant de chaque marché (note de la matrice de Verdict), un pari par match, 16 matchs au plus.
# Un marché dont la vraie réussite est sous 70 % sur 20 paris réglés ou plus est laissé de côté (08/12 : victoire sèche 52 %, « 1X et +1,5 » 44 %).
# Le ticket 1 ne change pas ; le ticket 3 reprend la suite du classement (rangs 11 à 20). Un match peut être sur le ticket 1 et le ticket 2.
CAT_PLUS15, CAT_MAX, CAT_REEL_MIN, CAT_REEL_N = "total_plus_1.5", 16, 0.70, 20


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


def _derniere(x: Any) -> float | None:
    try:
        return float(x["etapes"][-1]["reussite"])
    except Exception:                                          # noqa: BLE001
        return None


def taux_elites(page: dict[str, Any], marche: str) -> float | None:
    """Réussite d'étude d'un marché d'Élites (même lecture que la page Élites, `elTauxEtude`)."""
    e = page.get("etude") or {}
    if marche == "victoire_domicile":
        return _derniere(e)
    if marche == "dc_moins_4_5":
        return _derniere(e.get("un_x_moins45"))
    if marche == "plus_1_5":
        try:
            return float(page["etude_plus15"]["avec_cote"]["reussite"])
        except Exception:                                      # noqa: BLE001
            return None
    return _derniere((e.get("marches_regles") or {}).get(marche))


def libelle_elites(f: dict[str, Any]) -> str:
    d = f["domicile"]
    return {"victoire_domicile": f"{d} gagne", "plus_1_5": "Plus de 1,5 buts", "dc_moins_4_5": f"{d} ou nul et moins de 4,5 buts",
            "double_chance_1x": f"{d} ou nul"}.get(f["marche"], f.get("libelle") or f["marche"])


def verdict_a_venir(page: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Paris de l'onglet Catégories d'Analyse Verdict (matchs à venir), au format des autres moteurs."""
    out = []
    for m in (page or {}).get("matchs") or []:
        if m.get("statut") != "a_venir":
            continue
        for p in (m.get("categories") or {}).get("paris") or []:
            t = (p.get("categorie") or {}).get("taux_vu")
            out.append({"match_id": m["match_id"], "coup_d_envoi_utc": m.get("coup_d_envoi_utc"), "domicile": m["domicile"], "exterieur": m["exterieur"],
                        "competition": m.get("competition"), "marche": p["marche"], "libelle": p.get("libelle"), "cote": p.get("cote"),
                        "etude": [t, 1] if t is not None else None, "note": (p.get("matrice") or {}).get("note")})
    return out


def candidats(pages: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Un candidat par pronostic à venir des moteurs (avant la règle « un pari par match »)."""
    out = []
    for src, page in pages.items():
        for f in (verdict_a_venir(page) if src == "verdict" else (page or {}).get("a_venir") or []):
            try:
                cote = float(f.get("cote"))
            except (TypeError, ValueError):
                continue
            if src == "elites":
                taux, lib = taux_elites(page, f["marche"]), libelle_elites(f)
            else:
                e = f.get("etude") or [0, 0]                   # Verdict : [taux_vu, 1]
                taux, lib = (e[0] / e[1] if e[1] else None), f.get("libelle") or f["marche"]
            if taux is None or cote < COTE_MIN - 1e-9:
                continue
            out.append({"match_id": str(f["match_id"]), "source": src, "moteur": NOMS[src], "marche_cle": f["marche"], "marche": lib, "cote": cote,
                        **({"note": f["note"]} if f.get("note") is not None else {}),
                        "taux": round(taux, 4), "coup_d_envoi_utc": f.get("coup_d_envoi_utc"), "domicile": f["domicile"], "exterieur": f["exterieur"],
                        "competition": " ".join(str(f.get("competition") or "").split())})
    return out


def _local(c: dict[str, Any]) -> datetime | None:
    ko = _ko(c.get("coup_d_envoi_utc"))
    return ko + DOUALA if ko else None


def du_jour(cands: list[dict[str, Any]], jour: str, maintenant: datetime) -> list[dict[str, Any]]:
    """Candidats du jour (10 h - minuit à Douala, pas commencés), un par match (réussite d'étude la plus haute), classés."""
    meilleur: dict[str, dict] = {}
    for c in cands:
        loc, ko = _local(c), _ko(c.get("coup_d_envoi_utc"))
        if loc is None or loc.strftime("%Y-%m-%d") != jour or loc.hour < HEURE_MIN or ko <= maintenant:
            continue
        m = meilleur.get(c["match_id"])
        if m is None or (c["taux"], -c["cote"]) > (m["taux"], -m["cote"]):
            meilleur[c["match_id"]] = c
    L = sorted(meilleur.values(), key=lambda c: (-c["taux"], c["coup_d_envoi_utc"], c["domicile"]))
    for c in L:
        loc = _local(c)
        c["date"], c["heure"] = loc.strftime("%Y-%m-%d"), loc.strftime("%H:%M")
    return L


def _cote_totale(sel: list[dict[str, Any]]) -> float | None:
    return round(math.prod(c["cote"] for c in sel), 4) if sel else None


def ticket_categories(cands: list[dict[str, Any]], jour: str, maintenant: datetime, reel: dict[str, list[int]] | None = None) -> list[dict[str, Any]]:
    """Ticket 2 : Catégories de Verdict ; tous les plus de 1,5 buts, puis le meilleur de chaque marché à tour de rôle (voir CAT_*)."""
    reel = reel or {}
    def garde(mk):
        k, n = reel.get(mk, (0, 0))
        return n < CAT_REEL_N or k / n >= CAT_REEL_MIN
    jour_ok = []
    for c in cands:
        loc, ko = _local(c), _ko(c.get("coup_d_envoi_utc"))
        if c["source"] == "verdict" and loc and loc.strftime("%Y-%m-%d") == jour and loc.hour >= HEURE_MIN and ko > maintenant and garde(c["marche_cle"]):
            jour_ok.append({**c, "date": loc.strftime("%Y-%m-%d"), "heure": loc.strftime("%H:%M")})
    cle = lambda c: (-(c.get("note") if c.get("note") is not None else -1), -c["taux"], -c["cote"], c["coup_d_envoi_utc"])
    par: dict[str, list[dict]] = {}
    for c in sorted(jour_ok, key=cle):
        par.setdefault(c["marche_cle"], []).append(c)
    pris: dict[str, dict] = {}
    for c in par.pop(CAT_PLUS15, []):
        if c["match_id"] not in pris and len(pris) < CAT_MAX:
            pris[c["match_id"]] = c
    ordre = sorted(par, key=lambda mk: -max(x["taux"] for x in par[mk]))      # marchés du plus sûr (réussite d'étude) au moins sûr
    while len(pris) < CAT_MAX and any(par.values()):
        for mk in ordre:
            while par[mk] and par[mk][0]["match_id"] in pris:
                par[mk].pop(0)
            if par[mk] and len(pris) < CAT_MAX:
                c = par[mk].pop(0)
                pris[c["match_id"]] = c
    return list(pris.values())


def construire(cands: list[dict[str, Any]], maintenant: datetime, reel: dict[str, list[int]] | None = None) -> dict[str, Any]:
    auj = (maintenant + DOUALA).strftime("%Y-%m-%d")
    jour, L = auj, du_jour(cands, auj, maintenant)
    if not L:
        jour = (maintenant + DOUALA + timedelta(days=1)).strftime("%Y-%m-%d")
        L = du_jour(cands, jour, maintenant)
    rec: list[dict] = []
    for c in L:                                                # jusqu'à atteindre la cote 5 ; jamais atteinte : pas de ticket recommandé
        rec.append(c)
        if _cote_totale(rec) >= COTE_MIN_TICKET - 1e-9:
            break
    if not rec or _cote_totale(rec) < COTE_MIN_TICKET - 1e-9:
        rec = []
    tickets = []
    for i, (k, n) in enumerate(TICKETS):
        sel = L[:PAR_TICKET] if k == "accueil_1" else ticket_categories(cands, jour, maintenant, reel) if k == "accueil_2" else L[PAR_TICKET:2 * PAR_TICKET]
        if sel and _cote_totale(sel) < COTE_MIN_TICKET - 1e-9:   # cote sous 5 : pas de ticket
            sel = []
        tickets.append({"cle": k, "nom": n, "selection": sel, "cote_totale": _cote_totale(sel)})
    return {"jour": jour, "max": PAR_TICKET, "max_categories": CAT_MAX, "sources": list(NOMS.values()),
            "recommande": {"cle": "accueil_recommande", "nom": "Ticket recommandé", "cote_min": COTE_MIN_TICKET, "selection": rec, "cote_totale": _cote_totale(rec)},
            "tickets": tickets}


def _tous(d: dict[str, Any]) -> list[dict[str, Any]]:
    return [d["recommande"]] + list(d["tickets"])


def premier_coup_d_envoi(d: dict[str, Any]) -> datetime | None:
    kos = [_ko(c.get("coup_d_envoi_utc")) for t in _tous(d) for c in t.get("selection") or []]
    kos = [k for k in kos if k]
    return min(kos) if kos else None


def resultats_verdict(page: dict[str, Any] | None, cache: Path) -> dict[tuple[str, str, str], bool]:
    """Résultats des paris de Catégories des matchs terminés, ajoutés au fichier `cache` (jamais retirés : la page Verdict oublie ses vieux matchs)."""
    connus = _lire(cache) or {}
    for m in (page or {}).get("matchs") or []:
        if m.get("statut") != "termine":
            continue
        for p in (m.get("categories") or {}).get("paris") or []:
            if p.get("gagne") is not None:
                connus[f"{m['match_id']}|{p['marche']}"] = bool(p["gagne"])
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(connus, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return {("verdict", *k.split("|", 1)): v for k, v in connus.items()}


def resultats() -> dict[tuple[str, str, str], bool]:
    """(moteur, match_id, marché) -> gagné, d'après les lignes « resultat » des journaux d'Élites, Sigma et Sigma Europe, et la page Verdict."""
    out = resultats_verdict(_lire(SOURCES["verdict"] / FICHIER["verdict"]), DOSSIER / RES_VERDICT)
    for src, dossier in SOURCES.items():
        j = dossier / "journal.jsonl"
        if src == "verdict":
            continue
        if not j.exists():
            continue
        for l in j.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            x = json.loads(l)
            if x.get("type") == "resultat":
                out[(src, str(x["match_id"]), x.get("marche") or "victoire_domicile")] = bool(x["gagne"])
    return out


def bilan(histo: Path, avant: str, res: dict[tuple[str, str, str], bool]) -> dict[str, dict[str, Any]]:
    """Par ticket (clé) : tickets réglés (tous leurs matchs réglés), gagnés, paris réglés, rendement moyen pour une mise de 1."""
    B: dict[str, dict] = {}
    for f in sorted(histo.glob("*.json")) if histo.exists() else []:
        if f.stem >= avant:
            continue
        d = _lire(f)
        for t in _tous(d) if d else []:
            sel = t.get("selection") or []
            if not sel:
                continue
            b = B.setdefault(t["cle"], {"tickets": 0, "gagnes": 0, "paris": 0, "paris_gagnes": 0, "gain": 0.0})
            r = [res.get((c["source"], c["match_id"], c["marche_cle"])) for c in sel]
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
    reel: dict[str, list[int]] = {}
    if sources is SOURCES:                                     # vraie réussite des marchés de Catégories (résultats gardés de Verdict)
        for (src, _mid, mk), g in resultats_verdict(pages.get("verdict"), dossier / RES_VERDICT).items():
            reel.setdefault(mk, [0, 0])
            reel[mk][0] += g
            reel[mk][1] += 1
    d = construire(candidats(pages), maintenant, reel)
    ancien = _lire(histo / f"{d['jour']}.json")
    pk = premier_coup_d_envoi(ancien) if ancien else None
    if ancien and pk and pk <= maintenant:                    # premier match commencé : le ticket du jour est gelé, on ne le réécrit plus
        d = ancien
    else:
        d["genere_le"] = maintenant.isoformat(timespec="seconds")
        histo.mkdir(parents=True, exist_ok=True)
        (histo / f"{d['jour']}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pk = premier_coup_d_envoi(d)
    B = bilan(histo, (maintenant + DOUALA).strftime("%Y-%m-%d"), resultats() if sources is SOURCES else {})
    out = {**d, "gele": bool(pk and pk <= maintenant), "recommande": {**d["recommande"], "bilan": B.get("accueil_recommande")},
           "tickets": [{**t, "bilan": B.get(t["cle"])} for t in d["tickets"]]}
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "tickets_accueil.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = pipeline()
    print(f"accueil : tickets du {o['jour']} ; recommandé {len(o['recommande']['selection'])} matchs (cote {o['recommande']['cote_totale']}), "
          + ", ".join(f"{t['cle']} {len(t['selection'])}" for t in o["tickets"]))
