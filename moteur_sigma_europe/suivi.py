"""Suivi de Sigma Europe (onglet du moteur Europe, moteur distinct de Sigma) en production. Usage : python -m moteur_sigma_europe.suivi [pipeline|geler|resultats|page|rejeu]

Coupes d'Europe seulement (Ligue des champions, Ligue Europa, Ligue Conférence ; `parametres.json` : competitions).
Même structure qu'Analyse Verdict et Élites : décision gelée AVANT le coup d'envoi dans un journal en ajout seul, résultats réels
réglés ensuite, page lue telle quelle par le navigateur (aucun calcul côté page).
- geler()     : pour chaque match à venir de l'archive ARCHETYPE (`data/archive_test`), décision de `regle.evaluer` avec les cotes BetPawa
                du dernier run ; AJOUT d'une ligne « pronostic » au journal `data/sigma_europe/journal.jsonl` quand le match est retenu, ou quand un
                match déjà gelé change (autre pari, cote qui bouge, match écarté). Rien n'est modifié ; la DERNIÈRE ligne écrite avant le coup
                d'envoi compte. Chaque fiche porte `vf` : la carte d'Analyse Verdict du match (tableau des équipes, derniers matchs, H2H).
- resultats() : une ligne « resultat » (gagné ou non) pour chaque pronostic retenu dont le score est connu, jamais modifiée.
- page()      : `data/sigma_europe/pronostics.json`, lu par l'onglet « Sigma Europe » de `pronostics_europe.html`. Le bilan réel ne compte que les pronostics gelés avant le match ;
                l'étude (`docs/sigma_europe_etude.json`) est affichée à part.
- rejeu()     : information : le portefeuille rejoué sur les matchs joués de l'archive (cotes prises avant le coup d'envoi).
Un pari par match au plus. Aucun lien avec les autres moteurs, le Journal ni le générateur de tickets.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import regle

ROOT = Path(__file__).resolve().parent.parent
DOSSIER = ROOT / "data" / "sigma_europe"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
ETUDE = ROOT / "docs" / "sigma_europe_etude.json"
ENTREES_EUROPE = ROOT / "data" / "europe" / "entrees_europe.json"      # entrées du moteur Europe (workflow europe.yml), pour la règle 2
JOURS_REGLES_AFFICHES = 7


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip() or "inconnu"
    except Exception:                                          # noqa: BLE001
        return "inconnu"


def _lire(journal: Path) -> list[dict[str, Any]]:
    """Lignes du journal des compétitions suivies : les lignes d'un match hors coupes d'Europe restent écrites mais ne comptent pas."""
    if not journal.exists():
        return []
    lignes = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines() if l.strip()]
    p = regle.charger_parametres()
    garde = {l["match_id"] for l in lignes if l["type"] == "pronostic" and regle.competition(l["fiche"].get("competition"), p)}
    return [l for l in lignes if l["match_id"] in garde]


def _ajouter(journal: Path, lignes: list[dict[str, Any]]) -> None:
    if not lignes:
        return
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("a", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False, separators=(",", ":")) + "\n")


def _ko(x: Any) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except Exception:                                          # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def charger_matchs(avec_futurs: bool = True) -> list[dict[str, Any]]:
    """Matchs de l'archive ARCHETYPE (même lecteur qu'Omega, Gamma et Élites : une version par match, cotes prises avant le coup d'envoi)."""
    from moteur_omega import donnees as D
    matchs, _ = D.charger_archive(avec_futurs=avec_futurs)
    return matchs


def entrees_europe(chemin: Path = ENTREES_EUROPE) -> dict[str, dict[str, Any]]:
    """Entrées du moteur Europe par match_id (historiques européens et de championnat AVANT le match). {} si le fichier manque."""
    try:
        d = json.loads(chemin.read_text(encoding="utf-8"))
    except Exception:                                          # noqa: BLE001  (sans moteur Europe, la règle 1 reste seule)
        return {}
    return {str(x.get("match_id")): x.get("entree") or {} for x in d.get("matchs") or []}


