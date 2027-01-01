"""Suivi du moteur Opportunités (Patrick, 01/01/2027), page `pronostics_opportunites.html`.
Usage : python -m moteur_opportunites.suivi [pipeline|page]

Chaque match analysé est gelé AVANT le coup d'envoi (`data/opportunites/journal_AAAA-MM.jsonl`, ajout seul) avec son pari, ou la raison de l'absence de
pari, et TOUS les scénarios remplis. Après le match, tout est réglé : le bilan des paris, celui de chaque scénario face à ce que la cote promettait
(`regle.juger`), et celui des tickets du jour. La page est `data/opportunites/pronostics.json`. Bilan réel seulement. Autonome, hors tickets de la note."""
from __future__ import annotations

import json
import math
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
PAGE_MOTEURS = Path(RM.RACINE) / "data" / "moteurs" / "pronostics.json"
JOURS_REGLES_AFFICHES = 7
DOUALA = timedelta(hours=1)


def jour_douala(f: dict[str, Any]) -> str:
    return (_ko(f["coup_d_envoi_utc"]) + DOUALA).date().isoformat()


def categories(fichier: Path = PAGE_MOTEURS) -> dict[str, dict[str, Any]]:
    """Les plus de 1,5 buts de l'onglet Catégories, tels que la page Pronostics des moteurs les a gelés (chance calculée dans `regle.evaluer`)."""
    try:
        d = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for f in d.get("a_venir") or []:
        for p in f.get("paris") or []:
            b = p.get("bilan_source") or {}
            if not p.get("tel_quel") or p.get("marche") != "total_plus_1.5" or not b.get("paris"):
                continue
            v = p.get("meme_lieu") or {}; h, a = v.get("dom") or {}, v.get("ext") or {}
            out[str(f["match_id"])] = {
                "marche": p["marche"], "libelle": p["libelle"], "famille": p.get("famille"), "cote": p["cote"], "source": R.CATEGORIES, "tel_quel": True,
                "scenario_id": None, "chance": None, "plancher": 0,
                "explication": ["Plus de 1,5 buts de l'onglet Catégories, pris tel quel.",
                                f"Au même lieu cette saison, ce pari est passé {h.get('passe')} fois sur {h.get('joues')} pour {f['domicile']} à domicile et {a.get('passe')} fois sur {a.get('joues')} pour {f['exterieur']} à l'extérieur.",
                                f"Ce marché a gagné {b['gagnes']} fois sur {b['paris']} dans cet onglet, en vrai."]}
    return out


def fiche(x: dict[str, Any], e: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    p = e["pari"]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if p else "ecarte",
            "paris": [p] if p else [], "autres": [{k: a[k] for k in ("marche", "libelle", "cote", "chance")} for a in e["autres"]],
            "scenarios": e["scenarios"], "raison": e["raison"], "version": S["version"]}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["source"], p.get("scenario_id")) for p in f["paris"]],
                       [(s["id"], s["cote"]) for s in f["scenarios"]], f.get("raison"), f.get("version")])


