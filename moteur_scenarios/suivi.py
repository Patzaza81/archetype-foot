"""Suivi du moteur Scénarios (Patrick, 21/12/2026), affiché dans l'onglet « Scénarios » de la page Pronostics des moteurs.
Usage : python -m moteur_scenarios.suivi [pipeline|page]

Configuré comme les autres moteurs : décision gelée AVANT le coup d'envoi dans un journal en ajout seul (`data/scenarios/journal_AAAA-MM.jsonl`,
la dernière ligne avant le coup d'envoi compte), résultats réels réglés ensuite, page `data/scenarios/pronostics.json` lue telle quelle par
`archetype_moteurs.js`. Bilan réel = paris gelés avant le coup d'envoi, matchs terminés. Autonome, hors tickets."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, charger_archive, derniers_pronostics
from moteur_moteurs import regle as RM
from moteur_moteurs.suivi import _stats, bilan
from . import regle as R

DOSSIER = Path(RM.RACINE) / "data" / "scenarios"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
JOURS_REGLES_AFFICHES = 7


def fiche(x: dict[str, Any], e: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": e.get("autres") or [], "profil": e.get("profil"), "version": S.get("version")}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["scenario"]) for p in f["paris"]], f.get("version")])


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, archive: dict | None = None, S: dict | None = None,
          cartes: dict[str, dict] | None = None) -> int:
    maintenant = maintenant or datetime.now(timezone.utc)
    S = S or R.charger()
    archive = charger_archive() if archive is None else archive
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    cartes = {} if cartes is None else cartes
    nouveaux = []
    for x in archive.values():
        mid = str(x.get("match_id"))
        ko = _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        f = fiche(x, R.evaluer(x, S), S)
        if f["statut"] != "retenu" and mid not in dernier:
            continue
        if mid in cartes and f["statut"] == "retenu":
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
        dernier[mid] = f
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def resultats(journal: Path = JOURNAL, sc: dict | None = None) -> int:
    from moteur_moteurs import marches as MK
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    sc = RM.scores() if sc is None else sc
    nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]
        if mid in faits or mid not in sc or f["statut"] != "retenu":
            continue
        h, a = sc[mid]
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a],
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "source": p["scenario"], "gagne": MK.gagne(p["marche"], h, a)} for p in f["paris"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, S: dict | None = None) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    S = S or R.charger()
    lignes = _lire(journal)
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    gels = derniers_pronostics(lignes); vf = cartes_effectives(lignes)
    a_venir, en_cours, reglees = [], [], []
    for mid, l in tous.items():
        lg = gels.get(mid) or l
        f = dict(lg["fiche"])
        if "vf" not in f and id(lg) in vf:
            f["vf"] = vf[id(lg)]
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or f["statut"] != "retenu":
            continue
        if mid in res:
            if ko < maintenant - timedelta(days=JOURS_REGLES_AFFICHES):
                continue
            g = {p["marche"]: p["gagne"] for p in res[mid]["paris"]}
            f["score"] = res[mid]["score"]
            f["paris"] = [{**p, "resultat": "WIN" if g.get(p["marche"]) else "LOSS"} for p in f["paris"]]
            reglees.append(f)
        elif ko > maintenant:
            a_venir.append(f)
        elif ko > maintenant - timedelta(hours=6):
            en_cours.append(f)
    tri = lambda f: (str(f.get("coup_d_envoi_utc")), f["domicile"])
    out = {"genere_le": maintenant.isoformat(timespec="seconds"),
           "etude": {k: S[k] for k in ("version", "fait_le", "matchs_historiques", "profils_essayes", "scenarios_historiques", "parametres")}
                     | {"cote_min_marche": S.get("cote_min_marche") or {}},
           "scenarios": [{"id": s["id"], "condition": R.texte_condition(s["conditions"]), "libelle": RM.MK.libelle(s["marche"], "L'équipe qui reçoit", "L'équipe qui se déplace"),
                          "controle": s["controle"], "frequence_normale": s["frequence_normale"], "saison": s["saison"]} for s in S["scenarios"]],
           "bilan": bilan(lignes),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    maintenant = datetime.now(timezone.utc)
    archive = charger_archive()
    S = R.charger()
    try:
        from pat_selection.suivi import matchs_verdict
        cartes = matchs_verdict(maintenant)[0]
    except Exception as err:                                   # noqa: BLE001
        print(f"scénarios : cartes d'Analyse Verdict non lues ({err})")
        cartes = {}
    n = geler(maintenant, JOURNAL, archive, S, cartes)
    r = resultats(JOURNAL)
    pg = page(maintenant, S=S)
    print(f"scénarios : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} match(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "page": lambda: print(len(page()["a_venir"]))}[cmd]()