def _evaluer(m: dict[str, Any], p: dict[str, Any], entrees: dict[str, dict]) -> dict[str, Any]:
    mid = str(m.get("match_id") or m.get("id"))
    probas = regle.probas_moteur_europe(entrees.get(mid)) if any(r["marche"] == regle.MOTEUR_EUROPE for r in p["regles"]) else {}
    return regle.evaluer(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], m.get("cotes"), p, probas)


def derniers_matchs(lst: list[dict] | None, domicile: bool, jour: str, fenetre: int) -> list[dict[str, Any]]:
    return [{"date": str(x["date"])[:10], "adversaire": x.get("adversaire"), "marques": x.get("buts_marques_reels", x["buts_marques"]), "encaisses": x.get("buts_encaisses_reels", x["buts_encaisses"])}
            for x in regle.serie(lst, domicile, jour, fenetre)[::-1]]


def fiche(m: dict[str, Any], e: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
    """Ce qui est gelé et affiché pour un match : tout ce qu'il faut pour auditer la décision."""
    out = {"match_id": str(m.get("match_id") or m["id"]), "jour": m["jour"], "heure": m.get("heure"), "coup_d_envoi_utc": m.get("coup_d_envoi_utc"),
           "competition": m.get("competition"), "domicile": m["domicile"], "exterieur": m["exterieur"], "statut": e["statut"],
           "marche": e.get("marche"), "cote": e["cote"], "cotes_prises_le": m.get("cotes_prises_le"),
           "mesures": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in e["mesures"].items()}, "raisons": e.get("raisons", []),
           "derniers_matchs": {"dom": derniers_matchs(m.get("dom_matchs"), True, m["jour"], p["fenetre"]),
                               "ext": derniers_matchs(m.get("ext_matchs"), False, m["jour"], p["fenetre"])}}
    if e["statut"] == "retenu":
        r = p["regles"][e["regle"]]
        out.update({"regle": e["regle"], "famille": regle.competition(m.get("competition"), p), "conditions": e["conditions"], "cote_min": r["cote_min"], "cote_max": r["cote_max"],
                    "libelle": regle.libelle(*e["marche"].split("|", 1), m["domicile"], m["exterieur"]),
                    "etude": [sum(r["etude"]["gagnes"]), sum(r["etude"]["n"])], "archive": [r["archive"]["gagnes"], r["archive"]["n"]]})
        if r["marche"] == regle.MOTEUR_EUROPE:
            out.update({"source": regle.MOTEUR_EUROPE, "proba": e.get("proba"), "proba_min": r["proba_min"]})
    return out


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], f.get("marche"), f["cote"]])


