"""Suivi du moteur Élites en production. Usage : python -m moteur_elites.suivi [pipeline|geler|resultats|page|rejeu]

Marchés (un onglet chacun sur la page, plus l'onglet « Tout ») :
- victoire_domicile : règle propre à Élites (`regle.py`, étude `etude.py`) ;
- plus_1_5 : la sélection de l'onglet Catégories d'Analyse Verdict pour le plus de 1,5 buts, reprise telle quelle (`plus15.py`) ;
- dc_moins_4_5 : combiné « 1X et moins de 4,5 buts », règle propre à Élites (`regle.evaluer_1x45`, étude `etude.py`) ; cote affichée =
  cote BetPawa du combiné (« 1N|moins » de `dc_total_4.5`) ; sans elle, ou sous 1,26, le match n'est pas retenu (`regle.exiger_cote_combine`).
  (Le combiné « 1X et plus de 1,5 buts » a été retiré le 07/12/2026 : sa règle ne trouvait presque jamais une cote de 1,26 ou plus.)
- double_chance_1x : marché à règle de conditions (`regle.evaluer_regle`, paramètres `marches_regles`,
  étude `etude.py`) ; cote = celle du marché BetPawa indiqué dans les paramètres, dans son intervalle (1,26 au moins), sinon pas de pari.
  (X2 et moins de 3,5 buts ont été retirés le 07/12/2026 : leur avance sur la cote seule ne tenait que dans leur fourchette étroite.
  Leurs lignes déjà gelées restent dans le journal mais sont ignorées à la lecture, comme celles de tout marché retiré.)
Chaque fiche porte aussi `vf` : la carte d'Analyse Verdict du match (tableau des équipes, derniers matchs, ligne de pari), pour une carte identique.
Chaque ligne du journal porte son marché ; un match peut être retenu pour plusieurs marchés (une ligne par marché).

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
ZONES_CATEGORIES = ROOT / "data" / "verif_pronostics" / "categories_zones.json"
JOURS_REGLES_AFFICHES = 7
MARCHES = {
    "victoire_domicile": {"libelle": "Victoire à domicile", "onglet": "Victoire domicile", "gagne": lambda h, a: h > a},
    "plus_1_5": {"libelle": "Plus de 1,5 buts", "onglet": "+1,5 buts", "gagne": lambda h, a: h + a >= 2},
    "dc_moins_4_5": {"libelle": "1X et moins de 4,5 buts", "onglet": "1X −4,5 buts", "gagne": lambda h, a: h >= a and h + a <= 4},
    "double_chance_1x": {"libelle": "1X (handicap +0,5 domicile)", "onglet": "1X", "gagne": lambda h, a: h >= a},
}
COMBINES = {"dc_moins_4_5": ("un_x_moins45", "evaluer_1x45")}


def marche_de(l: dict[str, Any]) -> str:
    return l.get("marche") or "victoire_domicile"


def cle_de(l: dict[str, Any]) -> str:
    return f"{l['match_id']}|{marche_de(l)}"


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip() or "inconnu"
    except Exception:                                          # noqa: BLE001
        return "inconnu"


def _lire(journal: Path) -> list[dict[str, Any]]:
    if not journal.exists():
        return []
    lignes = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [l for l in lignes if marche_de(l) in MARCHES]          # marché retiré : ses lignes restent écrites, mais ne comptent plus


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


def _cote_de(m: dict[str, Any], marche: str, issue: str) -> float | None:
    try:
        c = float(((m.get("cotes") or {}).get(marche) or {}).get(issue))
    except (TypeError, ValueError):
        return None
    return c if c > 1 else None


def cote_domicile(m: dict[str, Any]) -> float | None:
    return _cote_de(m, "1x2", "1")


def cote_plus25(m: dict[str, Any]) -> float | None:
    return _cote_de(m, "over_under_2.5", "plus")


def cote_1x45(m: dict[str, Any]) -> float | None:
    return _cote_de(m, "dc_total_4.5", "1N|moins")


COTE_COMBINE = {"dc_moins_4_5": cote_1x45}


def evaluer_combine(m: dict[str, Any], marche: str, p: dict[str, Any]) -> dict[str, Any]:
    """Décision d'un combiné d'Élites en production : sa règle, puis la cote BetPawa du combiné exigée."""
    e = getattr(regle, COMBINES[marche][1])(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], cote_domicile(m), cote_plus25(m), p)
    return regle.exiger_cote_combine(e, COTE_COMBINE[marche](m), (p.get(COMBINES[marche][0]) or {}).get("cote_combine_min"))


def evaluer_regle(m: dict[str, Any], marche: str, p: dict[str, Any]) -> dict[str, Any]:
    """Décision d'un marché à règle de conditions en production : mesures du match, cote BetPawa du marché."""
    q = p["marches_regles"][marche]
    mes = regle.mesures(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], p["fenetre"],
                        [_cote_de(m, "1x2", k) for k in ("1", "N", "2")], [_cote_de(m, "over_under_2.5", k) for k in ("plus", "moins")])
    return regle.evaluer_regle(mes, _cote_de(m, *q["cote"]), q, p)


