"""Pronostics des moteurs (Patrick, 20/12/2026) : « ce que chaque moteur fait de mieux », la méthode appliquée à la main le 20/12/2026.

1. Spécialités : pour chaque marché (code commun, `marches.canon`), le bilan RÉEL de chaque moteur et onglet sur ce marché : ses paris gelés
   avant le coup d'envoi, matchs terminés, cote BetPawa de 1,26 ou plus. La meilleure source d'un marché = la plus haute borne basse de
   l'intervalle de Wilson à 95 % (la réussite qu'on peut garantir avec ce nombre de paris : 9 sur 9 ne vaut pas 228 sur 302 par défaut).
   Un marché n'est proposé que si la réussite réelle de sa meilleure source DÉPASSE 70 % (`reussite_min`, le seuil de Pat sélection et de
   l'onglet Étude d'Analyse Verdict) ET si sa borne de Wilson dépasse 50 % (la majorité de paris gagnés est sûre : 1 sur 1 ou 3 sur 4 ne
   prouvent rien) : les marchés faibles partout ne sont jamais proposés.
2. Candidats : les pronostics à venir de la MEILLEURE source de leur marché seulement, cote de 1,26 ou plus.
3. Règles d'ARCHETYPE déjà décidées par Patrick, appliquées au marché qu'elles concernent :
   - moins de 3,5 buts : le match doit avoir passé le filtre de l'onglet Robustes de Pat sélection (`pat_selection.robuste.filtre_moins35`,
     Patrick 14/12/2026 : l'équipe qui reçoit marque 1,4 but ou moins à domicile ET celle qui se déplace est attendue à 1,3 but ou moins) ;
   - X1, X2, X1 + plus de 1,5, X1 + moins de 4,5 : avance au classement de +1,0 point par match au moins pour l'équipe soutenue
     (`pat_selection.classement.decision`, règle unique de Patrick du 16/12/2026).
4. Vérification au même lieu : le pari rejoué sur les matchs de la saison de l'équipe qui reçoit à domicile et de celle qui se déplace à
   l'extérieur. 4 matchs minimum de chaque côté (règle de Patrick du 07/11/2026). Le pari doit être passé dans la MAJORITÉ des matchs de
   CHAQUE équipe (plus de la moitié) : un côté qui dit le contraire du pari le fait écarter.
5. Un pari par match : celui de la source la plus sûre (borne de Wilson), puis le mieux vérifié au même lieu."""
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


def specialites(paris: list[dict[str, Any]], sc: dict[str, tuple[int, int]], cote_min: float) -> dict[tuple[str, str], dict[str, Any]]:
    """(source, marché) -> bilan réel : paris gelés avant le coup d'envoi, matchs terminés, cote >= cote_min."""
    B: dict[tuple[str, str], dict[str, Any]] = {}
    for p in paris:
        s = sc.get(p["match_id"])
        if s is None or p["cote"] is None or p["cote"] < cote_min - 1e-9:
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


def evaluer(x: dict[str, Any], candidats: list[dict[str, Any]], meilleurs: dict[str, dict[str, Any]], robustes: dict[str, dict[str, Any]],
            P: dict[str, Any], Pc: dict[str, Any]) -> dict[str, Any]:
    """Un match : les pronostics de la meilleure source de chaque marché, passés aux règles et à la vérification au même lieu.
    -> {"pari": le meilleur pari retenu ou None, "ecartes": [paris écartés avec la raison]}."""
    dom, ext, mid = x["domicile"], x["exterieur"], str(x.get("match_id"))
    H, A = matchs_au_lieu(x, "equipe_dom", True), matchs_au_lieu(x, "equipe_ext", False)
    retenus, ecartes, vus = [], [], set()
    for c in candidats:
        mk = c["marche"]
        best = meilleurs.get(mk)
        if not best or best["source"] != c["source"] or mk in vus:
            continue
        vus.add(mk)
        if c["cote"] is None or c["cote"] < P["cote_min"] - 1e-9:
            continue
        pari = {"marche": mk, "libelle": MK.libelle(mk, dom, ext), "famille": MK.famille(mk), "cote": c["cote"], "source": c["source"],
                "bilan_source": {k: best["bilan"][k] for k in ("gagnes", "paris", "reussite", "borne", "du", "au")}}
        regles = [r for r in (regle_classement(x, mk, Pc), regle_moins35(mid, mk, robustes)) if r]
        v = MK.au_meme_lieu(mk, H, A)
        pari.update(regles=regles, meme_lieu=v)
        raison = None
        refus = [r for r in regles if not r["passe"]]
        if refus:
            raison = f"règle « {refus[0]['regle']} » non remplie" + (f" ({refus[0]['raison']})" if refus[0].get("raison") else "")
        elif v["dom"]["joues"] < P["n_min_lieu"] or v["ext"]["joues"] < P["n_min_lieu"]:
            raison = f"moins de {P['n_min_lieu']} matchs au même lieu ({v['dom']['joues']} et {v['ext']['joues']})"
        elif not (v["dom"]["passe"] * 2 > v["dom"]["joues"] and v["ext"]["passe"] * 2 > v["ext"]["joues"]):
            raison = (f"la majorité des matchs ne va pas dans le sens du pari ({v['dom']['passe']}/{v['dom']['joues']} à domicile, "
                      f"{v['ext']['passe']}/{v['ext']['joues']} à l'extérieur)")
        if raison:
            ecartes.append({**pari, "raison": raison})
            continue
        extra = []
        for r in regles:
            if r["regle"] == "avance au classement":
                extra.append(f"Avance au classement : {r['avance']:+.1f} point par match pour l'équipe soutenue (il en faut {r['avance_min']:+.1f}).".replace(".", ","))
            else:
                extra.append(f"Filtre de Robustes passé : {dom} marque {r['dom_marque']} but par match à domicile, {ext} est attendu à {r['ext_attendus']} but.".replace(".", ","))
        pari["constat"] = constat(mk, dom, ext, v, extra)
        pari["meme_lieu_min"] = round(min(v["dom"]["passe"] / v["dom"]["joues"], v["ext"]["passe"] / v["ext"]["joues"]), 4)
        retenus.append(pari)
    retenus.sort(key=lambda p: (-p["bilan_source"]["borne"], -p["meme_lieu_min"], -p["bilan_source"]["paris"]))
    return {"pari": retenus[0] if retenus else None, "autres": retenus[1:3], "ecartes": ecartes}


def contexte(maintenant: datetime | None = None, P: dict[str, Any] | None = None) -> dict[str, Any]:
    """Tout ce qu'il faut pour évaluer les matchs : pronostics gelés, scores, spécialités, meilleures sources, filtre de Robustes."""
    P = P or charger()
    paris = SRC.tous()
    sc = scores()
    B = specialites(paris, sc, P["cote_min"])
    with open(os.path.join(RACINE, "data", "pat_selection", "parametres.json"), encoding="utf-8") as f:
        V = json.load(f)["variantes"]
    Pc = V["classement"] if isinstance(V, dict) else next(v for v in V if v.get("cle") == "classement")
    maintenant = maintenant or datetime.now(timezone.utc)
    actives = {(p["source"], p["marche"]) for p in paris if p["match_id"] not in sc and (SRC._t(p["coup_d_envoi_utc"]) or maintenant) > maintenant}
    return {"P": P, "paris": paris, "scores": sc, "specialites": B, "meilleurs": meilleures(B, actives, P["reussite_min"]), "robustes": robustes_moins35(), "Pc": Pc,
            "maintenant": maintenant}