def cartes_vf(ids: set[str], maintenant: datetime) -> dict[str, dict[str, Any]]:
    """Carte d'Analyse Verdict (tableau des équipes, buts attendus, derniers matchs avec H2H) des matchs `ids`, calculée par son propre code."""
    if not ids:
        return {}
    import archive_donnees_test as ADT
    import verif_pronostic as V
    from moteur_elites.plus15 import _iso, carte_vf
    now = _iso(maintenant)
    totaux = V.totaux_championnats()
    collecte = ADT.calendrier_collecte(os.path.join(V.RACINE, "precalcul.json"))
    cfg = V.config()
    out: dict[str, dict] = {}
    for x in ADT.lire_archive(V.FLUX, now[:10], collecte).values():
        mid = str(x.get("match_id") or "")
        if mid in ids:
            try:
                out[mid] = carte_vf(V.fiche_match(x, now, cfg, totaux), {})
            except Exception:                                  # noqa: BLE001  (une carte manquante n'empêche pas le pronostic)
                pass
    return out


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, matchs: list[dict] | None = None, p: dict[str, Any] | None = None,
          cartes: dict[str, dict] | None = None, entrees: dict[str, dict] | None = None) -> int:
    """`cartes` = cartes d'Analyse Verdict par match_id ; None = calculées ici (une erreur n'empêche jamais le gel)."""
    maintenant = maintenant or datetime.now(timezone.utc)
    p = p or regle.charger_parametres()
    matchs = charger_matchs() if matchs is None else matchs
    entrees = entrees_europe() if entrees is None else entrees
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    fiches = []
    for m in matchs:
        ko = _ko(m.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or m.get("h") is not None or regle.competition(m.get("competition"), p) is None:
            continue
        f = fiche(m, _evaluer(m, p, entrees), p)
        if f["statut"] != "retenu" and f["match_id"] not in dernier:          # jamais retenu : rien à geler
            continue
        fiches.append(f)
    if cartes is None:
        try:
            cartes = cartes_vf({f["match_id"] for f in fiches if f["statut"] == "retenu"}, maintenant)
        except Exception as err:                               # noqa: BLE001
            print(f"sigma europe : cartes d'Analyse Verdict non calculées ({err})")
            cartes = {}
    nouveaux = []
    for f in fiches:
        if f["match_id"] in cartes and f["statut"] == "retenu":
            f["vf"] = cartes[f["match_id"]]
        d = dernier.get(f["match_id"])
        if d is not None and _cle(d) == _cle(f) and not ("vf" in f and "vf" not in d):
            continue                                            # même décision ; seule exception : la carte d'Analyse Verdict arrive
        nouveaux.append({"type": "pronostic", "match_id": f["match_id"], "gele_le": maintenant.isoformat(timespec="seconds"),
                         "commit": _commit(), "version": p.get("version"), "fiche": f})
        dernier[f["match_id"]] = f
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def derniers_pronostics(lignes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Pour chaque match, la DERNIÈRE ligne « pronostic » écrite avant le coup d'envoi."""
    out: dict[str, dict] = {}
    for l in lignes:
        if l["type"] != "pronostic":
            continue
        ko, gel = _ko(l["fiche"].get("coup_d_envoi_utc")), _ko(l["gele_le"])
        if ko is None or gel is None or gel >= ko:
            continue
        out[l["match_id"]] = l
    return out


def resultats(journal: Path = JOURNAL, matchs: list[dict] | None = None) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    matchs = charger_matchs(avec_futurs=False) if matchs is None else matchs
    scores = {str(m.get("match_id") or m["id"]): (m["h"], m["a"]) for m in matchs if m.get("h") is not None}
    nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]
        if mid in faits or mid not in scores or f["statut"] != "retenu":
            continue
        h, a = scores[mid]
        k, s = f["marche"].split("|", 1)
        nouveaux.append({"type": "resultat", "match_id": mid, "marche": f["marche"], "famille": f.get("famille"), "score": [h, a],
                         "gagne": regle.gagne(k, s, h, a), "cote": f["cote"], "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(res: list[dict[str, Any]], gels: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not res:
        return {"matchs": 0}
    g = sum(l["gagne"] for l in res)
    jours = sorted(gels[l["match_id"]]["fiche"]["jour"] for l in res)
    cotes = [l["cote"] for l in res if l.get("cote")]
    gain = sum((l["cote"] if l["gagne"] else 0) - 1 for l in res if l.get("cote"))
    return {"matchs": len(res), "gagnes": g, "reussite": round(g / len(res), 4), "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None,
            "rendement": round(gain / len(cotes), 4) if cotes else None, "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]], p: dict[str, Any]) -> dict[str, Any]:
    """Bilan réel : seulement les pronostics gelés avant le coup d'envoi, matchs terminés ; au total, par famille et par pari."""
    gels = derniers_pronostics(lignes)
    res = [l for l in lignes if l["type"] == "resultat" and l["match_id"] in gels]
    fam = lambda l: gels[l["match_id"]]["fiche"].get("famille")
    return {"tout": _stats(res, gels), **{k: _stats([l for l in res if fam(l) == k], gels) for k in p["familles"]},
            "par_marche": {regle.cle(r): _stats([l for l in res if gels[l["match_id"]]["fiche"].get("regle") == i], gels) for i, r in enumerate(p["regles"])}}


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, etude_chemin: Path = ETUDE) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    p = regle.charger_parametres()
    lignes = _lire(journal)
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    gels = derniers_pronostics(lignes)
    a_venir, en_cours, reglees = [], [], []
    for mid, l in tous.items():
        f = dict((gels.get(mid) or l)["fiche"])
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or f["statut"] != "retenu":
            continue
        if mid in res:
            if ko < maintenant - timedelta(days=JOURS_REGLES_AFFICHES):
                continue
            f["score"], f["resultat"] = res[mid]["score"], "WIN" if res[mid]["gagne"] else "LOSS"
            reglees.append(f)
        elif ko > maintenant:
            a_venir.append(f)
        elif ko > maintenant - timedelta(hours=6):
            en_cours.append(f)
    try:
        et = json.loads(etude_chemin.read_text(encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        et = None
    tri = lambda f: (str(f.get("coup_d_envoi_utc")), f["domicile"])
    pp = {**p, "regles": [{**r, "nom": regle.libelle(r["marche"], r["issue"], "Domicile", "Extérieur"), "reussite_etude": round(regle.taux_etude(r), 4)}
                          for r in p["regles"]]}
    out = {"genere_le": maintenant.isoformat(timespec="seconds"), "version": p.get("version"), "parametres": pp,
           "onglets": [{"cle": "tout", "titre": "Tout"}] + [{"cle": k, "titre": v} for k, v in p["familles"].items()],
           "bilan": bilan(lignes, p), "etude": et, "mesures": regle.MESURES, "mesures_en_buts": sorted(regle.MESURES_EN_BUTS),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def rejeu(matchs: list[dict] | None = None, p: dict[str, Any] | None = None, entrees: dict[str, dict] | None = None) -> dict[str, Any]:
    """Information (pas un bilan réel) : le portefeuille rejoué sur les matchs joués de l'archive, cotes BetPawa prises avant le coup d'envoi."""
    p = p or regle.charger_parametres()
    matchs = charger_matchs(avec_futurs=False) if matchs is None else matchs
    entrees = entrees_europe() if entrees is None else entrees
    L = []
    for m in matchs:
        if m.get("h") is None or regle.competition(m.get("competition"), p) is None:
            continue
        e = _evaluer(m, p, entrees)
        if e["statut"] == "retenu":
            k, s = e["marche"].split("|", 1)
            L.append({"jour": m["jour"], "gagne": regle.gagne(k, s, m["h"], m["a"]), "cote": e["cote"], "regle": e["regle"],
                      "famille": regle.competition(m.get("competition"), p)})
    g = sum(x["gagne"] for x in L)
    jours = sorted(x["jour"] for x in L)
    return {"matchs": len(L), "gagnes": g, "reussite": round(g / len(L), 4) if L else None, "du": jours[0] if jours else None,
            "au": jours[-1] if jours else None, "cote_moyenne": round(sum(x["cote"] for x in L) / len(L), 3) if L else None,
            "par_regle": [{"n": sum(1 for x in L if x["regle"] == i), "gagnes": sum(x["gagne"] for x in L if x["regle"] == i)} for i in range(len(p["regles"]))],
            "par_competition": {k: {"n": sum(1 for x in L if x["famille"] == k), "gagnes": sum(x["gagne"] for x in L if x["famille"] == k)} for k in p["familles"]}}


def pipeline() -> None:
    matchs = charger_matchs()
    n = geler(matchs=matchs)
    r = resultats(matchs=matchs)
    pg = page()
    print(f"sigma europe : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} pronostic(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "geler": lambda: print(geler()), "resultats": lambda: print(resultats()), "page": lambda: print(len(page()["a_venir"])),
     "rejeu": lambda: print(json.dumps(rejeu(), ensure_ascii=False))}[cmd]()
