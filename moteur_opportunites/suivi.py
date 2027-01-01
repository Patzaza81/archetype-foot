"""Suivi du moteur Opportunités (Patrick, 01/01/2027), page `pronostics_opportunites.html`.
Usage : python -m moteur_opportunites.suivi [pipeline|page]

Chaque match analysé est gelé AVANT le coup d'envoi (`data/opportunites/journal_AAAA-MM.jsonl`, ajout seul) avec son pari, ou la raison de l'absence de
pari, et tous les scénarios remplis. Résultats réels réglés ensuite ; page `data/opportunites/pronostics.json`. Autonome."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from moteur_moteurs.suivi import bilan
from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, charger_archive, derniers_pronostics
from . import regle as R

DOSSIER = Path(RM.RACINE) / "data" / "opportunites"
JOURNAL, PAGE = DOSSIER / "journal.jsonl", DOSSIER / "pronostics.json"
JOURS_REGLES_AFFICHES = 7


def fiche(x: dict[str, Any], e: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": [{k: a[k] for k in ("marche", "libelle", "cote", "chance")} for a in e["autres"]],
            "scenarios": e["scenarios"], "raison": e["raison"], "version": S["version"], **({"leger": [e["leger"]]} if e["leger"] else {})}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["source"], p.get("scenario_id")) for p in f["paris"]],
                       [(s["id"], s["cote"]) for s in f["scenarios"]], f.get("raison"), f.get("version"),
                       *[(p["marche"], p["cote"], p["scenario_id"]) for p in f.get("leger") or []]])


def vue_legere(lignes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Le journal vu par l'onglet « Filtre léger » : deux conditions sur trois AU MOINS. Un pari qui remplit les trois est donc dans les deux onglets
    (Patrick, 01/01/2027) ; `leger` n'est gelé que pour les matchs sans pari au filtre resserré."""
    return [{**l, "paris": l.get("leger") or l["paris"]} if l["type"] == "resultat" else {**l, "fiche": {**l["fiche"], "paris": l["fiche"].get("leger") or l["fiche"]["paris"]}}
            for l in lignes]


