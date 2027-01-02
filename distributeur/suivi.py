"""Suivi du distributeur. Usage : python -m distributeur.suivi [pipeline|reconstituer|verifier]

- geler_tous() : tous les paris des spécialistes sur les matchs à venir (configuration en vigueur depuis le 01/01/2027), une ligne par pari.
- geler()      : ancienne configuration, un pari par match à venir ; une ligne au journal `data/distribution/journal_AAAA-MM.jsonl` quand le pari change (ou est retiré).
                 La DERNIÈRE ligne avant le coup d'envoi compte. Ajout seulement ; chaque ligne porte l'empreinte de la précédente.
- resultats()  : une ligne par pari dont le score est connu.
- publier()    : `data/distribution/abonnes.json` (complet, hors du site) et `site/donnees/*.json` (ce que tout visiteur peut lire).
                 Accès « ouvert » : tout est public. Accès « abonnes » : les paris à venir réservés sont publiés SANS le pari.
- reconstituer(): une seule fois, paris déjà gelés par les quatre sources avant l'ouverture, réunis avec la même règle. Compté à part."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from archetype_selector.sources import empreinte_chainee, rupture_chaine
from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from moteur_moteurs import sources as SRC
from . import filtres as FI
from . import regle as R

DOSSIER = R.RACINE / "data" / "distribution"
SITE = R.RACINE / "site" / "donnees"
COMMERCIAL = R.RACINE / "config" / "commercial.json"
SOURCES = {"Élites": SRC.elites, "Sigma": SRC.sigma, "Pat sélection – Robustes": SRC.pat, "Analyse Verdict – onglet Catégories": SRC.verdict_onglets, "Selector": SRC.selector}
NOMS = {"Pat sélection – Robustes": "Robustes", "Analyse Verdict – onglet Catégories": "Catégories"}      # noms montrés dans le classement
EN_COURS = timedelta(hours=3)


def _json(o: Any) -> str:
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _ecrire(chemin: Path, o: Any) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(_json(o), encoding="utf-8")


# ---------------------------------------------------------------- journal
def fichiers(dossier: Path = DOSSIER) -> list[Path]:
    return sorted(dossier.glob("journal_*.jsonl"))


def lire(dossier: Path = DOSSIER) -> list[dict[str, Any]]:
    return [json.loads(l) for f in fichiers(dossier) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def ajouter(corps: list[dict[str, Any]], maintenant: datetime, dossier: Path = DOSSIER) -> None:
    if not corps:
        return
    if verifier(dossier) is not None:
        raise ValueError("journal du distributeur altéré : rien n'est ajouté")
    f = dossier / f"journal_{maintenant:%Y-%m}.jsonl"
    lignes = lire(dossier)
    prec = lignes[-1]["empreinte"] if lignes else ""
    dossier.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as h:
        for c in corps:
            prec = empreinte_chainee(prec, c)
            h.write(_json({**c, "empreinte": prec}) + "\n")


def verifier(dossier: Path = DOSSIER) -> int | None:
    """None si la chaîne d'empreintes est intacte, sinon le numéro de la première ligne fausse (tous mois à la suite)."""
    return rupture_chaine([(i, "", l) for i, l in enumerate(lire(dossier), 1)])


