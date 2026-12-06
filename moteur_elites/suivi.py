"""Suivi du moteur Élites en production. Usage : python -m moteur_elites.suivi [pipeline|geler|resultats|page|rejeu]

- geler()     : pour chaque match à venir de l'archive ARCHETYPE (`data/archive_test`, coup d'envoi > maintenant), décision de la règle
                (`regle.evaluer`) avec les cotes BetPawa du dernier run ; AJOUT d'une ligne « pronostic » au journal `data/elites/journal.jsonl`
                quand le match est retenu, ou quand un match déjà gelé change (cote qui bouge, match écarté). Aucune ligne n'est modifiée ;
                c'est la DERNIÈRE ligne écrite avant le coup d'envoi qui compte. Rien n'est écrit après le coup d'envoi.
- resultats() : pour les matchs dont la dernière ligne avant le coup d'envoi est « retenu » et dont le score est connu, ajoute UNE ligne
                « resultat » (victoire à domicile gagnée ou non), jamais modifiée.
- page()      : `data/elites/pronostics.json`, lu tel quel par `pronostics_elites.html` (le navigateur ne calcule rien). Le bilan réel ne
                compte que les pronostics gelés avant le match ; l'étude Football-Data (`docs/elites_etude.json`) est affichée à part.
- rejeu()     : information, avant branchement : la règle rejouée sur les matchs déjà joués de l'archive (cotes prises avant le coup d'envoi).
Aucun lien avec les autres moteurs, le Journal ni le générateur de tickets.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import regle

ROOT = Path(__file__).resolve().parent.parent
DOSSIER = ROOT / "data" / "elites"
JOURNAL = DOSSIER / "journal.jsonl"
PAGE = DOSSIER / "pronostics.json"
ETUDE = ROOT / "docs" / "elites_etude.json"
JOURS_REGLES_AFFICHES = 7


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip() or "inconnu"
    except Exception:                                          # noqa: BLE001
        return "inconnu"


def _lire(journal: Path) -> list[dict[str, Any]]:
    if not journal.exists():
        return []
    return [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines() if l.strip()]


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
    """Matchs de l'archive ARCHETYPE (même lecteur que les moteurs omega et Gamma : une version par match, cotes prises avant le coup d'envoi)."""
    from moteur_omega import donnees as D
    matchs, _ = D.charger_archive(avec_futurs=avec_futurs)
    return matchs


def cote_domicile(m: dict[str, Any]) -> float | None:
    try:
        c = float(((m.get("cotes") or {}).get("1x2") or {}).get("1"))
    except (TypeError, ValueError):
        return None
    return c if c > 1 else None


def _arrondi(r: dict[str, Any]) -> dict[str, Any]:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}


def derniers_matchs(lst: list[dict] | None, domicile: bool, jour: str, fenetre: int) -> list[dict[str, Any]]:
    return [{"date": str(x["date"])[:10], "adversaire": x.get("adversaire"), "marques": x["buts_marques"], "encaisses": x["buts_encaisses"]}
            for x in regle.serie(lst, domicile, jour, fenetre)[::-1]]


def fiche(m: dict[str, Any], e: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
    """Ce qui est gelé et affiché pour un match : tout ce qu'il faut pour auditer la décision."""
    return {"match_id": str(m.get("match_id") or m["id"]), "jour": m["jour"], "heure": m.get("heure"), "coup_d_envoi_utc": m.get("coup_d_envoi_utc"),
            "competition": m.get("competition"), "domicile": m["domicile"], "exterieur": m["exterieur"], "statut": e["statut"],
            "marche": "Victoire à domicile (1)", "cote": e["cote"], "cotes_prises_le": m.get("cotes_prises_le"),
            "dom": _arrondi(e["dom"]), "ext": _arrondi(e["ext"]),
            "ecart_marques": round(e["ecart_marques"], 4) if "ecart_marques" in e else None,
            "ecart_encaisses": round(e["ecart_encaisses"], 4) if "ecart_encaisses" in e else None,
            "conditions": e.get("conditions"), "raisons": e.get("raisons", []),
            "derniers_matchs": {"dom": derniers_matchs(m.get("dom_matchs"), True, m["jour"], p["fenetre"]),
                         "ext": derniers_matchs(m.get("ext_matchs"), False, m["jour"], p["fenetre"])}}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], f["cote"]])


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, matchs: list[dict] | None = None, p: dict[str, Any] | None = None) -> int:
    maintenant = maintenant or datetime.now(timezone.utc)
    p = p or regle.charger_parametres()
    matchs = charger_matchs() if matchs is None else matchs
    dernier = {l["match_id"]: _cle(l["fiche"]) for l in _lire(journal) if l["type"] == "pronostic"}
    nouveaux = []
    for m in matchs:
        ko = _ko(m.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or m.get("h") is not None:
            continue
        e = regle.evaluer(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], cote_domicile(m), p)
        f = fiche(m, e, p)
        mid = f["match_id"]
        if f["statut"] != "retenu" and mid not in dernier:          # jamais retenu : rien à geler
            continue
        if dernier.get(mid) == _cle(f):
            continue
        nouveaux.append({"type": "pronostic", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"),
                         "commit": _commit(), "version": p.get("version"), "fiche": f})
        dernier[mid] = _cle(f)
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
        if mid in faits or mid not in scores or l["fiche"]["statut"] != "retenu":
            continue
        h, a = scores[mid]
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a], "gagne": h > a, "cote": l["fiche"]["cote"],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    gels = derniers_pronostics(lignes)
    res = [l for l in lignes if l["type"] == "resultat" and l["match_id"] in gels]
    if not res:
        return {"matchs": 0}
    g = sum(l["gagne"] for l in res)
    jours = sorted(gels[l["match_id"]]["fiche"]["jour"] for l in res)
    return {"matchs": len(res), "gagnes": g, "reussite": round(g / len(res), 4), "cote_moyenne": round(sum(l["cote"] for l in res) / len(res), 3),
            "du": jours[0], "au": jours[-1]}


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, etude_chemin: Path = ETUDE) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    lignes = _lire(journal)
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous: dict[str, dict] = {}
    for l in lignes:
        if l["type"] == "pronostic":
            tous[l["match_id"]] = l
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
    p = regle.charger_parametres()
    out = {"genere_le": maintenant.isoformat(timespec="seconds"), "version": p.get("version"), "parametres": p,
           "bilan": bilan(lignes), "etude": et,
           "a_venir": sorted(a_venir, key=lambda f: str(f.get("coup_d_envoi_utc"))),
           "en_cours": sorted(en_cours, key=lambda f: str(f.get("coup_d_envoi_utc"))),
           "reglees": sorted(reglees, key=lambda f: str(f.get("coup_d_envoi_utc")), reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


def rejeu(matchs: list[dict] | None = None, p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Information (pas un bilan réel) : la règle rejouée sur les matchs joués de l'archive, cotes BetPawa prises avant le coup d'envoi."""
    p = p or regle.charger_parametres()
    matchs = charger_matchs(avec_futurs=False) if matchs is None else matchs
    ret = []
    for m in matchs:
        if m.get("h") is None:
            continue
        e = regle.evaluer(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], cote_domicile(m), p)
        if e["statut"] == "retenu":
            ret.append({"jour": m["jour"], "match": f"{m['domicile']} - {m['exterieur']}", "score": [m["h"], m["a"]], "gagne": m["h"] > m["a"], "cote": e["cote"]})
    g = sum(x["gagne"] for x in ret)
    jours = sorted(x["jour"] for x in ret)
    return {"matchs": len(ret), "gagnes": g, "reussite": round(g / len(ret), 4) if ret else None, "du": jours[0] if jours else None,
            "au": jours[-1] if jours else None, "cote_moyenne": round(sum(x["cote"] for x in ret) / len(ret), 3) if ret else None}


def pipeline() -> None:
    matchs = charger_matchs()
    n = geler(matchs=matchs)
    r = resultats(matchs=matchs)
    pg = page()
    print(f"élites : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} pronostic(s) à venir")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "geler": lambda: print(geler()), "resultats": lambda: print(resultats()), "page": lambda: print(len(page()["a_venir"])),
     "rejeu": lambda: print(json.dumps(rejeu(), ensure_ascii=False))}[cmd]()