def paris_scenarios(lignes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tous les scénarios remplis, gelés avant le coup d'envoi, avec leur résultat réel."""
    gels = derniers_pronostics(lignes)
    return [s for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for s in l.get("scenarios") or []]


def geler(maintenant: datetime, journal: Path, archive: dict, S: dict, C: dict, cartes: dict | None = None) -> int:
    lignes = _lire(journal); cartes = cartes or {}
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    nouveaux = []
    for x in archive.values():
        mid, ko = str(x.get("match_id")), _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        f = fiche(x, R.evaluer(x, C, S), S)
        if mid in cartes and (f["paris"] or f.get("leger")):
            f["vf"] = cartes[mid]
        d = dernier.get(mid)
        if d is not None and _cle(d) == _cle(f) and not ("vf" in f and mid not in vf_connu):
            continue
        if "vf" in f:
            if mid in vf_connu and _json(vf_connu[mid]) == _json(f["vf"]):
                del f["vf"]
            else:
                vf_connu[mid] = f["vf"]
        nouveaux.append({"type": "pronostic", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"), "commit": _commit(), "fiche": f})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def resultats(journal: Path, sc: dict[str, tuple[int, int]]) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}; nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]
        if mid in faits or mid not in sc or not (f["paris"] or f["scenarios"] or f.get("leger")):
            continue
        h, a = sc[mid]
        regle = lambda P: [{"marche": p["marche"], "cote": p["cote"], "source": p["source"], "chance": p["chance"], "gagne": MK.gagne(p["marche"], h, a)} for p in P]
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a], "paris": regle(f["paris"]), **({"leger": regle(f["leger"])} if f.get("leger") else {}),
                         "scenarios": [{**s, "gagne": MK.gagne(s["marche"], h, a)} for s in f["scenarios"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def listes(maintenant: datetime, lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Matchs à venir, en cours et réglés d'un onglet, avec son bilan réel."""
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    gels, vf = derniers_pronostics(lignes), cartes_effectives(lignes)
    a_venir, en_cours, reglees = [], [], []
    for mid, l in tous.items():
        lg = gels.get(mid) or l; f = {k: v for k, v in lg["fiche"].items() if k != "leger"}
        if "vf" not in f and id(lg) in vf:
            f["vf"] = vf[id(lg)]
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or not f["paris"]:
            continue
        if mid in res:
            if ko >= maintenant - timedelta(days=JOURS_REGLES_AFFICHES):
                g = {p["marche"]: p["gagne"] for p in res[mid]["paris"]}
                reglees.append({**f, "score": res[mid]["score"], "paris": [{**p, "resultat": "WIN" if g.get(p["marche"]) else "LOSS"} for p in f["paris"]]})
        elif ko > maintenant:
            a_venir.append(f)
        elif ko > maintenant - timedelta(hours=6):
            en_cours.append(f)
    tri = lambda f: (str(f.get("coup_d_envoi_utc")), f["domicile"])   # par jour et par heure ; la note ne change pas l'ordre (Patrick, 01/01/2027)
    B = bilan(lignes)
    regles = [p for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"] if p.get("gagne") is not None]
    if regles:
        B["tout"]["attendus"] = round(sum(p["chance"] for p in regles), 1)
    return {"bilan": B, "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}


def page(maintenant: datetime, journal: Path = JOURNAL, sortie: Path = PAGE, S: dict | None = None) -> dict[str, Any]:
    S = S or R.charger(); lignes = _lire(journal); J = R.bilan_scenarios(paris_scenarios(lignes), S); LG = S.get("leger") or {"marches": {}}
    nom = lambda m: MK.libelle(m, "L'équipe qui reçoit", "L'équipe qui se déplace"); noms = {m: nom(m) for m in {s["marche"] for s in S["scenarios"]}}
    derniers = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    out = {"genere_le": maintenant.isoformat(timespec="seconds"), "version": S["version"], "matchs_historiques": S["matchs_historiques"],
           "analyses": sum((_ko(l["fiche"].get("coup_d_envoi_utc")) or maintenant) > maintenant for l in derniers.values()),
           "scenarios": [{"id": s["id"], "libelle": nom(s["marche"]), "cote": [s["cote_de"], s["cote_a"]],
                          "conditions": [R.phrase(c) for c in s["conditions"]], "recent": s["recent"], "betpawa": s["betpawa"], "honnete": s["honnete"], **J[str(s["id"])]} for s in S["scenarios"]],
           "libelles": noms, **listes(maintenant, lignes),
           "leger": {**{k: LG.get(k) for k in ("note_min", "etude", "recent", "betpawa")}, "marches": [nom(m) for m in LG["marches"]], **listes(maintenant, vue_legere(lignes))}}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    maintenant = datetime.now(timezone.utc); S = R.charger(); archive = charger_archive(); C = R.championnats(archive)
    try:
        from pat_selection.suivi import matchs_verdict
        cartes = matchs_verdict(maintenant)[0]
    except Exception as err:                                   # noqa: BLE001
        print(f"opportunités : cartes d'Analyse Verdict non lues ({err})"); cartes = {}
    r = resultats(JOURNAL, RM.scores())
    n = geler(maintenant, JOURNAL, archive, S, C, cartes)
    pg = page(maintenant, S=S)
    print(f"opportunités : {r} résultat(s) réglé(s), {n} match(s) gelé(s), {len(pg['a_venir'])} pronostic(s) à venir, {len(pg['leger']['a_venir'])} au filtre léger")


if __name__ == "__main__":
    {"pipeline": pipeline, "page": lambda: print(len(page(datetime.now(timezone.utc))["a_venir"]))}[sys.argv[1] if len(sys.argv) > 1 else "pipeline"]()
