"""Suivi de la page « Pronostics des moteurs » (Patrick, 20/12/2026). Usage : python -m moteur_moteurs.suivi [pipeline|page]

Même structure que Trident et Pat sélection (outils de journal de `pat_selection/suivi.py`) : décision gelée AVANT le coup d'envoi dans un
journal en ajout seul (`data/moteurs/journal.jsonl`, un fichier par mois `journal_AAAA-MM.jsonl`), résultats réels réglés ensuite, page
`data/moteurs/pronostics.json` lue telle quelle par `pronostics_moteurs.html` (aucun calcul côté page).
- geler()     : chaque match à venir passe dans `regle.evaluer` (procédure complète : sources spécialistes, règles d'ARCHETYPE,
                vérification au même lieu, seuil de fiabilité appris) ; une ligne « pronostic » quand le match a un pari, ou quand un match déjà gelé change. La DERNIÈRE ligne avant le coup
                d'envoi compte. La fiche porte `vf` : la carte d'Analyse Verdict du match (écrite une fois, puis seulement si elle change).
- resultats() : une ligne « resultat » par match retenu dont le score est connu, jamais modifiée.
- filtre      : chaque fiche gelée porte le statut de son marché (`filtre.py`, Patrick 01/01/2027) ; onglet « Marchés confirmés » et tickets.
- page()      : bilan réel (paris gelés avant le coup d'envoi, matchs terminés), au total, par marché et par source ; table des spécialités.
Lecture seule des autres moteurs : rien n'est modifié chez eux. Hors tickets."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, charger_archive, derniers_pronostics
from . import filtre as FI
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
            "paris": [p] if p else [], "autres": e.get("autres") or [], "fragiles": e.get("fragiles") or [], "ecartes": e.get("ecartes") or [],
            "seuil_solide": P.get("seuil_solide"), "version": P.get("version")}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["source"]) for p in f["paris"]], f.get("version"), (f.get("filtre") or {}).get("statut")])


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
    archive = C["archive"] if archive is None else archive
    par_match = candidats_par_match(C)
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    F = P.get("filtre"); S = FI.statuts(FI.paris_regles(paris_regles_journal(lignes, P.get("bilan_depuis_version")), F), F) if F else {}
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
        e = R.evaluer(x, cand or [], C["specs"], C["robustes"], P, C["Pc"])
        f = fiche(x, e, P)
        if F and f["paris"]:
            f["filtre"] = FI.du_marche(f["paris"][0]["marche"], S, F)      # statut du marché, avec les résultats connus à ce gel
        if f["statut"] != "retenu" and not f["fragiles"] and mid not in dernier:     # les fragiles sont gelés aussi : leur bilan réel
            continue                                                                  # dira si le seuil appris tient
        fiches.append(f)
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


def de_la_procedure(f: dict[str, Any], depuis: str | None) -> bool:
    """Fiche gelée par la procédure complète (version `bilan_depuis_version` ou plus) : les gels de la première version du 20/12/2026
    (meilleure source seule, 3 par marché) restent dans le journal mais ne comptent ni dans le bilan ni dans la page."""
    return depuis is None or str(f.get("version") or "") >= depuis


def paris_regles_journal(lignes: list[dict[str, Any]], depuis: str | None = None) -> list[dict[str, Any]]:
    """Paris gelés avant le coup d'envoi, matchs terminés ; `retenu` : marché retenu par le filtre au moment du gel."""
    gels = {k: l for k, l in derniers_pronostics(lignes).items() if de_la_procedure(l["fiche"], depuis)}
    return [{"match_id": l["match_id"], "jour": gels[l["match_id"]]["fiche"]["jour"], "retenu": FI.est_retenu(gels[l["match_id"]]["fiche"]), **p}
            for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"] if p.get("gagne") is not None]


def page_filtre(lignes: list[dict[str, Any]], P: dict[str, Any]) -> dict[str, Any] | None:
    """Onglet « Marchés confirmés » : statut de chaque marché, et bilan réel des paris gelés retenus par le filtre (face à toute la liste,
    sur les mêmes jours)."""
    F = P.get("filtre")
    if not F:
        return None
    paris = paris_regles_journal(lignes, P.get("bilan_depuis_version"))
    S = FI.statuts(FI.paris_regles(paris, F), F)
    ordre = [FI.RETENU, FI.OBSERVATION, FI.ECARTE]
    L = sorted([{"marche": m, "libelle": MK.libelle(m, "L'équipe qui reçoit", "L'équipe qui se déplace"), "toujours": m in F["toujours"], **v}
                for m, v in S.items()], key=lambda r: (ordre.index(r["statut"]), -(r["reussite"] or 0), r["marche"]))
    retenus = [p for p in paris if p["retenu"]]
    debut = min((p["jour"] for p in retenus), default=None)
    return {**{k: F[k] for k in ("libelle", "paris_min", "reussite_min", "depuis", "regle")}, "marches": L, "bilan": _stats(retenus),
            "liste_complete": _stats([p for p in paris if debut and p["jour"] >= debut])}


def bilan(lignes: list[dict[str, Any]], depuis: str | None = None) -> dict[str, Any]:
    """Bilan réel : seulement les paris gelés avant le coup d'envoi, matchs terminés."""
    paris = paris_regles_journal(lignes, depuis)
    marches = sorted({p["marche"] for p in paris}); srcs = sorted({p["source"] for p in paris})
    return {"tout": _stats(paris), "par_marche": {k: _stats([p for p in paris if p["marche"] == k]) for k in marches},
            "par_source": {k: _stats([p for p in paris if p["source"] == k]) for k in srcs}}


def table_specialites(C: dict[str, Any]) -> list[dict[str, Any]]:
    """Les sources spécialistes de chaque marché (celles qu'utilise la page), avec leur bilan réel ; marchés rangés par meilleure borne."""
    meilleure: dict[str, float] = {}
    for (src, mk), b in C["specs"].items():
        meilleure[mk] = max(meilleure.get(mk, 0), b["borne"])
    return sorted([{"marche": mk, "libelle": MK.libelle(mk, "L'équipe qui reçoit", "L'équipe qui se déplace"), "famille": MK.famille(mk),
                    "source": src, **{k: b[k] for k in ("gagnes", "paris", "reussite", "borne", "du", "au")}}
                   for (src, mk), b in C["specs"].items()], key=lambda r: (-meilleure[r["marche"]], r["marche"], -r["borne"]))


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
        f.pop("ecartes", None); f.pop("fragiles", None)
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or f["statut"] != "retenu" or not de_la_procedure(f, C["P"].get("bilan_depuis_version")):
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
           "parametres": {k: C["P"][k] for k in ("version", "libelle", "cote_min", "n_min_lieu", "reussite_min", "regle")}, "seuil": C["seuil"],
           "familles": [k for k in familles if any(p["famille"] == k for L in (a_venir, en_cours, reglees) for f in L for p in f["paris"])],
           "specialites": table_specialites(C), "bilan": bilan(lignes, C["P"].get("bilan_depuis_version")),
           "filtre": page_filtre(lignes, C["P"]),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    maintenant = datetime.now(timezone.utc)
    archive = charger_archive()
    C = R.contexte(maintenant, archive=archive)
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
