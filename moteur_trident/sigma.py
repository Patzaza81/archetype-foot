"""Onglet « Trident + Sigma » de la page Trident (Patrick, 18/12/2026).

Quand Sigma et/ou Trident désignent un favori (leur pari ne gagne que si une équipe gagne ou fait match nul), on combine leurs paris avec les
statistiques des deux équipes pour DÉDUIRE un pari. Deux scénarios gardés par l'étude (docs/TRIDENT_SIGMA.md) : cherchés sur la saison
jusqu'au 28/11, puis contrôlés sur le 29/11-16/12 que la recherche n'avait pas vu :
  A. un moteur désigne un favori et voit des buts, et ce favori marque 2 buts ou plus par match à son lieu
     -> « le favori marque 2 buts ou plus » (contrôle 21/26, 81 %) ;
  B. un moteur dit que l'adversaire marquera moins de 2,5 buts, et attaque de l'adversaire + défense du favori (buts par match à leur lieu)
     font 2,26 ou moins -> « favori ou nul + moins de 4,5 buts » (contrôle 52/65, 80 %).
Seuils dans parametres.json (« trident_sigma »). Paris de Sigma : sa dernière ligne gelée avant le coup d'envoi (data/sigma/journal.jsonl) ;
paris et mesures de Trident : `regle.evaluer` (matchs joués AVANT le match). Cote BetPawa >= 1,26 obligatoire. Journal gelé à part
(data/trident/sigma/), bilan réel à part. Autonome, hors tickets."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from pat_selection.suivi import _ajouter, _commit, _json, _ko, _lire, cartes_effectives, derniers_pronostics
from . import regle as R

DOSSIER = R.RACINE / "data" / "trident" / "sigma"
JOURNAL = DOSSIER / "journal.jsonl"
JOURNAL_SIGMA = R.RACINE / "data" / "sigma" / "journal.jsonl"
JOURS_REGLES_AFFICHES = 7
GRILLE = [(h, a) for h in range(8) for a in range(8)]

# pari : (libellé avec {fav}, gagné ?(h, a) pour un favori à domicile, cote BetPawa (groupe, issue) côté domicile / côté extérieur)
PARIS: dict[str, tuple[str, Callable[[int, int], bool], dict[str, tuple[str, str]]]] = {
    "fav_2plus": ("{fav} marque 2 buts ou plus", lambda f, o: f >= 2,
                  {"dom": ("over_under_domicile_1.5", "plus"), "ext": ("over_under_exterieur_1.5", "plus")}),
    "fav_dc_u45": ("{fav} ou nul + moins de 4,5 buts", lambda f, o: f >= o and f + o <= 4,
                   {"dom": ("dc_total_4.5", "1N|moins"), "ext": ("dc_total_4.5", "N2|moins")}),
}


def charger() -> dict[str, Any]:
    return R.charger()["trident_sigma"]


def _ens(f: Callable[[int, int], bool]) -> frozenset:
    return frozenset(k for k, (h, a) in enumerate(GRILLE) if f(h, a))


FAV_OU_NUL, FAV_GAGNE = _ens(lambda h, a: h >= a), _ens(lambda h, a: h > a)
PAS_DE_NUL = _ens(lambda h, a: h != a)


def miroir(S: frozenset) -> frozenset:
    return frozenset(GRILLE.index((a, h)) for k in S for h, a in [GRILLE[k]])


def ensemble_sigma(marche: str) -> frozenset:
    from moteur_sigma import regle as SR
    g, i = marche.split("|", 1)
    return _ens(lambda h, a: SR.gagne(g, i, h, a))


def ensemble_trident(marche: str) -> frozenset:
    return _ens(lambda h, a: R.gagne(marche, h, a))


def signaux(S: frozenset) -> list[str]:
    """Ce qu'un pari (orienté : le favori à domicile) dit du match, en signaux simples."""
    out = []
    res = [(n, v) for n, v in (("fav gagne", FAV_GAGNE), ("fav ou nul", FAV_OU_NUL), ("pas de nul", PAS_DE_NUL)) if S <= v]
    if res:
        out.append(min(res, key=lambda x: len(x[1]))[0])
    for l in (1.5, 2.5, 3.5, 4.5):
        if S <= _ens(lambda h, a: h + a < l):
            out.append(f"moins de {l} buts"); break
    for l in (2.5, 1.5, 0.5):
        if S <= _ens(lambda h, a: h + a > l):
            out.append(f"plus de {l} buts"); break
    for l in (0.5, 1.5, 2.5):
        if S <= _ens(lambda h, a: a < l):
            out.append(f"adv marque moins de {l}"); break
    return out


