"""Pronostics des moteurs (Patrick, 20/12/2026) : « ce que chaque moteur fait de mieux », EXACTEMENT la procédure suivie à la main les 19 et
20/12/2026 pour composer ses tickets (Patrick : « il faut vraiment que la création de la nouvelle page respecte intégralement la procédure »).

1. Spécialités : pour chaque marché (code commun, `marches.canon`), le bilan RÉEL de chaque moteur et onglet sur ce marché : ses paris gelés
   avant le coup d'envoi, matchs terminés, cote BetPawa de 1,26 ou plus.
2. Candidats : les pronostics gelés à venir de LA source la plus sûre de leur marché (« quel est le meilleur moteur ou onglet pour ce
   marché en terme de réussite », procédure du 20/12/2026) : plus haute borne basse de Wilson à 95 %, réussite réelle au-dessus de 70 %
   (`reussite_min`, seuil de Pat sélection et de l'onglet Étude), borne au-dessus de 50 % (1 sur 1 ne prouve rien), source qui propose encore
   ce marché. Chaque source est comptée à sa propre cote : 1,26, et 1,24 pour le plus de 1,5 buts (onglet Catégories, Patrick 24/11/2026).
3. Règles d'ARCHETYPE déjà décidées par Patrick, appliquées au marché qu'elles concernent :
   - moins de 3,5 buts : le match doit avoir passé le filtre de l'onglet Robustes de Pat sélection (`pat_selection.robuste.filtre_moins35`,
     Patrick 14/12/2026 : l'équipe qui reçoit marque 1,4 but ou moins à domicile ET celle qui se déplace est attendue à 1,3 but ou moins) ;
   - X1, X2, X1 + plus de 1,5, X1 + moins de 4,5 : avance au classement de +1,0 point par match au moins pour l'équipe soutenue
     (`pat_selection.classement.decision`, règle unique de Patrick du 16/12/2026).
4. Vérification au même lieu : le pari rejoué sur les matchs de la saison de l'équipe qui reçoit à domicile et de celle qui se déplace à
   l'extérieur. 4 matchs minimum de chaque côté (règle de Patrick du 07/11/2026). Le pari doit être passé dans la MAJORITÉ des matchs de
   CHAQUE équipe (plus de la moitié).
5. Absents (blessés, suspendus) : lus sur FotMob pour chaque match de la page (`renseignements`, onglet suivi « moteurs ») et affichés sur la
   carte ; FotMob ne dit pas qui est titulaire, la décision reste à Patrick.
6. Fiabilité : classement par la part de l'équipe la MOINS favorable au même lieu (le classement « solides / fragiles » du 20/12/2026). Le
   seuil des solides est APPRIS sur les vrais paris gelés (`apprendre_seuil` : la plus haute borne de Wilson), jamais posé à la main. Seuls
   les solides sont proposés ; un pari par match, le plus fiable."""
from __future__ import annotations

import glob
import gzip
import json
import math
import os
from datetime import datetime, timezone
from typing import Any

from . import marches as MK
from . import sources as SRC

RACINE = SRC.RACINE
PARAMETRES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parametres.json")
AVANCE = {"1N": "dc_x1", "N2": "dc_x2", "1N&total_plus_1.5": "x1_plus15", "1N&total_moins_4.5": "x1_moins45"}   # marchés de la règle du classement


def charger() -> dict[str, Any]:
    with open(PARAMETRES, encoding="utf-8") as f:
        return json.load(f)


def wilson(k: int, n: int, z: float = 1.96) -> float:
    if n <= 0:
        return 0.0
    p = k / n; d = 1 + z * z / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def scores(dossier: str | None = None) -> dict[str, tuple[int, int]]:
    """Scores finaux connus de l'archive de test (tous les jours collectés)."""
    out = {}
    for f in glob.glob(os.path.join(dossier or os.path.join(SRC.DATA, "archive_test"), "*.json.gz")):
        try:
            d = json.load(gzip.open(f))
        except (OSError, ValueError):
            continue
        for mid, m in d.items():
            s = m.get("score") or {}
            if s.get("buts_dom") is not None and s.get("buts_ext") is not None:
                out[str(mid)] = (int(s["buts_dom"]), int(s["buts_ext"]))
    return out


