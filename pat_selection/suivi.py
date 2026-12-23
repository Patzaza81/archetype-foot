"""Suivi de Pat sélection en production. Usage : python -m pat_selection.suivi [pipeline|page]

Même structure que Sigma et Élites : décision gelée AVANT le coup d'envoi dans un journal en ajout seul, résultats réels réglés ensuite,
page lue telle quelle par le navigateur (aucun calcul côté page).
Deux cas de la matrice (Patrick, 12/12/2026 : deux onglets, le travail passé n'est pas annulé), chacun son journal et sa page :
« buts » (`data/pat_selection/buts/`) et « points » (`data/pat_selection/points/`) ; et un troisième onglet « robustes »
(`data/pat_selection/robustes/`, `robuste.py`) : les pronostics des deux onglets qui passent toutes les épreuves ; un quatrième onglet
« classement » (`data/pat_selection/classement/`, `classement.py`, Patrick 15/12/2026) : victoire, double chance et combinés de la matrice
« Buts », validés seulement si l'avance au classement atteint le minimum de leur marché (+1,0 depuis le 16/12/2026 ; règle reprise par Robustes) ;
un cinquième onglet « btts » (`data/pat_selection/btts/`, `deux_marquent.py`, Patrick 23/12/2026) : les deux équipes marquent, règle à trois conditions. L'ancien `data/pat_selection/journal.jsonl`
(les deux règles mêlées) est conservé tel quel et n'est plus écrit : ses lignes ont été recopiées, chacune dans le journal de sa règle.
- geler()     : pour chaque match à venir de l'archive (tous les matchs ; marque « categories » pour ceux de l'onglet Catégories), étude de la matrice
                (`matrice.evaluer`) avec les cotes BetPawa du dernier run ; AJOUT d'une ligne « pronostic » au journal
                `data/pat_selection/journal.jsonl` quand le match a au moins un pari admis, ou quand un match déjà gelé change (autres paris,
                cote qui bouge, plus aucun pari). Rien n'est modifié ; la DERNIÈRE ligne écrite avant le coup d'envoi compte. Chaque fiche
                porte `vf` : la carte d'Analyse Verdict du match (tableau des équipes, derniers matchs, H2H).
- resultats() : une ligne « resultat » par match retenu dont le score est connu (chaque pari gagné ou non), jamais modifiée.
- page()      : `data/pat_selection/pronostics.json`, lu par `pronostics_pat.html`. Le bilan réel ne compte que les paris gelés avant le match.
Plusieurs paris par match possibles (un par marché admis). Aucun lien avec les autres moteurs, le Journal ni les tickets.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import classement as CL
from . import deux_marquent as DM
from . import matrice as M
from . import robuste as R

ROOT = Path(M.RACINE)
DOSSIER = ROOT / "data" / "pat_selection"
JOURNAL = DOSSIER / "points" / "journal.jsonl"
PAGE = DOSSIER / "points" / "pronostics.json"


def chemins(variante: str) -> tuple[Path, Path]:
    """-> (journal gelé, données de la page) du cas `variante`."""
    return DOSSIER / variante / "journal.jsonl", DOSSIER / variante / "pronostics.json"
JOURS_REGLES_AFFICHES = 7


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip() or "inconnu"
    except Exception:                                          # noqa: BLE001
        return "inconnu"


def fichiers(journal: Path) -> list[Path]:
    """Fichiers d'un journal, dans l'ordre : `journal.jsonl` (lignes écrites jusqu'au 14/12/2026, gardé tel quel) puis un fichier par mois
    `journal_AAAA-MM.jsonl` (Patrick, 14/12/2026 : aucun fichier n'approche la limite de 100 Mo de GitHub)."""
    mois = sorted(journal.parent.glob(f"{journal.stem}_????-??{journal.suffix}"))
    return ([journal] if journal.exists() else []) + mois


def _du_mois(journal: Path, l: dict[str, Any]) -> Path:
    """Fichier du mois où la ligne est écrite (heure du gel ou du règlement, UTC)."""
    m = str(l.get("gele_le") or l.get("regle_le") or "")[:7] or datetime.now(timezone.utc).strftime("%Y-%m")
    return journal.with_name(f"{journal.stem}_{m}{journal.suffix}")


def _lire(journal: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for fi in fichiers(journal) for l in fi.read_text(encoding="utf-8").splitlines() if l.strip()]


def _ajouter(journal: Path, lignes: list[dict[str, Any]]) -> None:
    """Ajout seul, dans le fichier du mois de chaque ligne ; rien n'est jamais réécrit."""
    if not lignes:
        return
    journal.parent.mkdir(parents=True, exist_ok=True)
    for l in lignes:
        with _du_mois(journal, l).open("a", encoding="utf-8") as f:
            f.write(json.dumps(l, ensure_ascii=False, separators=(",", ":")) + "\n")


def _json(x: Any) -> str:
    """Forme JSON normalisée (tuples = listes, clés triées) : comparer une carte calculée à celle relue du journal."""
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def cartes_effectives(lignes: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    """Carte d'Analyse Verdict valable pour chaque ligne « pronostic » (clé : id de la ligne). Depuis le 14/12/2026 (Patrick), la carte n'est
    écrite qu'une fois par match, puis seulement quand elle change : une ligne sans « vf » reprend la dernière carte écrite avant elle."""
    vf, out = {}, {}
    for l in lignes:
        if l["type"] != "pronostic":
            continue
        if "vf" in l["fiche"]:
            vf[l["match_id"]] = l["fiche"]["vf"]
        if l["match_id"] in vf:
            out[id(l)] = vf[l["match_id"]]
    return out


def _ko(x: Any) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except Exception:                                          # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def charger_archive() -> dict[str, dict[str, Any]]:
    """Archive de test, une version par match, calendrier de la dernière collecte (même lecture que la page Analyse Verdict)."""
    import archive_donnees_test as ADT
    import verif_pronostic as V
    return ADT.lire_archive(V.FLUX, None, ADT.calendrier_collecte(os.path.join(V.RACINE, "precalcul.json")))


def fiche(x: dict[str, Any], e: dict[str, Any]) -> dict[str, Any]:
    """Ce qui est gelé et affiché pour un match : tout ce qu'il faut pour auditer la décision."""
    paris = [{k: r[k] for k in ("marche", "libelle", "cote", "reussis", "matchs", "taux", "pire", "onglets", "epreuves") if k in r} for r in e["marches"] if r["admis"]]
    return {"match_id": str(x.get("match_id")), "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x.get("coup_d_envoi_utc"),
            "competition": x.get("competition"), "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu" if paris else "ecarte",
            "paris": paris, "profil": e["profil"], "conditions": e["conditions"], "matchs_historiques": e["matchs"], "n_dom": e["n_dom"], "n_ext": e["n_ext"],
            "attendus": e.get("attendus"),
            "marches": [{k: r[k] for k in ("marche", "reussis", "taux", "retenu", "cote", "admis", "onglets", "pire", "echecs", "filtre_plus15", "retenu_matrice", "classement") if k in r} for r in e["marches"]],
            "exemples": e["exemples"], **({"classement": e["classement"]} if e.get("classement") else {}),
            **({"meme_lieu": e["meme_lieu"]} if e.get("meme_lieu") else {})}


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["statut"], [(p["marche"], p["cote"], bool(p.get("etoile"))) for p in f["paris"]], bool(f.get("categories")), f.get("version")])   # règle changée : nouvelle ligne


ETOILE = "plus15"                       # marché de Pat sélection qui reçoit l'étoile
ETOILE_VERIF = "total_plus_1.5"         # le même marché dans l'onglet Catégories d'Analyse Verdict


def etoile(f: dict[str, Any], q: dict[str, Any]) -> None:
    """Onglet Robustes (Patrick, 13/12/2026) : le plus de 1,5 buts de l'onglet Catégories d'Analyse Verdict entre tel quel, avec une étoile en or.
    `q` = le pari de l'onglet Catégories (cote, réussite de sa catégorie, verdict). Si Robustes a déjà admis le plus de 1,5 pour ce match,
    le pari garde ses épreuves et reçoit l'étoile ; sinon il est ajouté sans épreuve (la règle est celle de l'onglet Catégories)."""
    cat = {"cote": q.get("cote"), "taux": q.get("taux"), "verdict": q.get("verdict")}
    p = next((p for p in f["paris"] if p["marche"] == ETOILE), None)
    if p is None:
        lib = next((l for k, l, _, _ in M.MARCHES if k == ETOILE), "Plus de 1,5 buts")
        f["paris"].append({"marche": ETOILE, "libelle": lib, "cote": q.get("cote"), "taux": q.get("taux"), "etoile": True, "categories_plus15": cat})
    else:
        p.update(etoile=True, categories_plus15=cat)
    f["statut"] = "retenu"


MOINS35_VERIF = "total_moins_3.5"       # moins de 3,5 buts de l'onglet Catégories : testé par les épreuves de Robustes (Patrick, 14/12/2026)
MOINS35_LIBELLE = "Moins de 3,5 buts"


def gagne(cle: str, h: int, a: int) -> bool:
    """Résultat d'un pari : les 10 marchés de la matrice, plus le moins de 3,5 buts venu de l'onglet Catégories."""
    return h + a <= 3 if cle == R.MOINS35 else M.gagne(cle, h, a)


def moins35_filtre(f: dict[str, Any], q: dict[str, Any], t: dict[str, Any]) -> None:
    """Onglet Robustes (Patrick, 14/12/2026) : le moins de 3,5 buts de l'onglet Catégories, passé au FILTRE (`robuste.filtre_moins35` -> t) :
    domicile qui marque peu chez lui, extérieur attendu à peu de buts (plus haut de trois calculs). Toujours montré dans les candidats du match ;
    le pari n'entre que s'il passe. Cote = celle de l'onglet Catégories. Bilan à part (`bilan.moins35_categories`)."""
    cat = {"cote": q.get("cote"), "taux": q.get("taux"), "verdict": q.get("verdict"), "hM": q.get("hM")}
    f["marches"].append({"marche": R.MOINS35, "reussis": None, "taux": None, "retenu": t["passe"], "cote": q.get("cote"), "admis": t["passe"],
                         "onglets": ["categories"], "echecs": t["echecs"], "filtre_moins35": t})
    if not t["passe"]:
        return
    f["paris"].append({"marche": R.MOINS35, "libelle": MOINS35_LIBELLE, "cote": q.get("cote"), "taux": None, "categories_moins35": cat, "filtre_moins35": t})
    f["statut"] = "retenu"


def moins35(f: dict[str, Any], q: dict[str, Any], t: dict[str, Any]) -> None:
    """Onglet Robustes (Patrick, 14/12/2026) : le moins de 3,5 buts proposé par l'onglet Catégories passe les épreuves de Robustes
    (`robuste.tester` -> t). Le test est toujours montré dans les candidats du match ; le pari n'entre que s'il réussit TOUTES les épreuves.
    `q` = le pari de l'onglet Catégories (sa cote est reprise telle quelle)."""
    cat = {"cote": q.get("cote"), "taux": q.get("taux"), "verdict": q.get("verdict")}
    f["marches"].append({"marche": R.MOINS35, "reussis": None, "taux": t["taux"], "retenu": t["passe"], "cote": q.get("cote"), "admis": t["passe"],
                         "onglets": ["categories"], "pire": t["pire"], "echecs": t["echecs"]})
    if not t["passe"]:
        return
    f["paris"].append({"marche": R.MOINS35, "libelle": MOINS35_LIBELLE, "cote": q.get("cote"), "taux": t["taux"], "pire": t["pire"],
                       "epreuves": t["epreuves"], "categories_moins35": cat})
    f["statut"] = "retenu"


def _sans_profil(x: dict[str, Any]) -> dict[str, Any]:
    """Match de l'étoile sans profil Pat sélection (moins de 5 matchs au même lieu cette saison) : fiche sans étude."""
    return {"marches": [], "profil": None, "conditions": [], "matchs": 0, "n_dom": None, "n_ext": None, "exemples": []}


def matchs_verdict(maintenant: datetime) -> tuple[dict[str, dict[str, Any]], set[str], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """-> (carte d'Analyse Verdict de chaque match à venir de la page, matchs de l'onglet Catégories, pari « plus de 1,5 buts » de l'onglet
    Catégories par match : l'étoile de l'onglet Robustes, Patrick 13/12/2026 ; pari « moins de 3,5 buts » de l'onglet Catégories par match :
    testé par les épreuves de Robustes, Patrick 14/12/2026). Même calcul que la page
    (`verif_pronostic.page_donnees` : fiche, bande de cote 1,24-1,25 limitée comme sur la page). Sert à MARQUER les matchs Catégories
    (Patrick, 12/12/2026 : Pat sélection travaille sur tous les matchs, le bilan montre aussi les seuls matchs Catégories)."""
    import verif_pronostic as V
    from moteur_elites.plus15 import _iso, carte_vf
    D = [fm for fm in V.page_donnees(0, _iso(maintenant))["matchs"] if fm.get("statut") == "a_venir"]
    hM = lambda fm: ((fm.get("categories") or {}).get("mesures") or {}).get("hM")        # buts marqués à domicile (fiche Catégories) : filtre du −3,5
    du_marche = lambda k: {str(fm["match_id"]): {**q, "hM": hM(fm)} for fm in D for q in ((fm.get("categories") or {}).get("paris") or []) if q.get("marche") == k}
    return ({str(fm["match_id"]): carte_vf(fm, {}) for fm in D}, {str(fm["match_id"]) for fm in D if fm.get("categories")},
            du_marche(ETOILE_VERIF), du_marche(MOINS35_VERIF))


def geler(maintenant: datetime | None = None, journal: Path = JOURNAL, archive: dict | None = None, P: dict | None = None,
          hist: M.Historique | None = None, cartes: dict[str, dict] | None = None, categories: set[str] | None = None,
          etoiles: dict[str, dict] | None = None, moins35s: dict[str, dict] | None = None) -> int:
    """Tous les matchs à venir. `categories` = match_id de l'onglet Catégories (marque « categories » de la fiche ; un changement avant le
    coup d'envoi écrit une nouvelle ligne). `cartes` = cartes d'Analyse Verdict déjà calculées ; celles qui manquent sont calculées ici
    (une erreur n'empêche jamais le gel). `etoiles` = pari « plus de 1,5 buts » de l'onglet Catégories par match (onglet Robustes seulement,
    réglage `etoile_categories`) ; None = page Analyse Verdict non lue : l'étoile déjà gelée d'un match est gardée telle quelle.
    `moins35s` = pari « moins de 3,5 buts » de l'onglet Catégories par match, avec hM (onglet Robustes seulement) : réglage
    `moins35_filtre` = passé au filtre (Patrick, 14/12/2026), sinon `moins35_categories` = passé aux épreuves (coupé) ; il entre s'il passe ; None = page non lue : le pari Catégories déjà gelé est testé à nouveau."""
    maintenant = maintenant or datetime.now(timezone.utc)
    P = P or M.charger()
    archive = charger_archive() if archive is None else archive
    hist = M.historique(archive, P) if hist is None else hist
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    vf_connu = {l["match_id"]: l["fiche"]["vf"] for l in lignes if l["type"] == "pronostic" and "vf" in l["fiche"]}   # dernière carte écrite
    avec_etoile = bool(P.get("etoile_categories"))
    if avec_etoile and etoiles is None:                         # page non lue : on ne retire pas une étoile faute d'information
        etoiles = {mid: p["categories_plus15"] for mid, f in dernier.items() for p in f.get("paris") or [] if p.get("etoile") and p.get("categories_plus15")}
    etoiles = (etoiles or {}) if avec_etoile else {}
    avec_m35 = bool(P.get("moins35_categories") or P.get("moins35_filtre"))
    if avec_m35 and moins35s is None:                          # page non lue : le pari Catégories déjà gelé reste candidat
        moins35s = {mid: p["categories_moins35"] for mid, f in dernier.items() for p in f.get("paris") or [] if p.get("categories_moins35")}
    moins35s = (moins35s or {}) if avec_m35 else {}
    fiches = []
    for x in archive.values():
        ko = _ko(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None or x.get("absent_de_la_collecte"):
            continue
        e = {"robustes": R.evaluer, "classement": CL.evaluer, "deux_marquent": DM.evaluer}.get(P.get("type"), M.evaluer)(x, hist, P)
        mid = str(x.get("match_id"))
        etoile_gelee = any(p.get("etoile") for p in (dernier.get(mid) or {}).get("paris") or [])
        if e is None and (mid in etoiles or etoile_gelee):     # sans profil : l'étoile entre, ou sort (nouvelle ligne « écarté »)
            e = _sans_profil(x)
        if e is None:                                           # moins de n_min matchs au même lieu : rien de nouveau à geler
            continue
        f = fiche(x, e)
        if mid in moins35s and e.get("profil"):                # sans profil : le moins de 3,5 ne peut pas être testé
            if P.get("moins35_filtre"):
                moins35_filtre(f, moins35s[mid], R.filtre_moins35(e, moins35s[mid].get("hM"), P["moins35_filtre"]))
            else:
                moins35(f, moins35s[mid], R.tester(x, hist, P, R.MOINS35, e["profil"]))
        if mid in etoiles:
            etoile(f, etoiles[mid])
        f["version"] = P.get("version")
        f["variante"] = P.get("variante")
        f["categories"] = f["match_id"] in (categories or set())
        if f["statut"] != "retenu" and f["match_id"] not in dernier:          # jamais retenu : rien à geler
            continue
        fiches.append(f)
    cartes = {} if cartes is None else cartes           # complété ici : le cas suivant n'a pas à recalculer les mêmes cartes
    manquantes = {f["match_id"] for f in fiches if f["statut"] == "retenu"} - set(cartes)
    if manquantes:
        try:
            from moteur_sigma.suivi import cartes_vf
            cartes.update(cartes_vf(manquantes, maintenant))
        except Exception as err:                               # noqa: BLE001
            print(f"pat sélection : cartes d'Analyse Verdict non calculées ({err})")
    nouveaux = []
    for f in fiches:
        if f["match_id"] in cartes and f["statut"] == "retenu":
            f["vf"] = cartes[f["match_id"]]
        d = dernier.get(f["match_id"])
        mid = f["match_id"]
        if d is not None and _cle(d) == _cle(f) and not ("vf" in f and mid not in vf_connu) and not (f.get("attendus") and not d.get("attendus")):
            continue                                            # même décision ; exceptions : la carte d'Analyse Verdict ou les buts attendus arrivent
        if "vf" in f:
            if mid in vf_connu and _json(vf_connu[mid]) == _json(f["vf"]):
                del f["vf"]                                     # carte déjà écrite pour ce match : pas recopiée (Patrick, 14/12/2026)
            else:
                vf_connu[mid] = f["vf"]
        nouveaux.append({"type": "pronostic", "match_id": f["match_id"], "gele_le": maintenant.isoformat(timespec="seconds"),
                         "commit": _commit(), "fiche": f})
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


def resultats(journal: Path = JOURNAL, archive: dict | None = None) -> int:
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    archive = charger_archive() if archive is None else archive
    scores = {str(x.get("match_id")): ((x.get("score") or {}).get("buts_dom"), (x.get("score") or {}).get("buts_ext")) for x in archive.values()}
    nouveaux = []
    for mid, l in derniers_pronostics(lignes).items():
        f = l["fiche"]
        h, a = scores.get(mid, (None, None))
        if mid in faits or h is None or a is None or f["statut"] != "retenu":
            continue
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a],
                         "paris": [{"marche": p["marche"], "cote": p["cote"], "gagne": gagne(p["marche"], h, a), **({"etoile": True} if p.get("etoile") else {}),
                                    **({"categories_moins35": True} if p.get("categories_moins35") else {})}
                                   for p in f["paris"]],
                         "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(paris: list[dict[str, Any]]) -> dict[str, Any]:
    """paris = [{match_id, jour, marche, cote, gagne}]"""
    if not paris:
        return {"paris": 0}
    g = sum(p["gagne"] for p in paris)
    jours = sorted(p["jour"] for p in paris)
    cotes = [p["cote"] for p in paris if p.get("cote")]
    gain = sum((p["cote"] if p["gagne"] else 0) - 1 for p in paris if p.get("cote"))
    return {"paris": len(paris), "matchs": len({p["match_id"] for p in paris}), "gagnes": g, "reussite": round(g / len(paris), 4),
            "cote_moyenne": round(sum(cotes) / len(cotes), 3) if cotes else None, "rendement": round(gain / len(cotes), 4) if cotes else None,
            "du": jours[0], "au": jours[-1]}


def bilan(lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan réel : seulement les paris gelés avant le coup d'envoi, matchs terminés ; au total et par marché, pour tous les matchs et
    pour les seuls matchs de l'onglet Catégories (marque gelée avec le pari)."""
    gels = derniers_pronostics(lignes)
    paris = [{"match_id": l["match_id"], "jour": gels[l["match_id"]]["fiche"]["jour"], "cat": bool(gels[l["match_id"]]["fiche"].get("categories")), **p}
             for l in lignes if l["type"] == "resultat" and l["match_id"] in gels for p in l["paris"]]
    cles = [k for k, _, _, _ in M.MARCHES] + ([R.MOINS35] if any(p["marche"] == R.MOINS35 for p in paris) else [])
    par = lambda L: {k: _stats([p for p in L if p["marche"] == k]) for k in cles}
    cat = [p for p in paris if p["cat"]]
    return {"tout": _stats(paris), "par_marche": par(paris), "categories": _stats(cat), "par_marche_categories": par(cat),
            "etoiles": _stats([p for p in paris if p.get("etoile")]), "moins35_categories": _stats([p for p in paris if p.get("categories_moins35")])}


def page(maintenant: datetime | None = None, journal: Path = JOURNAL, sortie: Path = PAGE, P: dict | None = None) -> dict[str, Any]:
    maintenant = maintenant or datetime.now(timezone.utc)
    P = P or M.charger()
    lignes = _lire(journal)
    res = {l["match_id"]: l for l in lignes if l["type"] == "resultat"}
    tous = {l["match_id"]: l for l in lignes if l["type"] == "pronostic"}
    gels = derniers_pronostics(lignes)
    vf = cartes_effectives(lignes)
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
           "variante": P.get("variante"),
           "parametres": {k: P[k] for k in ("n_min", "seuil", "cote_min", "medianes", "base", "mesures", "libelle", "titre", "type", "coupure", "pas", "etoile_categories", "marches_x1", "x1_points_ext_max", "plus15_filtre", "moins35_categories", "moins35_filtre", "j_min", "pourcentage", "avance_min", "etude", "cote_max", "part_min", "ecart_max") if k in P} | {"fenetre": M.FENETRE}
           | ({"avance_classement": {k: R.cas(P, P["avance_classement"])[k] for k in ("j_min", "avance_min")}} if P.get("avance_classement") else {}),
           "marches": [{"cle": k, "libelle": lib} for k, lib, _, _ in M.MARCHES if (k in P["avance_min"] if P.get("type") == "classement" else k == DM.MARCHE if P.get("type") == "deux_marquent" else True)] + ([{"cle": R.MOINS35, "libelle": MOINS35_LIBELLE}] if P.get("moins35_categories") or P.get("moins35_filtre") else []),
           "mesures": dict(M.MESURES),
           "bilan": bilan(lignes),
           "a_venir": sorted(a_venir, key=tri), "en_cours": sorted(en_cours, key=tri), "reglees": sorted(reglees, key=tri, reverse=True)}
    if P.get("type") == "deux_marquent":                       # chiffres de l'étude, montrés à part du bilan réel
        try:
            out["etude"] = json.loads((ROOT / P["etude"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    try:                                                       # filtre du championnat sur le moins de 3,5 (Patrick, 14/12/2026, mode mesure) : décision affichée, rien n'est retiré
        import filtre_championnat as FC
        FC.annoter_pat(out)
    except Exception as err:                                   # noqa: BLE001  (sans le filtre, la page reste publiée)
        out["filtre_championnat"] = {"erreur": str(err)}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


def pipeline() -> None:
    archive = charger_archive()
    hist = M.historique(archive, M.charger())               # mêmes matchs passés pour les deux cas (seules les conditions changent)
    maintenant = datetime.now(timezone.utc)
    try:
        cartes, cat, etoiles, m35 = matchs_verdict(maintenant)
    except Exception as err:                                   # noqa: BLE001  (sans la page Verdict : cartes calculées à part, aucune marque)
        print(f"pat sélection : page Analyse Verdict non lue ({err})")
        cartes, cat, etoiles, m35 = {}, set(), None, None      # None : les étoiles et les moins de 3,5 déjà gelés restent
    for v in M.variantes():
        P = M.charger(variante=v)
        journal, sortie = chemins(v)
        n = geler(maintenant, journal, archive, P, hist, cartes=cartes, categories=cat, etoiles=etoiles, moins35s=m35)
        r = resultats(journal, archive)
        pg = page(None, journal, sortie, P)
        print(f"pat sélection ({P['libelle']}) : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), {len(pg['a_venir'])} match(s) à venir, "
              f"{sum(len(f['paris']) for f in pg['a_venir'])} pari(s)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pipeline"
    {"pipeline": pipeline, "page": lambda: [print(v, len(page(None, *chemins(v), M.charger(variante=v))["a_venir"])) for v in M.variantes()]}[cmd]()