def fiche_regle(m: dict[str, Any], e: dict[str, Any], p: dict[str, Any], marche: str) -> dict[str, Any]:
    mes = e["mesures"]
    return {"match_id": str(m.get("match_id") or m["id"]), "jour": m["jour"], "heure": m.get("heure"), "coup_d_envoi_utc": m.get("coup_d_envoi_utc"),
            "competition": m.get("competition"), "domicile": m["domicile"], "exterieur": m["exterieur"], "statut": e["statut"],
            "marche": marche, "cote": e["cote"], "cotes_prises_le": m.get("cotes_prises_le"),
            "mesures": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in mes.items()},
            "conditions": e.get("conditions"), "raisons": e.get("raisons", []),
            "derniers_matchs": {"dom": derniers_matchs(m.get("dom_matchs"), True, m["jour"], p["fenetre"]),
                                "ext": derniers_matchs(m.get("ext_matchs"), False, m["jour"], p["fenetre"])}}


def _arrondi(r: dict[str, Any]) -> dict[str, Any]:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}


def derniers_matchs(lst: list[dict] | None, domicile: bool, jour: str, fenetre: int) -> list[dict[str, Any]]:
    return [{"date": str(x["date"])[:10], "adversaire": x.get("adversaire"), "marques": x.get("buts_marques_reels", x["buts_marques"]), "encaisses": x.get("buts_encaisses_reels", x["buts_encaisses"])}
            for x in regle.serie(lst, domicile, jour, fenetre)[::-1]]


def fiche(m: dict[str, Any], e: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
    """Ce qui est gelé et affiché pour un match : tout ce qu'il faut pour auditer la décision."""
    return {"match_id": str(m.get("match_id") or m["id"]), "jour": m["jour"], "heure": m.get("heure"), "coup_d_envoi_utc": m.get("coup_d_envoi_utc"),
            "competition": m.get("competition"), "domicile": m["domicile"], "exterieur": m["exterieur"], "statut": e["statut"],
            "marche": "victoire_domicile", "cote": e["cote"], "cotes_prises_le": m.get("cotes_prises_le"),
            "dom": _arrondi(e["dom"]), "ext": _arrondi(e["ext"]),
            "ecart_marques": round(e["ecart_marques"], 4) if "ecart_marques" in e else None,
            "ecart_encaisses": round(e["ecart_encaisses"], 4) if "ecart_encaisses" in e else None,
            "conditions": e.get("conditions"), "raisons": e.get("raisons", []),
            "derniers_matchs": {"dom": derniers_matchs(m.get("dom_matchs"), True, m["jour"], p["fenetre"]),
                         "ext": derniers_matchs(m.get("ext_matchs"), False, m["jour"], p["fenetre"])}}


def fiche_combine(m: dict[str, Any], e: dict[str, Any], p: dict[str, Any], marche: str = "dc_moins_4_5") -> dict[str, Any]:
    f = fiche(m, e, p)
    out = {**f, "marche": marche, "cote": COTE_COMBINE[marche](m), "cote_domicile": e.get("cote_1"), "cote_plus_2_5": e.get("cote_plus_2_5"),
           "cles": [e.get("cote_1"), e.get("cote_plus_2_5")]}
    if "moyenne_buts" in e:
        out["moyenne_buts"] = round(e["moyenne_buts"], 4)
    return out



def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], f["cote"]] + ([f["cles"]] if "cles" in f else []))