def paris_scenarios(lignes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tous les scénarios remplis, gelés avant le coup d'envoi, avec leur résultat réel."""
    gels = derniers_pronostics(lignes)
    return [s for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for s in l.get("scenarios") or []]


def geler(maintenant: datetime, journal: Path, archive: dict, S: dict, C: dict, cartes: dict | None = None, cats: dict | None = None) -> int:
    lignes = _lire(journal); cartes = cartes or {}
    statuts = R.juger(paris_scenarios(lignes), S)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    nouveaux = []
    for x in archive.values():
        mid, ko = str(x.get("match_id")), _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        f = fiche(x, R.evaluer(x, C, S, statuts, cats), S)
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
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def geler_tickets(maintenant: datetime, journal: Path) -> int:
    """Tickets de chaque jour à venir. Un ticket dont le premier match a commencé ne change plus."""
    lignes = _lire(journal)
    dernier = {(l["jour"], l["nom"]): l for l in lignes if l["type"] == "ticket"}
    jours: dict[str, list] = {}
    for l in {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}.values():
        f = l["fiche"]
        if f["paris"] and _ko(f["coup_d_envoi_utc"]) > maintenant:
            jours.setdefault(jour_douala(f), []).append(f)
    nouveaux = []
    for jour, F in sorted(jours.items()):
        for nom, L in R.tickets(F).items():
            d = dernier.get((jour, nom))
            if d and min(_ko(p["coup_d_envoi_utc"]) for p in d["paris"]) <= maintenant:
                continue
            P = [{"match_id": f["match_id"], "coup_d_envoi_utc": f["coup_d_envoi_utc"], "domicile": f["domicile"], "exterieur": f["exterieur"],
                  **{k: f["paris"][0][k] for k in ("marche", "libelle", "cote", "chance")}} for f in sorted(L, key=lambda f: (f["coup_d_envoi_utc"], f["match_id"]))]
            if d and d["paris"] == P:
                continue
            nouveaux.append({"type": "ticket", "jour": jour, "nom": nom, "gele_le": maintenant.isoformat(timespec="seconds"), "paris": P,
                             "cote": round(math.prod(p["cote"] for p in P), 2), "chance": round(math.prod(p["chance"] for p in P), 4)})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def resultats(journal: Path, sc: dict[str, tuple[int, int]]) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}; nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]
        if mid in faits or mid not in sc or not (f["paris"] or f["scenarios"]):
            continue
        h, a = sc[mid]
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a],
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "source": p["source"], "chance": p["chance"], "gagne": MK.gagne(p["marche"], h, a)} for p in f["paris"]],
                         "scenarios": [{**s, "gagne": MK.gagne(s["marche"], h, a)} for s in f["scenarios"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def etat_tickets(lignes: list[dict[str, Any]], maintenant: datetime) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Dernier gel de chaque ticket avant son premier match, son état, et le bilan réel par taille."""
    sc = {l["match_id"]: l["score"] for l in lignes if l["type"] == "resultat"}
    T = {}
    for l in lignes:
        if l["type"] == "ticket" and _ko(l["gele_le"]) < min(_ko(p["coup_d_envoi_utc"]) for p in l["paris"]):
            T[(l["jour"], l["nom"])] = l
    out = []
    for l in T.values():
        P = [{**p, **({"gagne": MK.gagne(p["marche"], *sc[p["match_id"]])} if p["match_id"] in sc else {})} for p in l["paris"]]
        G = [p.get("gagne") for p in P]
        out.append({"jour": l["jour"], "nom": l["nom"], "cote": l["cote"], "chance": l["chance"], "paris": P,
                    "etat": "perdu" if False in G else "gagne" if all(g is True for g in G) else "en_cours" if min(_ko(p["coup_d_envoi_utc"]) for p in P) <= maintenant else "a_venir"})
    out.sort(key=lambda t: (t["jour"], len(t["paris"])))
    B = {}
    for nom in ("trois", "cinq"):
        L = [t for t in out if t["nom"] == nom and t["etat"] in ("gagne", "perdu")]
        B[nom] = {"tickets": len(L), "gagnes": sum(t["etat"] == "gagne" for t in L), "attendus": round(sum(t["chance"] for t in L), 1),
                  "retour": round(sum(t["cote"] for t in L if t["etat"] == "gagne") / len(L), 3) if L else None}
    return out, B


def page(maintenant: datetime, journal: Path = JOURNAL, sortie: Path = PAGE, S: dict | None = None) -> dict[str, Any]:
    S = S or R.charger(); lignes = _lire(journal)
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    gels, vf = derniers_pronostics(lignes), cartes_effectives(lignes)
    a_venir, en_cours, reglees = [], [], []
    for mid, l in tous.items():
        lg = gels.get(mid) or l; f = dict(lg["fiche"])
        if "vf" not in f and id(lg) in vf:
            f["vf"] = vf[id(lg)]
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or f["statut"] != "retenu":
            continue
        if mid in res:
            if ko >= maintenant - timedelta(days=JOURS_REGLES_AFFICHES):
                g = {p["marche"]: p["gagne"] for p in res[mid]["paris"]}
                reglees.append({**f, "score": res[mid]["score"], "paris": [{**p, "resultat": "WIN" if g.get(p["marche"]) else "LOSS"} for p in f["paris"]]})
        elif ko > maintenant:
            a_venir.append(f)
        elif ko > maintenant - timedelta(hours=6):
            en_cours.append(f)
    tri = lambda f: (str(f.get("coup_d_envoi_utc")), f["domicile"])
    T, BT = etat_tickets(lignes, maintenant)
    hier = (maintenant + DOUALA - timedelta(days=JOURS_REGLES_AFFICHES)).date().isoformat()
    J = R.juger(paris_scenarios(lignes), S); B = bilan(lignes)
    regles = [p for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"] if p.get("gagne") is not None]
    if regles:
        B["tout"]["attendus"] = round(sum(p["chance"] for p in regles), 1)
    out = {"genere_le": maintenant.isoformat(timespec="seconds"), "version": S["version"], "matchs_historiques": S["matchs_historiques"],
           "controle": S.get("controle"), "analyses": sum((_ko(l["fiche"].get("coup_d_envoi_utc")) or maintenant) > maintenant for l in tous.values()),
           "scenarios": [{"id": s["id"], "libelle": MK.libelle(s["marche"], "L'équipe qui reçoit", "L'équipe qui se déplace"), "cote": [s["cote_de"], s["cote_a"]],
                          "conditions": [R.phrase(c) for c in s["conditions"]], "recent": s["recent"], **J[str(s["id"])]} for s in S["scenarios"]],
           "libelles": {m: MK.libelle(m, "L'équipe qui reçoit", "L'équipe qui se déplace") for m in {s["marche"] for s in S["scenarios"]} | {"total_plus_1.5"}},
           "bilan": B, "tickets": [t for t in T if t["jour"] >= hier], "bilan_tickets": BT,
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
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
    r = resultats(JOURNAL, RM.scores())                        # les résultats d'abord : les statuts des scénarios sont à jour pour le gel
    n = geler(maintenant, JOURNAL, archive, S, C, cartes, categories())
    t = geler_tickets(maintenant, JOURNAL)
    pg = page(maintenant, S=S)
    print(f"opportunités : {r} résultat(s) réglé(s), {n} match(s) gelé(s), {t} ticket(s) gelé(s), {len(pg['a_venir'])} pronostic(s) à venir")


if __name__ == "__main__":
    {"pipeline": pipeline, "page": lambda: print(len(page(datetime.now(timezone.utc))["a_venir"]))}[sys.argv[1] if len(sys.argv) > 1 else "pipeline"]()