def favori(picks: list[tuple[str, frozenset]]) -> str | None:
    """'dom' / 'ext' quand un pari ne gagne que si cette équipe gagne ou fait nul ; deux moteurs en désaccord -> aucun favori."""
    cotes = set()
    for _, S in picks:
        if S <= FAV_OU_NUL:
            cotes.add("dom")
        elif S <= miroir(FAV_OU_NUL):
            cotes.add("ext")
    return cotes.pop() if len(cotes) == 1 else None


def mesures_fav(m: dict[str, Any], cote: str) -> dict[str, float | None]:
    f, a = ("h", "a") if cote == "dom" else ("a", "h")
    return {"fav_GF": m.get(f"{f}_GF"), "fav_GA": m.get(f"{f}_GA"), "adv_GF": m.get(f"{a}_GF"), "adv_GA": m.get(f"{a}_GA")}


def _n(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def evaluer(x: dict[str, Any], picks: list[tuple[str, str, frozenset]], mes: dict[str, Any], P: dict[str, Any]) -> list[dict[str, Any]]:
    """picks = [(moteur, libellé du pari, ensemble des scores gagnants)] ; mes = mesures de Trident. -> paris retenus (au plus un par scénario)."""
    cote = favori([(e, S) for e, _, S in picks])
    if cote is None:
        return []
    O = (lambda S: S) if cote == "dom" else miroir
    sig = {s for _, _, S in picks for s in signaux(O(S))}
    q = mesures_fav(mes, cote)
    if any(v is None for v in q.values()):
        return []
    nom = {"dom": x.get("domicile"), "ext": x.get("exterieur")}[cote]
    cotes = x.get("cotes_betpawa") or {}
    A, B = P["scenarios"]["A"], P["scenarios"]["B"]
    vus = "; ".join(f"{e} : {l}" for e, l, _ in picks)
    candidats = []
    if any(s.startswith("plus de") for s in sig) and q["fav_GF"] >= A["fav_buts_marques_min"]:
        candidats.append(("A", "fav_2plus", A, [f"{vus} : {nom} est le favori et des buts sont attendus",
                                                 f"{nom} marque {_n(q['fav_GF'])} buts par match à son lieu ({_n(A['fav_buts_marques_min'])} ou plus exigé)"]))
    if "adv marque moins de 2.5" in sig and q["adv_GF"] + q["fav_GA"] <= B["attaque_adv_defense_fav_max"]:
        candidats.append(("B", "fav_dc_u45", B, [f"{vus} : l'adversaire de {nom} doit marquer moins de 2,5 buts",
                                                  f"attaque de l'adversaire ({_n(q['adv_GF'])}) + défense de {nom} ({_n(q['fav_GA'])}) = "
                                                  f"{_n(q['adv_GF'] + q['fav_GA'])} buts par match, {_n(B['attaque_adv_defense_fav_max'])} au plus exigé"]))
    out = []
    for sc, cle, S, raisons in candidats:
        g, i = PARIS[cle][2][cote]
        c = (cotes.get(g) or {}).get(i)
        if c is None or float(c) < P["cote_min"]:
            continue
        out.append({"marche": cle, "lieu_favori": cote, "groupe": g, "issue": i, "libelle": PARIS[cle][0].format(fav=nom), "cote": float(c),
                    "scenario": sc, "palier": f"Scénario {sc}", "precision": S["precision"], "raisons": raisons})
    return out


def gagne(p: dict[str, Any], h: int, a: int) -> bool:
    f, o = (h, a) if p["lieu_favori"] == "dom" else (a, h)
    return bool(PARIS[p["marche"]][1](f, o))


def paris_sigma(journal: Path = JOURNAL_SIGMA) -> dict[str, tuple[str, str]]:
    """match_id -> (marché Sigma, libellé) : dernière ligne gelée du journal de Sigma, pari retenu."""
    from moteur_sigma import suivi as SS
    out = {}
    for mid, l in SS.derniers_pronostics(SS._lire(journal)).items():
        f = l["fiche"]
        if f.get("statut") == "retenu" and f.get("marche"):
            out[mid] = (f["marche"], f.get("libelle") or f["marche"])
    return out


def fiche(x: dict[str, Any], paris: list[dict[str, Any]], picks: list[tuple[str, str, frozenset]], P: dict[str, Any]) -> dict[str, Any]:
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if paris else "ecarte",
            "paris": paris, "moteurs": [{"moteur": e, "pari": l} for e, l, _ in picks], "version": P.get("version")}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], p["scenario"]) for p in f["paris"]], bool(f.get("categories")), f.get("version")])