def _ligne(f: dict[str, Any], marche: str, maintenant: datetime, version: Any) -> dict[str, Any]:
    return {"type": "pronostic", "match_id": f["match_id"], "marche": marche, "gele_le": maintenant.isoformat(timespec="seconds"),
            "commit": _commit(), "version": version, "fiche": {**f, "marche": marche}}


def _avec_vf(f: dict[str, Any], marche: str, cartes: dict[str, dict]) -> dict[str, Any]:
    c = cartes.get(f["match_id"])
    if not c:
        return f
    return {**f, "vf": {k: v for k, v in c.items() if k != "paris"}, "pari": (c.get("paris") or {}).get(marche)}


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, matchs: list[dict] | None = None, p: dict[str, Any] | None = None,
          plus15: tuple | None = None) -> int:
    """`plus15` = (fiches retenues, cotes des matchs évalués[, cartes d'Analyse Verdict]) de `plus15.selection` ; None = calculé ici
    (une erreur n'empêche jamais la victoire à domicile ni le combiné)."""
    maintenant = maintenant or datetime.now(timezone.utc)
    p = p or regle.charger_parametres()
    matchs = charger_matchs() if matchs is None else matchs
    lignes = _lire(journal)
    dernier = {cle_de(l): _cle(l["fiche"]) for l in lignes if l["type"] == "pronostic"}
    derniere_fiche = {cle_de(l): l["fiche"] for l in lignes if l["type"] == "pronostic"}
    nouveaux = []

    def proposer(f: dict[str, Any], marche: str) -> None:
        c = f"{f['match_id']}|{marche}"
        if f["statut"] != "retenu" and c not in dernier:          # jamais retenu : rien à geler
            return
        if dernier.get(c) == _cle(f) and not ("vf" in f and "vf" not in (derniere_fiche.get(c) or {})):
            return                                              # même décision ; seule exception : la carte d'Analyse Verdict arrive (une ligne de plus)
        version = {"victoire_domicile": p.get("version"), **{k: (p.get(v[0]) or {}).get("version") for k, v in COMBINES.items()},
                   **{k: v.get("version") for k, v in (p.get("marches_regles") or {}).items()}}.get(marche, "categories")
        nouveaux.append(_ligne(f, marche, maintenant, version))
        dernier[c] = _cle(f)
        derniere_fiche[c] = f

    if plus15 is None:                                          # plus de 1,5 : sélection de l'onglet Catégories (+ cartes d'Analyse Verdict)
        try:
            from . import plus15 as P15
            plus15 = P15.selection(maintenant)
        except Exception as err:                               # noqa: BLE001
            print(f"élites : plus de 1,5 non évalué ({err})")
            plus15 = ({}, {}, {})
    retenus, evalues = plus15[0], plus15[1]
    cartes = plus15[2] if len(plus15) > 2 else {}
    for m in matchs:                                            # victoire à domicile : règle d'Élites
        ko = _ko(m.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or m.get("h") is not None:
            continue
        e = regle.evaluer(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], cote_domicile(m), p)
        proposer(_avec_vf(fiche(m, e, p), "victoire_domicile", cartes), "victoire_domicile")
        for marche, (cle_p, _) in COMBINES.items():              # combinés 1X : règle d'Élites, cote du combiné exigée
            if cle_p in p:
                proposer(_avec_vf(fiche_combine(m, evaluer_combine(m, marche, p), p, marche), marche, cartes), marche)
        for marche in p.get("marches_regles") or {}:            # 1X : règle de conditions
            if marche in MARCHES:
                proposer(_avec_vf(fiche_regle(m, evaluer_regle(m, marche, p), p, marche), marche, cartes), marche)
    for mid, cote in evalues.items():
        if mid in retenus:
            proposer(_avec_vf(retenus[mid], "plus_1_5", cartes), "plus_1_5")
        elif f"{mid}|plus_1_5" in derniere_fiche:              # retenu plus tôt, plus maintenant : le match sort avant le coup d'envoi
            ancien = derniere_fiche[f"{mid}|plus_1_5"]
            if _ko(ancien.get("coup_d_envoi_utc")) and _ko(ancien["coup_d_envoi_utc"]) > maintenant:
                proposer({**ancien, "statut": "ecarte", "cote": cote, "raisons": ["n'est plus retenu par l'onglet Catégories"]}, "plus_1_5")
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def derniers_pronostics(lignes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Pour chaque match et chaque marché (clé « match_id|marché »), la DERNIÈRE ligne « pronostic » écrite avant le coup d'envoi."""
    out: dict[str, dict] = {}
    for l in lignes:
        if l["type"] != "pronostic":
            continue
        ko, gel = _ko(l["fiche"].get("coup_d_envoi_utc")), _ko(l["gele_le"])
        if ko is None or gel is None or gel >= ko:
            continue
        out[cle_de(l)] = l
    return out


def resultats(journal: Path = JOURNAL, matchs: list[dict] | None = None) -> int:
    lignes = _lire(journal)
    faits = {cle_de(l) for l in lignes if l["type"] == "resultat"}
    matchs = charger_matchs(avec_futurs=False) if matchs is None else matchs
    scores = {str(m.get("match_id") or m["id"]): (m["h"], m["a"]) for m in matchs if m.get("h") is not None}
    nouveaux = []
    for c, l in derniers_pronostics(lignes).items():
        mid, marche = l["match_id"], marche_de(l)
        if c in faits or mid not in scores or l["fiche"]["statut"] != "retenu":
            continue
        h, a = scores[mid]
        nouveaux.append({"type": "resultat", "match_id": mid, "marche": marche, "score": [h, a], "gagne": bool(MARCHES[marche]["gagne"](h, a)),
                         "cote": l["fiche"]["cote"], "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(res: list[dict[str, Any]], gels: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not res:
        return {"matchs": 0}
    g = sum(l["gagne"] for l in res)
    jours = sorted(gels[cle_de(l)]["fiche"]["jour"] for l in res)
    cotes = [l["cote"] for l in res if l.get("cote")]
    return {"matchs": len(res), "gagnes": g, "reussite": round(g / len(res), 4), "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None,
            "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan réel : seulement les pronostics gelés avant le coup d'envoi, matchs terminés ; par marché et pour tous les marchés (« tout »)."""
    gels = derniers_pronostics(lignes)
    res = [l for l in lignes if l["type"] == "resultat" and cle_de(l) in gels]
    return {"tout": _stats(res, gels), **{m: _stats([l for l in res if marche_de(l) == m], gels) for m in MARCHES}}


def etude_plus15(chemin: Path = ZONES_CATEGORIES) -> dict[str, Any] | None:
    """Ce que l'étude de l'onglet Catégories dit du plus de 1,5 (matchs jamais vus pendant sa recherche) : lu dans sa table figée, rien n'est recalculé."""
    try:
        M = json.loads(chemin.read_text(encoding="utf-8"))["marches"]["Plus de 1,5"]
    except Exception:                                          # noqa: BLE001
        return None
    st = M["stats"]
    lignes = [{"periode": t, "n": st[k]["matchs"], "gagnes": st[k]["reussis"], "reussite": round(st[k]["reussis"] / st[k]["matchs"], 4)}
              for k, t in (("recherche_2000_2016", "2000-2016 (recherche)"), ("test_2017_2020", "2017-2020 (jamais vus)"), ("bloc_2025_26", "2025-26 (jamais vus)")) if st.get(k)]
    return {"seuil": M["seuil"], "version": M["version"], "periodes": lignes,
            "avec_cote": {"n": 125, "gagnes": 102, "reussite": 0.816, "note": "cote 1,24 ou plus, mesure du 25/11/2026 (docs/CATEGORIES_INTERVALLES.md)"}}


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, etude_chemin: Path = ETUDE) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    lignes = _lire(journal)
    res = {cle_de(l): l for l in lignes if l["type"] == "resultat"}
    tous: dict[str, dict] = {}
    for l in lignes:
        if l["type"] == "pronostic":
            tous[cle_de(l)] = l
    gels = derniers_pronostics(lignes)
    a_venir, en_cours, reglees = [], [], []
    for c, l in tous.items():
        f = {**(gels.get(c) or l)["fiche"], "marche": marche_de(gels.get(c) or l)}
        f["libelle"] = MARCHES[f["marche"]]["libelle"]
        ko = _ko(f.get("coup_d_envoi_utc"))
        if ko is None or f["statut"] != "retenu":
            continue
        if c in res:
            if ko < maintenant - timedelta(days=JOURS_REGLES_AFFICHES):
                continue
            f["score"], f["resultat"] = res[c]["score"], "WIN" if res[c]["gagne"] else "LOSS"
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
    tri = lambda f: (str(f.get("coup_d_envoi_utc")), f["domicile"], list(MARCHES).index(f["marche"]))
    out = {"genere_le": maintenant.isoformat(timespec="seconds"), "version": p.get("version"), "parametres": p,
           "onglets": [{"cle": "tout", "titre": "Tout"}] + [{"cle": k, "titre": v["onglet"], "libelle": v["libelle"]} for k, v in MARCHES.items()],
           "bilan": bilan(lignes), "etude": et, "etude_plus15": etude_plus15(),
           "mesures": regle.MESURES, "mesures_en_buts": sorted(regle.MESURES_EN_BUTS),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def rejeu(matchs: list[dict] | None = None, p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Information (pas un bilan réel) : la règle rejouée sur les matchs joués de l'archive, cotes BetPawa prises avant le coup d'envoi."""
    p = p or regle.charger_parametres()
    matchs = charger_matchs(avec_futurs=False) if matchs is None else matchs
    ret, comb = [], {k: [] for k in list(COMBINES) + [x for x in (p.get("marches_regles") or {}) if x in MARCHES]}
    for m in matchs:
        if m.get("h") is None:
            continue
        e = regle.evaluer(m.get("dom_matchs"), m.get("ext_matchs"), m["jour"], cote_domicile(m), p)
        if e["statut"] == "retenu":
            ret.append({"jour": m["jour"], "match": f"{m['domicile']} - {m['exterieur']}", "score": [m["h"], m["a"]], "gagne": m["h"] > m["a"], "cote": e["cote"]})
        for marche, (cle_p, _) in COMBINES.items():
            if cle_p in p and evaluer_combine(m, marche, p)["statut"] == "retenu":
                comb[marche].append({"jour": m["jour"], "gagne": bool(MARCHES[marche]["gagne"](m["h"], m["a"])), "cote": COTE_COMBINE[marche](m)})
        for marche in p.get("marches_regles") or {}:
            if marche in MARCHES:
                e = evaluer_regle(m, marche, p)
                if e["statut"] == "retenu":
                    comb[marche].append({"jour": m["jour"], "gagne": bool(MARCHES[marche]["gagne"](m["h"], m["a"])), "cote": e["cote"]})

    def res(L: list[dict]) -> dict[str, Any]:
        g = sum(x["gagne"] for x in L)
        jours = sorted(x["jour"] for x in L)
        cotes = [x["cote"] for x in L if x["cote"]]
        return {"matchs": len(L), "gagnes": g, "reussite": round(g / len(L), 4) if L else None, "du": jours[0] if jours else None,
                "au": jours[-1] if jours else None, "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None}
    return {**res(ret), **{k: res(v) for k, v in comb.items()}}


def pipeline() -> None:
    matchs = charger_matchs()
    n = geler(matchs=matchs)
    r = resultats(matchs=matchs)
    pg = page()
    par = {m: sum(f["marche"] == m for f in pg["a_venir"]) for m in MARCHES}
    print(f"élites : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), à venir : {par}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "geler": lambda: print(geler()), "resultats": lambda: print(resultats()), "page": lambda: print(len(page()["a_venir"])),
     "rejeu": lambda: print(json.dumps(rejeu(), ensure_ascii=False))}[cmd]()