def effectifs(lignes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """match_id -> dernière décision écrite avant le coup d'envoi (pari ou retrait)."""
    out = {}
    for l in lignes:
        if l["type"] in ("pari", "retrait") and SRC._t(l["gele_le"]) < SRC._t(l["coup_d_envoi_utc"]):
            out[l["match_id"]] = l
    return out


def paris_en_vigueur(lignes: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """(match_id, marché) -> dernier pari écrit avant le coup d'envoi et non retiré. Une ligne `multi` (depuis le 01/01/2027) est un pari parmi
    plusieurs ; une ligne d'avant remplaçait tout le match ; un retrait sans marché retire tout le match."""
    E: dict[str, dict[str, dict]] = {}
    for l in lignes:
        if l["type"] not in ("pari", "retrait") or SRC._t(l["gele_le"]) >= SRC._t(l["coup_d_envoi_utc"]):
            continue
        m = E.setdefault(l["match_id"], {})
        if l["type"] == "retrait" and "marche" in l:
            m.pop(l["marche"], None)
            continue
        if l["type"] == "retrait" or not l.get("multi"):
            m.clear()
        if l["type"] == "pari":
            m[l["marche"]] = l
    return {(mid, k): l for mid, m in E.items() for k, l in m.items()}


# ---------------------------------------------------------------- décision
def lire_sources(P: dict[str, Any]) -> list[dict[str, Any]]:
    """Paris gelés des seules sources publiées. Une source illisible arrête tout : mieux vaut garder la page d'avant qu'une page amputée."""
    noms = {s["source"] for s in P["specialistes"]}
    return [p for n in SOURCES if n in noms for p in SOURCES[n]() if p["source"] == n]


def pari(x: dict[str, Any], c: dict[str, Any], maintenant: datetime, version: str | None = None) -> dict[str, Any]:
    return {"type": "pari", "match_id": str(x["match_id"]), "gele_le": maintenant.isoformat(timespec="seconds"), "jour": x["date"],
            "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": x["coup_d_envoi_utc"], "competition": x.get("competition"), "domicile": x["domicile"],
            "exterieur": x["exterieur"], "marche": c["marche"], "cote": c["cote"], "source": c["source"], "source_gelee_le": c["gele_le"], "lieu": c["lieu"],
            **({"niveau": 2, "bilan": c["bilan"]} if c.get("niveau") == 2 else {}), **({"config": version} if version else {})}


def geler(archive: dict[str, Any], paris: list[dict[str, Any]], P: dict[str, Any], maintenant: datetime, dossier: Path = DOSSIER,
          autres: list[dict[str, Any]] | None = None, scores: dict[str, tuple[int, int]] | None = None) -> int:
    """`autres` = paris gelés de TOUS les moteurs : seconde liste, pour les matchs sans pari dans la première."""
    lignes = lire(dossier)
    regles = [l for l in lignes if l["type"] == "resultat"]
    C = R.candidats(paris, P, R.suspendus(regles, P))
    B = R.bilans(autres or [], scores or {}, maintenant.strftime("%Y-%m-%dT%H:%M:%SZ"))
    par_match: dict[str, list] = {}
    for p in autres or []:
        par_match.setdefault(str(p["match_id"]), []).append(p)
    dernier = {l["match_id"]: l for l in lignes if l["type"] in ("pari", "retrait")}
    nouveaux = []
    pris = {R.rencontre(l): k for k, l in dernier.items() if l["type"] == "pari"}      # une rencontre = un seul pari, même sous deux identifiants
    for x in archive.values():
        mid, ko = str(x.get("match_id")), SRC._t(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None:
            continue
        c = None if x.get("absent_de_la_collecte") else R.choisir(x, C.get(mid) or [], P)
        if c is None and autres is not None and not x.get("absent_de_la_collecte"):
            c = R.second_choix(x, C.get(mid) or [], par_match.get(mid) or [], B, P)
        d = dernier.get(mid)
        actif = d is not None and d["type"] == "pari"
        if c is None:
            if actif:
                nouveaux.append({"type": "retrait", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"), "coup_d_envoi_utc": x["coup_d_envoi_utc"]})
            continue
        n = pari(x, c, maintenant, P.get("version"))
        if pris.setdefault(R.rencontre(n), mid) != mid:
            continue
        if actif and all(d.get(k) == n[k] for k in ("marche", "cote", "source", "coup_d_envoi_utc")) and d.get("niveau", 1) == n.get("niveau", 1):
            continue
        nouveaux.append(n)
    ajouter(nouveaux, maintenant, dossier)
    return len(nouveaux)


def geler_tous(archive: dict[str, Any], paris: list[dict[str, Any]], P: dict[str, Any], maintenant: datetime, dossier: Path = DOSSIER) -> int:
    """Tous les paris des spécialistes sur les matchs à venir (Patrick, 01/01/2027 : « rien n'est exclu »), une ligne par pari. Un pari que son moteur
    ne donne plus, ou un match qui n'est plus au calendrier, est retiré."""
    lignes = lire(dossier); E = paris_en_vigueur(lignes); C = R.candidats(paris, P)
    juge = FI.evaluateur(archive, FI.charger()) if P.get("filtres") else None      # étoile : le filtre du marché, gelé avec le pari
    instant = maintenant.isoformat(timespec="seconds"); nouveaux = []
    pris = {R.rencontre(l): mid for (mid, _), l in E.items()}
    for x in archive.values():
        mid, ko = str(x.get("match_id")), SRC._t(x.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant or (x.get("score") or {}).get("buts_dom") is not None:
            continue
        L = {} if x.get("absent_de_la_collecte") else {c["marche"]: c for c in C.get(mid) or []}
        if L and pris.setdefault(R.rencontre(x), mid) != mid:
            continue
        nouveaux += [{"type": "retrait", "match_id": mid, "marche": k, "gele_le": instant, "coup_d_envoi_utc": x["coup_d_envoi_utc"]} for (m, k) in E if m == mid and k not in L]
        for k, c in L.items():
            n = {**pari(x, {**c, "lieu": R.au_lieu(x, k)}, maintenant, P.get("version")), "multi": True, **({"filtre": juge(x, c)} if juge else {})}
            d = E.get((mid, k))
            if not (d and d.get("multi") and all(d.get(z) == n[z] for z in ("cote", "source", "coup_d_envoi_utc")) and d.get("filtre") == n.get("filtre")):
                nouveaux.append(n)
    ajouter(nouveaux, maintenant, dossier)
    return len(nouveaux)


def resultats(scores: dict[str, tuple[int, int]], maintenant: datetime, dossier: Path = DOSSIER) -> int:
    lignes = lire(dossier)
    faits = {(l["match_id"], l["marche"]) for l in lignes if l["type"] == "resultat"}
    out = []
    for (mid, k), l in paris_en_vigueur(lignes).items():
        if (mid, k) in faits or mid not in scores or SRC._t(l["coup_d_envoi_utc"]) > maintenant:
            continue
        h, a = scores[mid]
        out.append({"type": "resultat", "match_id": mid, "regle_le": maintenant.isoformat(timespec="seconds"), "score": [h, a], "marche": l["marche"],
                    "cote": l["cote"], "source": l["source"], "gagne": bool(MK.gagne(l["marche"], h, a)),
                    **({"niveau": 2} if l.get("niveau") == 2 else {})})
    ajouter(out, maintenant, dossier)
    return len(out)


# ---------------------------------------------------------------- publication
def _n(v: float | None) -> str:
    return "—" if v is None else f"{v:.1f}".replace(".", ",")


def raison(l: dict[str, Any], P: dict[str, Any] | None = None) -> str:
    if l.get("niveau") == 2:                                   # seconde liste : la preuve est le bilan de ce type de pari
        r = R.specialiste(l, P) if P else None
        g, n = P["specialistes"][r]["histoire"] if r is not None else l["bilan"][:2]
        return f"Ce type de pari a réussi {g} fois sur {n} " + ("dans les anciennes saisons." if r is not None else "ces dernières semaines.")
    d, e = l["lieu"]["dom"], l["lieu"]["ext"]
    if not d["joues"] or not e["joues"]:
        return "Trop peu de matchs au même lieu pour le vérifier chez les deux équipes."
    return f"Passé {d['passe']} fois sur {d['joues']} chez {l['domicile']} et {e['passe']} fois sur {e['joues']} quand {l['exterieur']} se déplace."


def explication(l: dict[str, Any]) -> str:
    d, e = l["lieu"]["dom"], l["lieu"]["ext"]
    b = lambda v: "but" if (v or 0) < 2 else "buts"
    return (f"À domicile, {l['domicile']} marque {_n(d['marques'])} {b(d['marques'])} par match et en encaisse {_n(d['encaisses'])}. "
            f"À l'extérieur, {l['exterieur']} marque {_n(e['marques'])} {b(e['marques'])} par match et en encaisse {_n(e['encaisses'])}.")


def _lire_json(chemin: Path) -> dict[str, Any]:
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _preuves(P: dict[str, Any], finis: list[dict[str, Any]]) -> dict[int, dict[str, list]]:
    """Rang du spécialiste -> `histoire` [réussis, paris, première saison, dernière saison] et `recents` [réussis, paris, du, au] sur les paris
    gelés avant le match. Un taux n'est jamais montré sans son nombre ni sa période."""
    out = {i: {"histoire": [*s["histoire"], *s["saisons"]]} for i, s in enumerate(P["specialistes"])}
    G: dict[int, list] = {}
    for p in finis:
        r = R.specialiste(p, P)
        if r is not None:
            G.setdefault(r, []).append(p)
    for r, L in G.items():
        j = sorted(p["jour"] for p in L)
        out[r]["recents"] = [sum(bool(p["gagne"]) for p in L), len(L), j[0], j[-1]]
    return out


def reels(tous: list[dict[str, Any]], scores: dict[str, tuple[int, int]], maintenant: datetime) -> list[dict[str, Any]]:
    """Tous les vrais paris gelés avant le match et terminés, avec leur résultat."""
    return [{**p, "jour": str(p["coup_d_envoi_utc"])[:10], "gagne": bool(MK.gagne(p["marche"], *scores[str(p["match_id"])]))}
            for p in tous if str(p["match_id"]) in scores and SRC._t(p["coup_d_envoi_utc"]) <= maintenant]


def classement(P: dict[str, Any], finis: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[int, int]]:
    """Tableau de la page (Patrick, 01/01/2027) : un marché chez un moteur par ligne, de la meilleure VRAIE réussite à la moins bonne. Recalculé à
    chaque passage ; il ne change ni la liste ni l'ordre de choix. -> (lignes, rang du spécialiste -> rang affiché). Personne n'est écarté pour
    un petit nombre de paris : le nombre est montré."""
    G: dict[tuple[str, str], list] = {(s["source"], s["marche"]): [] for s in P["specialistes"]}
    for p in finis:
        if R.specialiste(p, P) is not None:
            G[(p["source"], p["marche"])].append(p)
    L = []
    for (s, m), v in G.items():
        h = [t for t in P["specialistes"] if (t["source"], t["marche"]) == (s, m)]; b = bilan(v)
        L.append({"cle": (s, m), "moteur": NOMS.get(s, s), "pari": MK.libelle(m, "L'équipe à domicile", "L'équipe à l'extérieur"), **{k: b.get(k) for k in ("gagnes", "paris", "cote_moyenne", "du", "au")},
                  "histoire": [sum(t["histoire"][0] for t in h), sum(t["histoire"][1] for t in h), min(t["saisons"][0] for t in h), max(t["saisons"][1] for t in h)]})
    L.sort(key=lambda l: (-(l["gagnes"] / l["paris"] if l["paris"] else 0), -l["paris"], l["pari"]))
    rang = {l["cle"]: i for i, l in enumerate(L, 1)}
    return [{"rang": i, **{k: v for k, v in l.items() if k != "cle"}} for i, l in enumerate(L, 1)], {i: rang[(s["source"], s["marche"])] for i, s in enumerate(P["specialistes"])}


def fiche(l: dict[str, Any], x: dict[str, Any] | None, P: dict, H: dict, classements: dict, absents: dict, verif: dict | None = None,
          confrontations: dict | None = None) -> dict[str, Any]:
    """Un pari prêt à afficher : phrases et nombres déjà prêts, aucun calcul dans le navigateur. La source reste interne."""
    f = {"id": l["match_id"], "jour": l["jour"], "heure": l["heure"], "ko": l["coup_d_envoi_utc"], "competition": l["competition"], "domicile": l["domicile"],
         "exterieur": l["exterieur"], "pari": MK.libelle(l["marche"], l["domicile"], l["exterieur"]), "type": MK.famille(l["marche"]), "cote": l["cote"],
         "raison": raison(l, P), "explication": explication(l), **(H.get(R.specialiste(l, P)) or {})}
    if l.get("niveau") == 2:
        f["niveau"] = 2
        if l.get("bilan"):
            f["recents"] = l["bilan"]
    c = classements.get(l["match_id"])
    if c:
        f["classement"] = c
    a = absents.get(l["match_id"])
    if a and a.get("equipes"):
        f["fotmob"] = {**{k: a.get(k) for k in ("type_composition", "consulte_le", "lien")},
                       "equipes": {k: {c: (a["equipes"].get(k) or {}).get(c) for c in ("absents", "titulaires", "formation")} for k in ("domicile", "exterieur")}}
    v = (verif or {}).get(l["match_id"])
    if v:                                                      # mêmes données que la carte d'Analyse Verdict, recopiées telles quelles
        f["equipes"] = {k: v.get(k) for k in ("equipes", "buts_attendus", "xg_source", "derniers_matchs")}
    elif x:
        lieu = lambda eq, dom: [{"date": m["date"], "adversaire": m.get("adversaire"), "marques": m["buts_marques"], "encaisses": m["buts_encaisses"]} for m in RM.matchs_au_lieu(x, eq, dom)[::-1][:10]]
        f["equipes"] = {"derniers_matchs": {"dom": lieu("equipe_dom", True), "dom_ext": lieu("equipe_dom", False), "ext": lieu("equipe_ext", False), "ext_dom": lieu("equipe_ext", True)}}
    h = ((confrontations or {}).get(l["match_id"]) or {}).get("h")
    if h and f.get("equipes"):                                 # affichage seulement (confrontations.py, 02/01/2027) ; copie : la fiche d'Analyse Verdict n'est pas modifiée
        f["equipes"]["derniers_matchs"] = {**(f["equipes"].get("derniers_matchs") or {}), "h2h": [{"date": d, "domicile": bool(dom), "marques": a, "encaisses": b} for d, dom, a, b in h]}
    return f


def masquer(f: dict[str, Any]) -> dict[str, Any]:
    """Pari réservé : le match reste visible, rien ne permet de deviner le pari."""
    return {**{k: f[k] for k in ("id", "jour", "heure", "ko", "competition", "domicile", "exterieur")}, "reserve": True}


def bilan(L: list[dict[str, Any]]) -> dict[str, Any]:
    n, g = len(L), sum(bool(p["gagne"]) for p in L)
    if not n:
        return {"paris": 0, "gagnes": 0}
    jours = sorted(p["jour"] for p in L)
    return {"paris": n, "gagnes": g, "du": jours[0], "au": jours[-1], "cote_moyenne": round(sum(p["cote"] for p in L) / n, 2),
            "solde_pour_100": round(100 * sum((p["cote"] if p["gagne"] else 0) - 1 for p in L) / n, 1)}


def publier(archive: dict[str, Any], P: dict[str, Any], maintenant: datetime, dossier: Path = DOSSIER, site: Path = SITE, commercial: Path = COMMERCIAL,
            vrais: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    lignes = lire(dossier)
    E = paris_en_vigueur(lignes)
    res = {(l["match_id"], l["marche"]): l for l in lignes if l["type"] == "resultat"}
    A = {str(x.get("match_id")): x for x in archive.values()}
    classements = _lire_json(R.RACINE / "data" / "classements_matchs.json").get("matchs") or {}
    confrontations = _lire_json(R.RACINE / "data" / "confrontations.json").get("matchs") or {}
    absents = _lire_json(R.RACINE / "data" / "renseignements" / "fotmob" / "page.json").get("matchs") or {}
    verif = {str(m["match_id"]): m for m in _lire_json(R.RACINE / "data" / "verif_pronostics" / "page_verif.json").get("matchs") or []}
    com = json.loads(commercial.read_text(encoding="utf-8"))
    tableau, rangs = classement(P, vrais or [])
    # par jour et par heure, pour valider vite un ticket (Patrick, 01/01/2027) ; dans un match, par rang du classement
    rang = lambda l: None if l.get("niveau") == 2 else rangs.get(R.specialiste(l, P))
    tri = lambda l: (l["jour"], l["coup_d_envoi_utc"], l["domicile"], l["match_id"], rang(l) or 99)
    ouverts = sorted((l for k, l in E.items() if k not in res and SRC._t(l["coup_d_envoi_utc"]) > maintenant - EN_COURS), key=tri)
    if (d := R.doublons(ouverts)):
        raise ValueError(f"match publié deux fois, page d'avant gardée : {d}")
    finis = [{**{k: E[m][k] for k in ("jour", "coup_d_envoi_utc", "competition", "domicile", "exterieur", "marche", "cote", "source")}, "match_id": m[0], "score": r["score"], "gagne": r["gagne"], "niveau": E[m].get("niveau", 1)}
             for m, r in res.items() if m in E]
    seconds, finis = [p for p in finis if p["niveau"] == 2], [p for p in finis if p["niveau"] == 1]      # deux listes, deux bilans, jamais mélangés
    avant = _lire_json(dossier / "avant_ouverture.json").get("paris") or []
    H = _preuves(P, vrais if vrais is not None else avant + finis)
    filtres = P.get("filtres"); places = R.rang_filtre(list(E.values()), P) if filtres else {}
    # tous les paris du jour, matchs déjà joués compris : l'étoile ne glisse pas dans la journée
    or_ = {k for k, i in places.items() if i <= P["etoiles_par_jour"]} if filtres else R.etoiles(list(E.values()), P)
    fiches: list[dict[str, Any]] = []                          # une plaque par match, tous ses paris dedans
    for l in ouverts:
        f = {**fiche(l, A.get(l["match_id"]), P, H, classements, absents, verif, confrontations), **({"rang": r, "moteur": NOMS.get(l["source"], l["source"])} if (r := rang(l)) else {})}
        if (l["match_id"], l["marche"]) in or_:
            f["etoile"] = True
        elif R.prudence(l["lieu"], P):
            f["prudence"] = True
        elif (l["match_id"], l["marche"]) in places if filtres else l.get("niveau") != 2:
            f["vert"] = True                                    # même règle que l'étoile, à partir du 11e (Patrick, 01/01/2027)
        p = {k: f.pop(k) for k in ("pari", "type", "cote", "raison", "histoire", "recents", "niveau", "rang", "moteur", "etoile", "prudence", "vert") if k in f}
        if fiches and fiches[-1]["id"] == f["id"]:
            fiches[-1]["paris"].append(p)
        else:
            fiches.append({**f, "paris": [p]})
    genere = maintenant.isoformat(timespec="seconds")
    _ecrire(dossier / "abonnes.json", {"genere_le": genere, "paris": fiches})
    if com["acces"] == "abonnes":
        vus: dict[str, int] = {}
        publics = []
        for f in fiches:
            vus[f["jour"]] = vus.get(f["jour"], 0) + 1
            libre = vus[f["jour"]] <= com["gratuits_par_jour"] or SRC._t(f["ko"]) <= maintenant
            publics.append(f if libre else masquer(f))
    elif com["acces"] == "ouvert":
        publics = fiches
    else:
        raise ValueError("config/commercial.json : acces doit valoir « ouvert » ou « abonnes »")
    _ecrire(site / "pronostics.json", {"genere_le": genere, "acces": com["acces"], "classement": tableau, "paris": publics})

    leger = lambda p: {"id": p["match_id"], "jour": p["jour"], "ko": p["coup_d_envoi_utc"], "competition": p["competition"], "domicile": p["domicile"], "exterieur": p["exterieur"],
                       "pari": MK.libelle(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"], "score": p["score"], "gagne": p["gagne"]}
    recents = lambda L: [leger(p) for p in sorted(L, key=lambda p: (p["coup_d_envoi_utc"], p["match_id"]), reverse=True)]
    _ecrire(site / "resultats.json", {"genere_le": genere, "ouverture": P["ouverture"], "depuis": {"bilan": bilan(finis), "paris": recents(finis)},
                                      "autres": {"bilan": bilan(seconds), "paris": recents(seconds)},
                                      "avant": {"bilan": bilan(avant), "paris": recents(avant)}})
    # l'offre est publique : prix, durée, moyens de paiement et contact, rien d'autre
    _ecrire(site / "offre.json", {k: com[k] for k in ("acces", "offres", "paiements", "contact", "gratuits_par_jour")})
    return {"matchs": len(fiches), "pronostics": len(ouverts), "termines": len(finis) + len(seconds), "avant_ouverture": len(avant)}


def reconstituer(archive: dict[str, Any], paris: list[dict[str, Any]], scores: dict, P: dict[str, Any], dossier: Path = DOSSIER) -> int:
    f = dossier / "avant_ouverture.json"
    if f.exists():
        raise SystemExit("déjà fait : ce fichier ne se réécrit pas")
    A = {str(x.get("match_id")): x for x in archive.values()}
    L = []
    for mid, C in R.candidats(paris, P).items():
        x = A.get(mid)
        if not x or mid not in scores or str(x["date"]) >= P["ouverture"] or str(x["date"]) < P["avant_ouverture_depuis"]:
            continue
        c = R.choisir(x, C, P)
        if c:
            h, a = scores[mid]
            L.append({**{k: x.get(k) for k in ("competition", "domicile", "exterieur")}, "coup_d_envoi_utc": c["coup_d_envoi_utc"], "match_id": mid, "jour": x["date"], "marche": c["marche"],
                      "cote": c["cote"], "source": c["source"], "gele_le": c["gele_le"], "score": [h, a], "gagne": bool(MK.gagne(c["marche"], h, a))})
    _ecrire(f, {"note": "Paris gelés avant le coup d'envoi par les quatre sources, réunis après coup avec la règle du distributeur : jamais publiés ensemble.", "paris": sorted(L, key=lambda p: (p["coup_d_envoi_utc"], p["match_id"]))})
    return len(L)


def main(cmd: str) -> None:
    if cmd == "verifier":
        r, d = verifier(), R.doublons(list(paris_en_vigueur(lire()).values()))
        print("journal intact" if r is None else f"journal altéré à la ligne {r}", "; aucun match en double" if not d else f"; matchs en double : {d}")
        sys.exit(0 if r is None and not d else 1)
    from pat_selection.suivi import charger_archive
    maintenant, P, archive = datetime.now(timezone.utc), R.charger(), charger_archive()
    paris, scores = lire_sources(P), RM.scores()
    if cmd == "reconstituer":
        print(reconstituer(archive, paris, scores, P), "paris réunis"); return
    r = resultats(scores, maintenant)
    tous = SRC.tous()
    g = geler_tous(archive, paris, P, maintenant) if P.get("tous_les_paris") else geler(archive, paris, P, maintenant, autres=tous, scores=scores)
    print(f"distributeur : {g} ligne(s) gelée(s), {r} résultat(s) ; {publier(archive, P, maintenant, vrais=reels(tous, scores, maintenant))}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pipeline")
