"""Suivi du moteur Écart de force (Patrick, 29/12/2026), page `pronostics_ecart.html`.
Usage : python -m moteur_ecart.suivi [pipeline|page]

Configuré comme le moteur Scénarios : décision gelée AVANT le coup d'envoi (`data/ecart/journal_AAAA-MM.jsonl`, ajout seul, la dernière ligne avant le
coup d'envoi compte), résultats réels réglés ensuite, page `data/ecart/pronostics.json`. Bilan réel = paris gelés avant le coup d'envoi, matchs
terminés. Autonome, hors tickets ; lit les journaux des autres moteurs, n'écrit que dans `data/ecart/`."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, derniers_pronostics
from moteur_moteurs import regle as RM
from moteur_moteurs.suivi import bilan
from . import regle as R

DOSSIER = Path(RM.RACINE) / "data" / "ecart"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
JOURS_REGLES_AFFICHES = 7


def fiche(x: dict[str, Any], e: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": e.get("autres") or [], "mesures": e.get("mesures"), "version": S.get("version")}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["source"]) for p in f["paris"]], f.get("version")])


def preparer(S: dict[str, Any], C: dict | None = None) -> dict[str, Any]:
    """Tout ce qu'il faut pour évaluer : mesures de chaque match, paris gelés des autres moteurs, moteurs retenus sur leurs vrais résultats."""
    import verif_pronostic as VP
    C = C or RM.contexte()
    tx = VP.totaux_championnats(VP.FLUX)
    F = {str(mid): R.mesures(x, tx) for mid, x in C["archive"].items()}
    par: dict[str, list] = {}
    for p in C["paris"]:
        par.setdefault(p["match_id"], []).append(p)
    B = R.sources(C["paris"], C["scores"], F, S, C["P"])
    return {"archive": C["archive"], "F": F, "par": par, "bilans": B, "retenues": R.retenues(B, S), "PM": C["P"], "scores": C["scores"]}


def evaluer(x: dict[str, Any], K: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    mid = str(x.get("match_id")); f = K["F"].get(mid)
    e = R.evaluer(x, f, K["par"].get(mid, []), K["retenues"], S, K["PM"])
    e["mesures"] = {k: round(v, 3) for k, v in f.items()} if f else None
    return e


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, archive: dict | None = None, S: dict | None = None,
          cartes: dict[str, dict] | None = None, K: dict | None = None) -> int:
    maintenant = maintenant or datetime.now(timezone.utc)
    S = S or R.charger()
    K = K or preparer(S)
    archive = K["archive"] if archive is None else archive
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
        f = fiche(x, evaluer(x, K, S), S)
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
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "source": p["source"], "gagne": MK.gagne(p["marche"], h, a)} for p in f["paris"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, S: dict | None = None, K: dict | None = None) -> dict[str, Any]:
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
           "etude": S.get("etude"), "parametres": {k: S[k] for k in ("version", "cote_min", "chance_min", "reussite_min", "paris_min", "n_min_lieu")},
           "seuls": [{**s, "libelle": RM.MK.libelle(s["marche"], "L'équipe qui reçoit", "L'équipe qui se déplace")} for s in S["seuls"]],
           "sources": sorted([{"source": k, "retenue": k in K["retenues"], **b} for k, b in K["bilans"].items() if b["paris"] >= S["paris_min"]],
                             key=lambda b: -b["reussite"]) if K else [],
           "bilan": bilan(lignes),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    maintenant = datetime.now(timezone.utc)
    S = R.charger()
    K = preparer(S)
    try:
        from pat_selection.suivi import matchs_verdict
        cartes = matchs_verdict(maintenant)[0]
    except Exception as err:                                   # noqa: BLE001
        print(f"écart de force : cartes d'Analyse Verdict non lues ({err})")
        cartes = {}
    n = geler(maintenant, JOURNAL, None, S, cartes, K)
    r = resultats(JOURNAL, K["scores"])
    pg = page(maintenant, S=S, K=K)
    print(f"écart de force : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} match(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "page": lambda: print(len(page(K=preparer(R.charger()))["a_venir"]))}[cmd]()