def geler(maintenant: datetime, archive: dict, champ: Any, passe: Any, PT: dict[str, Any], journal: Path = JOURNAL,
          cartes: dict[str, dict] | None = None, categories: set[str] | None = None, sigma: dict[str, tuple[str, str]] | None = None) -> int:
    """Chaque match à venir : paris de Sigma (journal gelé) et de Trident, mesures de Trident -> scénarios A et B. Même règle d'écriture que Trident."""
    P = PT["trident_sigma"]
    sigma = paris_sigma() if sigma is None else sigma
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}
    fiches = []
    for x in archive.values():
        ko = _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        mid = str(x.get("match_id"))
        e = R.evaluer(x, champ, passe, PT)
        if not e or not e.get("mesures"):
            continue
        picks = []
        if mid in sigma:
            picks.append(("Sigma", sigma[mid][1], ensemble_sigma(sigma[mid][0])))
        if e.get("pari"):
            picks.append(("Trident", e["pari"]["libelle"], ensemble_trident(e["pari"]["marche"])))
        f = fiche(x, evaluer(x, picks, e["mesures"], P), picks, P)
        f["categories"] = mid in (categories or set())
        if f["statut"] != "retenu" and mid not in dernier:
            continue
        fiches.append(f)
    cartes = {} if cartes is None else cartes
    manquantes = {f["match_id"] for f in fiches if f["statut"] == "retenu"} - set(cartes)
    if manquantes:
        try:
            from moteur_sigma.suivi import cartes_vf
            cartes.update(cartes_vf(manquantes, maintenant))
        except Exception as err:                               # noqa: BLE001  (une carte manquante n'empêche jamais le gel)
            print(f"trident + sigma : cartes d'Analyse Verdict non calculées ({err})")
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


def resultats(archive: dict, journal: Path = JOURNAL) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    scores = {str(x.get("match_id")): ((x.get("score") or {}).get("buts_dom"), (x.get("score") or {}).get("buts_ext")) for x in archive.values()}
    nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]; h, a = scores.get(mid, (None, None))
        if mid in faits or h is None or a is None or f["statut"] != "retenu":
            continue
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a],
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "scenario": p["scenario"], "gagne": gagne(p, h, a)} for p in f["paris"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(paris: list[dict[str, Any]]) -> dict[str, Any]:
    if not paris:
        return {"paris": 0}
    g = sum(p["gagne"] for p in paris); jours = sorted(p["jour"] for p in paris)
    gain = sum((p["cote"] if p["gagne"] else 0) - 1 for p in paris)
    return {"paris": len(paris), "matchs": len({p["match_id"] for p in paris}), "gagnes": g, "reussite": round(g / len(paris), 4),
            "cote_moyenne": round(sum(p["cote"] for p in paris) / len(paris), 3), "rendement": round(gain / len(paris), 4), "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan réel : paris gelés avant le coup d'envoi, matchs terminés."""
    gels = derniers_pronostics(lignes)
    paris = [{"match_id": l["match_id"], "jour": gels[l["match_id"]]["fiche"]["jour"], **p}
             for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"]]
    return {"tout": _stats(paris), "par_scenario": {k: _stats([p for p in paris if p["scenario"] == k]) for k in ("A", "B")}}


def bloc_page(maintenant: datetime, PT: dict[str, Any], journal: Path = JOURNAL) -> dict[str, Any]:
    """Partie « trident_sigma » de data/trident/pronostics.json (même forme que la page Trident)."""
    P = PT["trident_sigma"]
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
    return {"parametres": P, "marches": [{"cle": k, "libelle": v[0].format(fav="Le favori")} for k, v in PARIS.items()], "bilan": bilan(lignes),
            "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
