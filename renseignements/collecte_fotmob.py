"""Collecte FotMob des absents et des compositions — MODE MESURE (rien n'alimente les moteurs).

Décision de Patrick du 11/12/2026 : FotMob remplace la recherche Gemini (payante sur ce compte). Matchs suivis : ceux
de l'onglet Catégories d'Analyse Verdict (qui couvrent Best sélection), choisis par `renseignements.collecte`.

Passages (une page de championnat par compétition et par passage, puis une page par match) :
- `veille` : matchs de Catégories du lendemain (composition PROBABLE, absents) ;
- `avant_match` : matchs de Catégories dont le coup d'envoi est dans `avant_match_fenetre_minutes` ;
- `controle` : le lendemain, la composition OFFICIELLE des matchs déjà trouvés, pour mesurer la probable ;
- `bilan` : `data/renseignements/fotmob/bilan.json`.

Registre en ajout seulement `data/renseignements/fotmob/AAAA-MM-JJ.jsonl` (date du match) : une ligne par match et par
passage, même sans résultat. Une ligne n'est « transmissible » que si elle a été lue AVANT le coup d'envoi.

    python -m renseignements.collecte_fotmob --passage veille [--date AAAA-MM-JJ] [--max N]
    python -m renseignements.collecte_fotmob --passage avant_match
    python -m renseignements.collecte_fotmob --passage controle [--date AAAA-MM-JJ]
    python -m renseignements.collecte_fotmob --passage bilan
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from renseignements import collecte as C
from renseignements import fotmob as FM
from renseignements import registre as R

FICHIER_CONFIG = Path("config/fotmob.json")
DOSSIER = Path("data/renseignements/fotmob")
PASSAGES = ("veille", "avant_match", "controle", "bilan")


def charger_config(fichier: Path = FICHIER_CONFIG) -> dict[str, Any]:
    return json.loads(Path(fichier).read_text(encoding="utf-8"))


def _iso(t: datetime.datetime) -> str:
    return C._iso(t)


def _base(m: dict, passage: str, consulte_le: str) -> dict[str, Any]:
    return {"type": "fotmob", "match_id": m["match_id"], "passage": passage, "date_match": m["date"],
            "domicile": m["domicile"], "exterieur": m["exterieur"], "competition": m["competition"],
            "coup_d_envoi_utc": m["coup_d_envoi_utc"], "consulte_le": consulte_le}


def deja_fait(match_id: str, passage: str, date_match: str, dossier: Path = DOSSIER) -> bool:
    return any(l.get("match_id") == match_id and l.get("passage") == passage and l.get("resultat") in ("ok", "introuvable")
               for l in R.lire(date_match, dossier))


def collecter(matchs: list[dict], passage: str, cfg: dict[str, Any], lire: FM.Lecteur | None = None,
              maintenant: Callable[[], datetime.datetime] | None = None, dossier: Path = DOSSIER,
              dormir: Callable[[float], None] = time.sleep) -> dict[str, int]:
    lire = lire or (lambda chemin: FM.lire_page(chemin, cfg.get("delai_page_secondes", 20)))
    maintenant = maintenant or (lambda: datetime.datetime.now(datetime.timezone.utc))
    ligues: dict[str, Any] = cfg.get("ligues") or {}
    pages_ligue: dict[int, tuple[list[dict] | None, str | None]] = {}
    compte: dict[str, int] = {}
    pause = float(cfg.get("pause_entre_pages_secondes", 2))

    def page(chemin: str):
        donnees, erreur = lire(chemin)
        dormir(pause)
        return donnees, erreur

    for m in matchs:
        if deja_fait(m["match_id"], passage, m["date"], dossier):
            continue
        ligne = _base(m, passage, _iso(maintenant()))
        lid = ligues.get(m["competition"])
        if not lid:
            ligne["resultat"] = "ligue_inconnue"
        else:
            if lid not in pages_ligue:
                d, err = page(f"/leagues/{lid}/fixtures/x")
                pages_ligue[lid] = (FM.rencontres(d) if d else None, err)
            liste, err = pages_ligue[lid]
            ligne["fotmob_ligue"] = lid
            if liste is None:
                ligne.update(resultat="erreur", erreur=f"championnat : {err}")
            else:
                r, res = FM.trouver_rencontre(m, liste, cfg.get("seuil_noms", 0.75), cfg.get("tolerance_minutes", 180))
                ligne["resultat"] = res
                if r:
                    d, err = page(r["lien"])
                    ligne["consulte_le"] = _iso(maintenant())
                    ligne["lien"] = r["lien"]
                    if not d:
                        ligne.update(resultat="erreur", erreur=f"match : {err}")
                    else:
                        lu = FM.lire_match(d)
                        if lu["fotmob_id"] and lu["fotmob_id"] != r["id"]:
                            ligne.update(resultat="erreur", erreur="la page ne correspond pas à la rencontre")
                        else:
                            ligne.update(lu)
                            ligne["transmissible"] = (not lu["commence"]) and ligne["consulte_le"] < m["coup_d_envoi_utc"]
        compte[ligne["resultat"]] = compte.get(ligne["resultat"], 0) + 1
        R.ajouter([ligne], m["date"], dossier)
        print(f"  {m['coup_d_envoi_utc']} {m['domicile']} - {m['exterieur']} ({m['competition']}) : {ligne['resultat']}"
              + (f", {ligne.get('type_composition')}, absents {sum(len(e['absents']) for e in ligne['equipes'].values())}"
                 if ligne["resultat"] == "ok" else ""))
    return compte


def a_controler(date_match: str, dossier: Path = DOSSIER) -> list[dict]:
    """Matchs trouvés ce jour-là et pas encore contrôlés (un seul par match)."""
    lignes = list(R.lire(date_match, dossier))
    faits = {l["match_id"] for l in lignes if l.get("passage") == "controle" and l.get("resultat") == "ok"}
    vus, sortie = set(), []
    for l in lignes:
        if l.get("resultat") == "ok" and l.get("lien") and l["match_id"] not in faits and l["match_id"] not in vus:
            vus.add(l["match_id"])
            sortie.append(l)
    return sortie


def controler(date_match: str, cfg: dict[str, Any], lire: FM.Lecteur | None = None,
              maintenant: Callable[[], datetime.datetime] | None = None, dossier: Path = DOSSIER,
              dormir: Callable[[float], None] = time.sleep) -> dict[str, int]:
    lire = lire or (lambda chemin: FM.lire_page(chemin, cfg.get("delai_page_secondes", 20)))
    maintenant = maintenant or (lambda: datetime.datetime.now(datetime.timezone.utc))
    compte: dict[str, int] = {}
    for l in a_controler(date_match, dossier):
        m = {k: l[k] for k in ("match_id", "domicile", "exterieur", "competition", "coup_d_envoi_utc")}
        m["date"] = l["date_match"]
        ligne = _base(m, "controle", _iso(maintenant()))
        ligne["lien"] = l["lien"]
        d, err = lire(l["lien"])
        dormir(float(cfg.get("pause_entre_pages_secondes", 2)))
        if not d:
            ligne.update(resultat="erreur", erreur=f"match : {err}")
        else:
            lu = FM.lire_match(d)
            if not lu["termine"]:
                ligne["resultat"] = "pas_termine"
            else:
                ligne.update(lu)
                ligne["resultat"] = "ok"
        compte[ligne["resultat"]] = compte.get(ligne["resultat"], 0) + 1
        R.ajouter([ligne], l["date_match"], dossier)
    return compte


def bilan(dossier: Path = DOSSIER) -> dict[str, Any]:
    """Couverture et justesse de la composition annoncée (titulaires annoncés réellement titulaires), séparée par type
    de composition : `predicted` (probable selon FotMob) n'est pas `lastStarting11` (simple dernier onze aligné)."""
    dossier = Path(dossier)
    dates = sorted(f.stem for f in dossier.glob("????-??-??.jsonl"))
    par_resultat: dict[str, int] = {}
    matchs_suivis, matchs_trouves = set(), set()
    par_type: dict[str, dict[str, int]] = {}
    for date in dates:
        lignes = list(R.lire(date, dossier))
        officielles = {l["match_id"]: l for l in lignes if l.get("passage") == "controle" and l.get("resultat") == "ok"
                       and l.get("type_composition") == "standard"}
        derniere: dict[str, dict] = {}
        for l in lignes:
            if l.get("passage") in ("veille", "avant_match"):
                matchs_suivis.add(l["match_id"])
                par_resultat[l["resultat"]] = par_resultat.get(l["resultat"], 0) + 1
                if l.get("resultat") == "ok" and l.get("transmissible"):
                    matchs_trouves.add(l["match_id"])
                    if l["consulte_le"] >= derniere.get(l["match_id"], {}).get("consulte_le", ""):
                        derniere[l["match_id"]] = l
        for mid, l in derniere.items():
            o = officielles.get(mid)
            if not o:
                continue
            t = par_type.setdefault(str(l.get("type_composition")), {"matchs": 0, "titulaires_prevus": 0,
                                                                   "titulaires_prevus_justes": 0})
            t["matchs"] += 1
            for cote in ("domicile", "exterieur"):
                p = {FM.normaliser(n) for n in l["equipes"][cote]["titulaires"]}
                r = {FM.normaliser(n) for n in o["equipes"][cote]["titulaires"]}
                t["titulaires_prevus"] += len(p)
                t["titulaires_prevus_justes"] += len(p & r)
    b = {"periode": [dates[0], dates[-1]] if dates else None, "matchs_suivis": len(matchs_suivis),
         "matchs_trouves_avant_coup_d_envoi": len(matchs_trouves), "lignes_par_resultat": par_resultat,
         "comparaison_a_la_composition_officielle": par_type}
    for t in par_type.values():
        t["taux_titulaires_justes"] = round(t["titulaires_prevus_justes"] / t["titulaires_prevus"], 3) \
            if t["titulaires_prevus"] else None
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "bilan.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
    return b


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--passage", choices=PASSAGES, required=True)
    ap.add_argument("--date", help="date des matchs (AAAA-MM-JJ), heure de Paris")
    ap.add_argument("--max", type=int)
    a = ap.parse_args(argv)
    cfg = charger_config()
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    if a.passage == "bilan":
        print(json.dumps(bilan(), ensure_ascii=False, indent=1))
        return 0
    if a.passage == "controle":
        date = a.date or (maintenant.astimezone(ZoneInfo("Europe/Paris")).date() - datetime.timedelta(days=1)).isoformat()
        print(f"Contrôle des compositions officielles du {date}")
        print(controler(date, cfg))
        return 0
    matchs = (C.selection_veille(cfg, maintenant, a.date) if a.passage == "veille"
              else C.selection_avant_match(cfg, maintenant))
    if a.max:
        matchs = matchs[: a.max]
    print(f"{len(matchs)} match(s) de l'onglet Catégories à lire ({a.passage})")
    print(collecter(matchs, a.passage, cfg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
