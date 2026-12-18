"""Suivi du moteur Trident en production. Usage : python -m moteur_trident.suivi [pipeline|page|rejeu]

Même structure que Pat sélection (pat_selection/suivi.py, dont il reprend les outils de journal) : décision gelée AVANT le coup d'envoi dans un
journal en ajout seul (`data/trident/journal.jsonl` puis un fichier par mois `journal_AAAA-MM.jsonl`), résultats réels réglés ensuite, page
`data/trident/pronostics.json` lue telle quelle par `pronostics_trident.html` (aucun calcul côté page).
- geler()     : chaque match à venir de l'archive passe dans les trois repères (`regle.evaluer`) avec les cotes BetPawa du dernier run ; une ligne
                « pronostic » quand le match a un pari, ou quand un match déjà gelé change (autre pari, cote, palier, plus de pari). La DERNIÈRE ligne
                écrite avant le coup d'envoi compte. La fiche porte `vf` : la carte d'Analyse Verdict du match, écrite une fois puis seulement si elle change.
- resultats() : une ligne « resultat » par match retenu dont le score est connu, jamais modifiée.
- page()      : bilan réel (paris gelés avant le coup d'envoi, matchs terminés), au total, par palier, par marché, matchs de l'onglet Catégories.
Un pari par match. Autonome : aucun lien avec les autres moteurs, le Journal ni les tickets (la page Analyse Verdict ne sert qu'aux cartes et
à marquer les matchs de l'onglet Catégories)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, charger_archive, derniers_pronostics
from . import regle as R

DOSSIER = R.RACINE / "data" / "trident"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
JOURS_REGLES_AFFICHES = 7
PALIERS = ["Accord de sources", "Fort", "Bon"]


def fiche(x: dict[str, Any], e: dict[str, Any], P: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": e.get("autres") or [], "sources": e["sources"], "mesures": e["mesures"], "version": P.get("version")}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["palier"]) for p in f["paris"]], bool(f.get("categories")), f.get("version")])


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, archive: dict | None = None, P: dict | None = None,
          cartes: dict[str, dict] | None = None, categories: set[str] | None = None) -> int:
    maintenant = maintenant or datetime.now(timezone.utc)
    P = P or R.charger()
    archive = charger_archive() if archive is None else archive
    champ, passe = R.Championnats(archive, P["championnat_min_matchs"]), R.signaux_passes(archive, P)
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    fiches = []
    for x in archive.values():
        ko = _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        e = R.evaluer(x, champ, passe, P)
        if e is None:
            continue
        f = fiche(x, e, P)
        f["categories"] = f["match_id"] in (categories or set())
        if f["statut"] != "retenu" and f["match_id"] not in dernier:
            continue
        fiches.append(f)
    cartes = {} if cartes is None else cartes
    manquantes = {f["match_id"] for f in fiches if f["statut"] == "retenu"} - set(cartes)
    if manquantes:
        try:
            from moteur_sigma.suivi import cartes_vf
            cartes.update(cartes_vf(manquantes, maintenant))
        except Exception as err:                               # noqa: BLE001  (une carte manquante n'empêche jamais le gel)
            print(f"trident : cartes d'Analyse Verdict non calculées ({err})")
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
                del f["vf"]                                     # carte déjà écrite pour ce match : pas recopiée
            else:
                vf_connu[mid] = f["vf"]
        nouveaux.append({"type": "pronostic", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"), "commit": _commit(), "fiche": f})
        dernier[mid] = f
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def resultats(journal: Path = JOURNAL, archive: dict | None = None) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    archive = charger_archive() if archive is None else archive
    scores = {str(x.get("match_id")): ((x.get("score") or {}).get("buts_dom"), (x.get("score") or {}).get("buts_ext")) for x in archive.values()}
    nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]; h, a = scores.get(mid, (None, None))
        if mid in faits or h is None or a is None or f["statut"] != "retenu":
            continue
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a],
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "palier": p["palier"], "gagne": R.gagne(p["marche"], h, a)} for p in f["paris"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(paris: list[dict[str, Any]]) -> dict[str, Any]:
    if not paris:
        return {"paris": 0}
    g = sum(p["gagne"] for p in paris); jours = sorted(p["jour"] for p in paris)
    cotes = [p["cote"] for p in paris if p.get("cote")]
    gain = sum((p["cote"] if p["gagne"] else 0) - 1 for p in paris if p.get("cote"))
    return {"paris": len(paris), "matchs": len({p["match_id"] for p in paris}), "gagnes": g, "reussite": round(g / len(paris), 4),
            "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None, "rendement": round(gain / len(cotes), 4) if cotes else None,
            "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan réel : seulement les paris gelés avant le coup d'envoi, matchs terminés."""
    gels = derniers_pronostics(lignes)
    paris = [{"match_id": l["match_id"], "jour": gels[l["match_id"]]["fiche"]["jour"], "cat": bool(gels[l["match_id"]]["fiche"].get("categories")), **p}
             for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"]]
    cat = [p for p in paris if p["cat"]]
    return {"tout": _stats(paris), "par_palier": {k: _stats([p for p in paris if p.get("palier") == k]) for k in PALIERS},
            "par_marche": {k: _stats([p for p in paris if p["marche"] == k]) for k in R.MARCHES}, "categories": _stats(cat),
            "par_marche_categories": {k: _stats([p for p in cat if p["marche"] == k]) for k in R.MARCHES}}


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, P: dict | None = None) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    P = P or R.charger()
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
    utilises = {p["marche"] for L in (a_venir, en_cours, reglees) for f in L for p in f["paris"]}
    out = {"genere_le": maintenant.isoformat(timespec="seconds"),
           "parametres": {k: P[k] for k in ("version", "libelle", "cote_min", "n_min_lieu", "equipe_fiable", "paliers", "precision_accord", "precision_equipe_seule", "etude")},
           "profils": [{"libelle": R.MARCHES[p["marche"]][0], "texte": p["texte"], "precision": p["precision"]} for p in P["profils"]],
           "championnats": [{"competition": c["competition"], "libelle": R.MARCHES[c["marche"]][0], "precision": c["precision"]} for c in P["championnats"]],
           "paliers": PALIERS,
           "marches": [{"cle": k, "libelle": v[0]} for k, v in R.MARCHES.items() if k in utilises],
           "bilan": bilan(lignes),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    if "trident_sigma" in P:                                   # onglet « Trident + Sigma » (Patrick, 18/12/2026), journal et bilan à part
        from . import sigma as TS
        out["trident_sigma"] = TS.bloc_page(maintenant, P)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def rejeu(du: str, au: str) -> dict[str, Any]:
    """ÉTUDE seulement (jamais compté comme résultat réel) : les matchs terminés du `du` au `au` repassés dans les repères, mesures d'avant le match."""
    import archive_donnees_test as ADT
    P = R.charger(); arch = ADT.lire_archive(ADT.DOSSIER, None, None)
    champ, passe = R.Championnats(arch, P["championnat_min_matchs"]), R.signaux_passes(arch, P)
    paris = []
    for x in arch.values():
        s = x.get("score") or {}
        if s.get("buts_dom") is None or not (du <= str(x.get("date") or "") <= au):
            continue
        e = R.evaluer(x, champ, passe, P)
        if e and e["pari"]:
            p = e["pari"]
            paris.append({"match_id": x["match_id"], "jour": x["date"], "marche": p["marche"], "palier": p["palier"], "cote": p["cote"],
                          "gagne": R.gagne(p["marche"], int(s["buts_dom"]), int(s["buts_ext"]))})
    return {"tout": _stats(paris), "par_palier": {k: _stats([p for p in paris if p["palier"] == k]) for k in PALIERS}}


def pipeline() -> None:
    archive = charger_archive(); maintenant = datetime.now(timezone.utc)
    try:
        from pat_selection.suivi import matchs_verdict
        cartes, cat, _, _ = matchs_verdict(maintenant)
    except Exception as err:                                   # noqa: BLE001  (sans la page Verdict : cartes calculées à part, aucune marque)
        print(f"trident : page Analyse Verdict non lue ({err})")
        cartes, cat = {}, set()
    n = geler(maintenant, JOURNAL, archive, cartes=cartes, categories=cat)
    r = resultats(JOURNAL, archive)
    try:                                                       # onglet « Trident + Sigma » : une erreur n'empêche jamais Trident
        from . import sigma as TS
        P = R.charger()
        champ, passe = R.Championnats(archive, P["championnat_min_matchs"]), R.signaux_passes(archive, P)
        ns, rs = TS.geler(maintenant, archive, champ, passe, P, cartes=cartes, categories=cat), TS.resultats(archive)
        print(f"trident + sigma : {ns} ligne(s) gelée(s), {rs} résultat(s) réglé(s)")
    except Exception as err:                                   # noqa: BLE001
        print(f"trident + sigma : ERREUR {err}")
    pg = page()
    print(f"trident : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} match(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    if cmd == "rejeu":
        print(json.dumps(rejeu(sys.argv[2], sys.argv[3]), ensure_ascii=False, indent=1))
    else:
        {"pipeline": pipeline, "page": lambda: print(len(page()["a_venir"]))}[cmd]()