def cote_min_de(P: dict[str, Any], marche: str) -> float:
    """Cote minimale du marché : 1,26 ; 1,24 pour le plus de 1,5 buts (décision de Patrick du 24/11/2026 pour l'onglet Catégories)."""
    return (P.get("cote_min_marche") or {}).get(marche, P["cote_min"])


def specialites(paris: list[dict[str, Any]], sc: dict[str, tuple[int, int]], P: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    """(source, marché) -> bilan réel : paris gelés avant le coup d'envoi, matchs terminés, cote >= cote minimale du marché."""
    B: dict[tuple[str, str], dict[str, Any]] = {}
    for p in paris:
        s = sc.get(p["match_id"])
        if s is None or p["cote"] is None or p["cote"] < cote_min_de(P, p["marche"]) - 1e-9:
            continue
        g = MK.gagne(p["marche"], *s)
        if g is None:
            continue
        b = B.setdefault((p["source"], p["marche"]), {"gagnes": 0, "paris": 0, "du": "9999", "au": "0000"})
        b["gagnes"] += int(g); b["paris"] += 1
        j = str(p["coup_d_envoi_utc"])[:10]; b["du"] = min(b["du"], j); b["au"] = max(b["au"], j)
    for b in B.values():
        b["reussite"] = round(b["gagnes"] / b["paris"], 4)
        b["borne"] = round(wilson(b["gagnes"], b["paris"]), 4)
    return B


def meilleures(B: dict[tuple[str, str], dict[str, Any]], actives: set[tuple[str, str]] | None = None,
               reussite_min: float = 0.0) -> dict[str, dict[str, Any]]:
    """marché -> {source, bilan} : la source à la plus haute borne de Wilson (à égalité : plus de paris). `actives` = couples (source, marché)
    qui proposent encore ce marché sur un match à venir : une source qui ne le propose plus ne bloque pas les autres."""
    out: dict[str, dict[str, Any]] = {}
    for (src, mk), b in B.items():
        if actives is not None and (src, mk) not in actives:
            continue
        if b["reussite"] <= reussite_min + 1e-9:                 # la réussite réelle doit DÉPASSER le seuil (règle de Pat sélection et de l'onglet Étude)
            continue
        if b["borne"] <= 0.5 + 1e-9:                             # et la majorité doit être sûre (borne de Wilson au-dessus de 50 %) : 1 sur 1 ne prouve rien
            continue
        cle = (b["borne"], b["paris"])
        if mk not in out or cle > (out[mk]["bilan"]["borne"], out[mk]["bilan"]["paris"]):
            out[mk] = {"source": src, "bilan": b}
    return out


def matchs_au_lieu(x: dict[str, Any], eq: str, domicile: bool) -> list[dict[str, Any]]:
    """Matchs de la saison en cours, joués AVANT le match, au lieu demandé (assemblage d'Analyse Verdict, sinon collecte Matchendirect)."""
    import verif_pronostic as VP
    a = x.get("assemblage") or {}
    saison = a.get("saison_football_data")
    L = [m for m in (a.get(eq) or {}).get("matchs") or [] if VP.de_la_saison(m, saison)]
    if not L:
        L = [m for m in (x.get(eq) or {}).get("matchs") or [] if m.get("saison") in (None, "2627")]
    return sorted([m for m in L if m.get("date") and m["date"] < str(x.get("date")) and bool(m.get("domicile")) == domicile
                   and m.get("buts_marques") is not None and m.get("buts_encaisses") is not None], key=lambda m: m["date"])


def regle_classement(x: dict[str, Any], marche: str, Pc: dict[str, Any]) -> dict[str, Any] | None:
    """Avance au classement (Pat sélection, onglet Classement) pour les marchés qu'elle concerne ; None sinon."""
    if marche not in AVANCE:
        return None
    from pat_selection import classement as PC
    d = PC.decision(AVANCE[marche], PC.classement(x), Pc)
    return {"regle": "avance au classement", "passe": bool(d["passe"]), "avance": d.get("avance"), "avance_min": d.get("avance_min"),
            "raison": d.get("raison")}


def regle_moins35(mid: str, marche: str, robustes: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if marche != "total_moins_3.5":
        return None
    f = robustes.get(mid)
    return {"regle": "filtre moins de 3,5 de Robustes", "passe": bool(f and f.get("passe")),
            **({"dom_marque": f.get("dom_marque"), "ext_attendus": f.get("ext_attendus")} if f else {"raison": "match non retenu par le filtre de Robustes"})}


def robustes_moins35() -> dict[str, dict[str, Any]]:
    """Décision du filtre moins de 3,5 de l'onglet Robustes, gelée par match (dernière fiche avant le coup d'envoi)."""
    L = [l for l in SRC._lignes("pat_selection/robustes/journal*.jsonl") if l.get("type") == "pronostic"]
    out = {}
    for mid, (ko, f, gele) in SRC._derniers((l["match_id"], l["gele_le"], l["fiche"].get("coup_d_envoi_utc"), l["fiche"]) for l in L).items():
        for p in f.get("paris") or []:
            if p.get("marche") == "moins35" and isinstance(p.get("filtre_moins35"), dict):
                out[str(mid)] = p["filtre_moins35"]
    return out


def constat(marche: str, dom: str, ext: str, v: dict[str, dict], extra: list[str]) -> str:
    """Phrase simple : attaque et défense de chaque équipe à son lieu, et combien de fois le pari aurait gagné."""
    d, e = v["dom"], v["ext"]
    fr = lambda z: "—" if z is None else f"{z:.1f}".replace(".", ",")
    t = (f"{dom} marque {fr(d['marques'])} but et en encaisse {fr(d['encaisses'])} par match à domicile ; "
         f"{ext} marque {fr(e['marques'])} but et en encaisse {fr(e['encaisses'])} par match à l'extérieur. "
         f"Ce pari aurait gagné {d['passe']} fois sur {d['joues']} dans les matchs de {dom} à domicile et {e['passe']} fois sur {e['joues']} "
         f"dans ceux de {ext} à l'extérieur.")
    return t + ("" if not extra else " " + " ".join(extra))


def specialistes(B: dict[tuple[str, str], dict[str, Any]], reussite_min: float,
                 actives: set[tuple[str, str]] | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    """(source, marché) -> bilan, pour LA source la plus sûre de chaque marché (procédure du 20/12/2026 : « quel est le meilleur moteur ou
    onglet pour ce marché en terme de réussite » ; Patrick, 20/12/2026 : le plus de 1,5 buts est plus stable sur l'onglet Catégories).
    Plus sûre = plus haute borne de Wilson à 95 % (à égalité : plus de paris), parmi les sources qui dépassent `reussite_min` et 50 % de borne
    (et, si `actives` est donné, qui proposent encore ce marché sur un match à venir)."""
    meilleur: dict[str, tuple[str, dict[str, Any]]] = {}
    for (src, mk), b in B.items():
        if b["reussite"] <= reussite_min + 1e-9 or b["borne"] <= 0.5 + 1e-9 or (actives is not None and (src, mk) not in actives):
            continue
        o = meilleur.get(mk)
        if o is None or (b["borne"], b["paris"]) > (o[1]["borne"], o[1]["paris"]):
            meilleur[mk] = (src, b)
    return {(src, mk): b for mk, (src, b) in meilleur.items()}


def exclu(marche: str, P: dict[str, Any]) -> bool:
    """Marché écarté par Patrick, seul ou dans un combiné (« pas de match nul + moins de 4,5 » est écarté avec « pas de match nul ») ;
    `prefixes_exclus` : familles entières (« hcp_ » : handicaps ±1,5, Patrick 20/12/2026 : introuvables sur sa page BetPawa)."""
    ex, pre = set(P.get("marches_exclus") or []), tuple(P.get("prefixes_exclus") or [])
    return marche in ex or any(m in ex or (pre and m.startswith(pre)) for m in marche.split("&"))


def choisir_sources(B: dict[tuple[str, str], dict[str, Any]], P: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    """Les sources de la page : la plus sûre de chaque marché (`specialistes`), sans les marchés écartés par Patrick (`marches_exclus`, 20/12/2026 :
    plus de 2,5 buts, les deux équipes marquent, pas de match nul), et les marchés pris TELS QUELS chez leur source (`tels_quels`, 20/12/2026 :
    le plus de 1,5 buts de l'onglet Catégories, comme l'étoile en or de Robustes du 13/12/2026)."""
    tq = P.get("tels_quels") or {}
    specs = specialistes({k: b for k, b in B.items() if not exclu(k[1], P) and k[1] not in tq}, P["reussite_min"])
    vide = {"gagnes": 0, "paris": 0, "reussite": 0.0, "borne": 0.0, "du": None, "au": None}
    for mk, src in tq.items():
        if not exclu(mk, P):
            specs[(src, mk)] = B.get((src, mk)) or dict(vide)
    return specs


def verifier(x: dict[str, Any], c: dict[str, Any], b: dict[str, Any], robustes: dict[str, dict[str, Any]], P: dict[str, Any],
             Pc: dict[str, Any], H: list[dict] | None = None, A: list[dict] | None = None) -> dict[str, Any]:
    """Un pronostic d'une source spécialiste passé aux étapes 3 et 4 : règles d'ARCHETYPE du marché, puis vérification au même lieu.
    -> le pari avec `raison` (None s'il passe), `regles`, `meme_lieu`, `meme_lieu_min` (part de l'équipe la moins favorable)."""
    dom, ext, mid, mk = x["domicile"], x["exterieur"], str(x.get("match_id")), c["marche"]
    H = matchs_au_lieu(x, "equipe_dom", True) if H is None else H
    A = matchs_au_lieu(x, "equipe_ext", False) if A is None else A
    pari = {"marche": mk, "libelle": MK.libelle(mk, dom, ext), "famille": MK.famille(mk), "cote": c["cote"], "source": c["source"],
            "bilan_source": {k: b[k] for k in ("gagnes", "paris", "reussite", "borne", "du", "au")}}
    regles = [r for r in (regle_classement(x, mk, Pc), regle_moins35(mid, mk, robustes)) if r]
    v = MK.au_meme_lieu(mk, H, A)
    pari.update(regles=regles, meme_lieu=v, raison=None)
    refus = [r for r in regles if not r["passe"]]
    if refus:
        pari["raison"] = f"règle « {refus[0]['regle']} » non remplie" + (f" ({refus[0]['raison']})" if refus[0].get("raison") else "")
    elif v["dom"]["joues"] < P["n_min_lieu"] or v["ext"]["joues"] < P["n_min_lieu"]:
        pari["raison"] = f"moins de {P['n_min_lieu']} matchs au même lieu ({v['dom']['joues']} et {v['ext']['joues']})"
    elif not (v["dom"]["passe"] * 2 > v["dom"]["joues"] and v["ext"]["passe"] * 2 > v["ext"]["joues"]):
        pari["raison"] = (f"la majorité des matchs ne va pas dans le sens du pari ({v['dom']['passe']}/{v['dom']['joues']} à domicile, "
                          f"{v['ext']['passe']}/{v['ext']['joues']} à l'extérieur)")
    if v["dom"]["joues"] and v["ext"]["joues"]:
        pari["meme_lieu_min"] = round(min(v["dom"]["passe"] / v["dom"]["joues"], v["ext"]["passe"] / v["ext"]["joues"]), 4)
    return pari


def evaluer(x: dict[str, Any], candidats: list[dict[str, Any]], specs: dict[tuple[str, str], dict[str, Any]], robustes: dict[str, dict[str, Any]],
            P: dict[str, Any], Pc: dict[str, Any], seuil: float | None = None) -> dict[str, Any]:
    """Un match, la procédure complète (étapes 2 à 6 de l'en-tête).
    -> {"pari": le pari solide retenu ou None, "autres": autres pronostics solides, "fragiles": pronostics qui passent tout sauf le seuil de
    fiabilité, "ecartes": pronostics écartés avec la raison}."""
    dom, ext = x["domicile"], x["exterieur"]
    seuil = P.get("seuil_solide") if seuil is None else seuil
    H, A = matchs_au_lieu(x, "equipe_dom", True), matchs_au_lieu(x, "equipe_ext", False)
    tq = P.get("tels_quels") or {}
    par_marche: dict[str, tuple[dict, dict]] = {}
    for c in candidats:                                       # étape 2 : sources spécialistes du marché, cote 1,26 ou plus
        b = specs.get((c["source"], c["marche"]))
        if not b or exclu(c["marche"], P) or c["cote"] is None or c["cote"] < cote_min_de(P, c["marche"]) - 1e-9:
            continue
        o = par_marche.get(c["marche"])
        if o is None or (b["borne"], b["paris"]) > (o[1]["borne"], o[1]["paris"]):   # même pari chez plusieurs sources : une seule fois,
            par_marche[c["marche"]] = (c, b)                                           # celle au meilleur bilan (le nombre ne compte pas)
    solides, fragiles, ecartes = [], [], []
    for c, b in par_marche.values():
        pari = verifier(x, c, b, robustes, P, Pc, H, A)
        raison = pari.pop("raison")
        if tq.get(c["marche"]) == c["source"]:                # pris tel quel : la source a déjà sa propre règle au même lieu ; les chiffres
            pari["tel_quel"] = True                           # au même lieu restent affichés comme justification
            pari.setdefault("meme_lieu_min", 0.0)
            pari["constat"] = constat(c["marche"], dom, ext, pari["meme_lieu"], [])
            solides.append(pari)
            continue
        if raison is not None:
            ecartes.append({**pari, "raison": raison})
            continue
        extra = []
        for r in pari["regles"]:
            if r["regle"] == "avance au classement":
                extra.append(f"Avance au classement : {r['avance']:+.1f} point par match pour l'équipe soutenue (il en faut {r['avance_min']:+.1f}).".replace(".", ","))
            else:
                extra.append(f"Filtre de Robustes passé : {dom} marque {r['dom_marque']} but par match à domicile, {ext} est attendu à {r['ext_attendus']} but.".replace(".", ","))
        pari["constat"] = constat(c["marche"], dom, ext, pari["meme_lieu"], extra)
        (solides if seuil is None or pari["meme_lieu_min"] >= seuil - 1e-9 else fragiles).append(pari)
    cle = lambda p: (not p.get("tel_quel"), -p["meme_lieu_min"], -p["bilan_source"]["borne"], -p["bilan_source"]["paris"])   # étape 6 : le plus
                                                                                    # fiable d'abord (un marché pris tel quel passe devant)
    solides.sort(key=cle); fragiles.sort(key=cle)
    return {"pari": solides[0] if solides else None, "autres": solides[1:3], "fragiles": fragiles, "ecartes": ecartes}


def apprendre_seuil(paris: list[dict[str, Any]], sc: dict[str, tuple[int, int]], specs: dict[tuple[str, str], dict[str, Any]],
                    archive: dict[str, dict[str, Any]], robustes: dict[str, dict[str, Any]], P: dict[str, Any], Pc: dict[str, Any]) -> dict[str, Any]:
    """Étape 6, seuil de fiabilité APPRIS sur les vrais paris gelés (aucune constante posée à la main) : tous les pronostics gelés des sources
    spécialistes, matchs terminés, qui passent les étapes 2 à 4 (un par match et par marché). Pour chaque seuil possible sur la part de
    l'équipe la moins favorable au même lieu, la réussite réelle des paris au-dessus ; seuil retenu = la plus haute borne de Wilson."""
    vus: dict[tuple[str, str], tuple[dict, dict]] = {}
    tq = P.get("tels_quels") or {}
    for c in paris:
        b = specs.get((c["source"], c["marche"]))
        if not b or c["marche"] in tq or c["match_id"] not in sc or c["match_id"] not in archive or c["cote"] is None or c["cote"] < cote_min_de(P, c["marche"]) - 1e-9:
            continue
        k = (c["match_id"], c["marche"]); o = vus.get(k)
        if o is None or (b["borne"], b["paris"]) > (o[1]["borne"], o[1]["paris"]):
            vus[k] = (c, b)
    obs = []
    for (mid, mk), (c, b) in vus.items():
        pari = verifier(archive[mid], c, b, robustes, P, Pc)
        g = MK.gagne(mk, *sc[mid])
        if pari["raison"] is None and g is not None:
            obs.append((pari["meme_lieu_min"], bool(g), mid, str(c.get("coup_d_envoi_utc") or "")[:10]))
    if not obs:
        return {"seuil": None, "paris": 0}
    meilleur = None
    for t in sorted({o[0] for o in obs}):
        B = [o[1] for o in obs if o[0] >= t - 1e-9]
        w = wilson(sum(B), len(B))
        if meilleur is None or w > meilleur["borne"] + 1e-12:
            meilleur = {"seuil": t, "paris": len(B), "gagnes": sum(B), "borne": round(w, 4), "reussite": round(sum(B) / len(B), 4)}
    tous = [o[1] for o in obs]
    au_dessus = [o for o in obs if o[0] >= meilleur["seuil"] - 1e-9]
    jours = sorted(o[3] for o in obs if o[3])
    meilleur.update(matchs=len({o[2] for o in au_dessus}), tous_paris=len(tous), tous_gagnes=sum(tous), tous_reussite=round(sum(tous) / len(tous), 4),
                    tous_matchs=len({o[2] for o in obs}), du=jours[0] if jours else None, au=jours[-1] if jours else None)
    return meilleur


def contexte(maintenant: datetime | None = None, P: dict[str, Any] | None = None, archive: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Tout ce qu'il faut pour évaluer les matchs : pronostics gelés, scores, spécialités, sources spécialistes, filtre de Robustes, seuil appris."""
    P = dict(P or charger())
    paris = SRC.tous()
    sc = scores()
    B = specialites(paris, sc, P)
    with open(os.path.join(RACINE, "data", "pat_selection", "parametres.json"), encoding="utf-8") as f:
        V = json.load(f)["variantes"]
    Pc = V["classement"] if isinstance(V, dict) else next(v for v in V if v.get("cle") == "classement")
    maintenant = maintenant or datetime.now(timezone.utc)
    specs = choisir_sources(B, P)                       # pas de filtre « source active » : les sources lues sont toutes en service
                                                        # (Top 20 supprimé exclu dans sources.py) ; un jour sans pronostic de la
                                                        # meilleure source = aucun pari sur ce marché ce jour-là
    rob = robustes_moins35()
    if archive is None:
        from pat_selection.suivi import charger_archive
        archive = charger_archive()
    S = apprendre_seuil(paris, sc, specs, archive, rob, P, Pc)
    P["seuil_solide"] = S["seuil"]
    return {"P": P, "paris": paris, "scores": sc, "specialites": B, "specs": specs, "robustes": rob, "Pc": Pc, "seuil": S,
            "archive": archive, "maintenant": maintenant}
