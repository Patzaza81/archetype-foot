"""Suivi de la page « Pronostics des moteurs » (Patrick, 20/12/2026). Usage : python -m moteur_moteurs.suivi [pipeline|page]

Même structure que Trident et Pat sélection (outils de journal de `pat_selection/suivi.py`) : décision gelée AVANT le coup d'envoi dans un
journal en ajout seul (`data/moteurs/journal.jsonl`, un fichier par mois `journal_AAAA-MM.jsonl`), résultats réels réglés ensuite, page
`data/moteurs/pronostics.json` lue telle quelle par `pronostics_moteurs.html` (aucun calcul côté page).
- geler()     : chaque match à venir passe dans `regle.evaluer` (meilleure source de chaque marché, règles d'ARCHETYPE, vérification au même
                lieu) ; une ligne « pronostic » quand le match a un pari, ou quand un match déjà gelé change. La DERNIÈRE ligne avant le coup
                d'envoi compte. La fiche porte `vf` : la carte d'Analyse Verdict du match (écrite une fois, puis seulement si elle change).
- resultats() : une ligne « resultat » par match retenu dont le score est connu, jamais modifiée.
- page()      : bilan réel (paris gelés avant le coup d'envoi, matchs terminés), au total, par marché et par source ; table des spécialités.
Lecture seule des autres moteurs : rien n'est modifié chez eux. Hors tickets."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, charger_archive, derniers_pronostics
from . import marches as MK
from . import regle as R

DOSSIER = Path(R.RACINE) / "data" / "moteurs"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
JOURS_REGLES_AFFICHES = 7


def fiche(x: dict[str, Any], e: dict[str, Any], P: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": e.get("autres") or [], "ecartes": e.get("ecartes") or [], "version": P.get("version")}


def force(p: dict[str, Any]) -> tuple:
    """Rang d'un pari dans son marché : accord au même lieu de l'équipe la moins favorable, puis des deux équipes ensemble, puis bilan de la source."""
    v = p["meme_lieu"]
    ensemble = (v["dom"]["passe"] + v["ext"]["passe"]) / max(1, v["dom"]["joues"] + v["ext"]["joues"])
    return (p.get("meme_lieu_min") or 0, ensemble, p["bilan_source"]["borne"])


def garder_meilleurs(fiches: list[dict[str, Any]], dernier: dict[str, dict[str, Any]], maintenant: datetime, n: int) -> None:
    """Les `n` meilleurs pronostics de chaque marché et de chaque jour (méthode du 20/12/2026 : « les 3 meilleurs de chaque marché ») ;
    les autres passent « ecarte » (raison gardée). Les matchs déjà commencés et retenus de ce jour et de ce marché comptent dans les `n`."""
    pris: dict[tuple[str, str], int] = {}
    for mid, f in dernier.items():
        ko = _ko(f.get("coup_d_envoi_utc"))
        if f.get("statut") == "retenu" and ko is not None and ko <= maintenant:
            k = (f["jour"], f["paris"][0]["marche"]); pris[k] = pris.get(k, 0) + 1
    groupes: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for f in fiches:
        if f["statut"] == "retenu":
            groupes.setdefault((f["jour"], f["paris"][0]["marche"]), []).append(f)
    for k, L in groupes.items():
        L.sort(key=lambda f: force(f["paris"][0]), reverse=True)
        for i, f in enumerate(L):
            if i >= n - pris.get(k, 0):
                p = f["paris"][0]
                f["ecartes"] = [{**p, "raison": f"hors des {n} meilleurs pronostics du marché ce jour-là"}] + f["ecartes"]
                f["autres"], f["paris"], f["statut"] = [], [], "ecarte"


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["source"]) for p in f["paris"]], f.get("version")])


def candidats_par_match(C: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for p in C["paris"]:
        if p["match_id"] in C["scores"]:
            continue
        out.setdefault(p["match_id"], []).append(p)
    return out


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, archive: dict | None = None, C: dict | None = None,
          cartes: dict[str, dict] | None = None) -> int:
    maintenant = maintenant or datetime.now(timezone.utc)
    C = C or R.contexte(maintenant)
    P = C["P"]
    archive = charger_archive() if archive is None else archive
    par_match = candidats_par_match(C)
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    fiches = []
    for x in archive.values():
        mid = str(x.get("match_id"))
        ko = _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        cand = par_match.get(mid)
        if not cand and mid not in dernier:
            continue
        e = R.evaluer(x, cand or [], C["meilleurs"], C["robustes"], P, C["Pc"])
        f = fiche(x, e, P)
        if f["statut"] != "retenu" and mid not in dernier:
            continue
        fiches.append(f)
    garder_meilleurs(fiches, dernier, maintenant, P["par_marche_jour"])
    fiches = [f for f in fiches if f["statut"] == "retenu" or f["match_id"] in dernier]
    cartes = {} if cartes is None else cartes
    nouveaux = []
    for f in fiches:
        mid = f["match_id"]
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
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    sc = R.scores() if sc is None else sc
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


def _stats(paris: list[dict[str, Any]]) -> dict[str, Any]:
    if not paris:
        return {"paris": 0}
    g = sum(bool(p["gagne"]) for p in paris); jours = sorted(p["jour"] for p in paris)
    cotes = [p["cote"] for p in paris if p.get("cote")]
    gain = sum((p["cote"] if p["gagne"] else 0) - 1 for p in paris if p.get("cote"))
    return {"paris": len(paris), "matchs": len({p["match_id"] for p in paris}), "gagnes": g, "reussite": round(g / len(paris), 4),
            "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None, "rendement": round(gain / len(cotes), 4) if cotes else None,
            "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan réel : seulement les paris gelés avant le coup d'envoi, matchs terminés."""
    gels = derniers_pronostics(lignes)
    paris = [{"match_id": l["match_id"], "jour": gels[l["match_id"]]["fiche"]["jour"], **p}
             for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"] if p.get("gagne") is not None]
    marches = sorted({p["marche"] for p in paris}); srcs = sorted({p["source"] for p in paris})
    return {"tout": _stats(paris), "par_marche": {k: _stats([p for p in paris if p["marche"] == k]) for k in marches},
            "par_source": {k: _stats([p for p in paris if p["source"] == k]) for k in srcs}}


def table_specialites(C: dict[str, Any]) -> list[dict[str, Any]]:
    """La meilleure source de chaque marché (celle qu'utilise la page), avec son bilan réel."""
    return sorted([{"marche": mk, "libelle": MK.libelle(mk, "L'équipe qui reçoit", "L'équipe qui se déplace"), "famille": MK.famille(mk),
                    "source": b["source"], **{k: b["bilan"][k] for k in ("gagnes", "paris", "reussite", "borne", "du", "au")}}
                   for mk, b in C["meilleurs"].items()], key=lambda r: -r["borne"])


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, C: dict | None = None) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    C = C or R.contexte(maintenant)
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
        f.pop("ecartes", None)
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
    familles = ["Buts du match", "Buts d'une équipe", "Résultat et double chance", "Combinés"]
    out = {"genere_le": maintenant.isoformat(timespec="seconds"),
           "parametres": {k: C["P"][k] for k in ("version", "libelle", "cote_min", "n_min_lieu", "reussite_min", "par_marche_jour", "regle")},
           "familles": [k for k in familles if any(p["famille"] == k for L in (a_venir, en_cours, reglees) for f in L for p in f["paris"])],
           "specialites": table_specialites(C), "bilan": bilan(lignes),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    maintenant = datetime.now(timezone.utc)
    archive = charger_archive()
    C = R.contexte(maintenant)
    try:
        from pat_selection.suivi import matchs_verdict
        cartes = matchs_verdict(maintenant)[0]
    except Exception as err:                                   # noqa: BLE001  (sans la page Verdict : pas de carte, le gel continue)
        print(f"pronostics des moteurs : cartes d'Analyse Verdict non lues ({err})")
        cartes = {}
    n = geler(maintenant, JOURNAL, archive, C, cartes)
    r = resultats(JOURNAL, C["scores"])
    pg = page(maintenant, C=C)
    print(f"pronostics des moteurs : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} match(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "page": lambda: print(len(page()["a_venir"]))}[cmd]()
