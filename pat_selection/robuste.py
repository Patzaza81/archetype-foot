"""Pat sélection — troisième onglet « Robustes » (Patrick, 12/12/2026) : TOUS les pronostics des deux onglets (« Buts » et « Buts + points »)
passent une série d'épreuves ; seuls ceux qui les réussissent TOUTES sont affichés.

Candidats : les marchés admis dans l'onglet « Buts » OU dans l'onglet « Buts + points » (même étude, même cote d'admission).
Épreuves (chaque réussite doit DÉPASSER `seuil`, 70 %) :
1. les deux onglets : réussite du marché sur le profil « Buts » ET sur le profil « Buts + points » ;
2. retrait d'un match : on enlève un match passé gagnant ((réussis − 1) / (matchs − 1)), pour chacun des deux profils ;
3. constance dans le temps : réussite avant `coupure` (2016-07-01) ET depuis, pour chacun des deux profils (une période sans match est sautée) ;
4. profils voisins : chaque valeur du profil bougée de `pas` (0,1), une par une, dans les deux sens (condition élargie, condition resserrée),
   pour chacun des deux profils (un voisin sans aucun match est sauté) ;
5. les vraies équipes : réussite du marché sur la liste de la carte (10 derniers matchs) de l'équipe qui reçoit à domicile ET de l'équipe qui
   se déplace à l'extérieur ;
6. les marchés X1 (`marches_x1` : victoire domicile, double chance X1, X1 + plus de 1,5, X1 + moins de 4,5 ; Patrick, 13/12/2026) : l'équipe qui
   se déplace a pris AU PLUS `x1_points_ext_max` (0,8) point par match à l'extérieur (profil de la carte). Pas un taux : une limite. Rejeu
   2012-2026 sur 79 748 matchs (Football-Data) : un X1 retenu réussit 2 à 3 points de plus sous cette limite, dans les trois périodes testées.
7. l'avance au classement (Patrick, 16/12/2026 ; réglage `avance_classement` = nom de la variante dont on lit `j_min` et `avance_min`) : la règle
   de l'onglet Classement (`classement.decision`) pour les marchés de `avance_classement_marches` : double chance X1 / X2 et les deux combinés
   X1 (+1,0 point par match au moins pour l'équipe choisie). Pas un taux : une limite. La VICTOIRE DOMICILE reste comme avant, sans cette
   épreuve (Patrick, 16/12/2026 : « la victoire domicile doit être maintenue comme cela était déjà, sans changement »). Les marchés de buts
   ne sont pas concernés.
Classement : la PIRE réussite sur toutes les épreuves. La cote n'entre dans aucune épreuve (seulement l'admission des deux onglets, 1,26).

Moins de 3,5 buts de l'onglet Catégories (Patrick, 14/12/2026, réglage `moins35_categories`) : ce marché n'est pas dans les deux onglets ;
quand l'onglet Catégories d'Analyse Verdict le propose, il passe les épreuves 1 à 5 ci-dessus (`tester`) et entre dans Robustes s'il les
réussit TOUTES. Sans profil Pat sélection (moins de 5 matchs au même lieu), il ne peut pas être testé et n'entre pas.
COUPÉ le 14/12/2026 (Patrick) : `tester` reste, il n'est plus appelé en production.
REMPLACÉ le 14/12/2026 (Patrick) par un FILTRE (`filtre_moins35`, réglage `moins35_filtre`) : le moins de 3,5 de l'onglet Catégories entre si
l'équipe qui reçoit marque au plus 1,4 but par match à domicile (hM de la fiche Catégories) ET si l'équipe qui se déplace est attendue à au
plus 1,3 but, en prenant le PLUS HAUT de trois calculs (la marge) : moyenne des matchs du même profil « Buts », du même profil « Buts + points »,
et (ses buts marqués à l'extérieur + buts encaissés à domicile par l'équipe qui reçoit) / 2.
"""
from __future__ import annotations

import numpy as np

from . import classement as CL
from . import matrice as M

# résultat de chaque marché, en vecteurs (h = buts de l'équipe qui reçoit, a = buts de l'équipe qui se déplace) ; mêmes règles que M.MARCHES
VECTEURS = {"victoire_dom": lambda h, a: h > a, "x1_plus15": lambda h, a: (h >= a) & (h + a >= 2), "x1_moins45": lambda h, a: (h >= a) & (h + a <= 4),
            "plus25": lambda h, a: h + a >= 3, "plus15": lambda h, a: h + a >= 2, "dc_x1": lambda h, a: h >= a, "dc_x2": lambda h, a: a >= h,
            "btts": lambda h, a: (h > 0) & (a > 0), "dom_plus15": lambda h, a: h >= 2, "ext_plus15": lambda h, a: a >= 2,
            "moins35": lambda h, a: h + a <= 3}                 # moins de 3,5 buts : seulement pour les paris de l'onglet Catégories (`tester`)
MOINS35 = "moins35"
COURT = {"dom_marque": "buts marqués à domicile", "dom_encaisse": "buts encaissés à domicile", "ext_marque": "buts marqués à l'extérieur",
         "ext_encaisse": "buts encaissés à l'extérieur", "dom_points": "points à domicile", "ext_points": "points à l'extérieur"}


def cas(P: dict, v: str) -> dict:
    """Réglages d'un des deux onglets sources, avec les médianes et seuils communs de P."""
    return {**P, **P["variantes"][v], "variante": v}


def selection(hist: M.Historique, p: dict, P: dict, avant: str, decalage: tuple[str, float] | None = None) -> np.ndarray:
    """Matchs passés au même profil (conditions du cas P) ; decalage = (mesure, ±pas) : +pas = condition resserrée, −pas = élargie."""
    ok = hist.date < avant
    for c in M.conditions(p, P["medianes"], P.get("mesures")):
        val = c["valeur"]
        if decalage and decalage[0] == c["mesure"]:
            val = round(val + (decalage[1] if c["sens"] == ">=" else -decalage[1]), 1)
        v = hist.v[c["mesure"]]
        ok &= (v >= val - 1e-9) if c["sens"] == ">=" else (v <= val + 1e-9)
    return np.flatnonzero(ok)


def _taux(hist: M.Historique, idx: np.ndarray, m: str) -> tuple[float | None, int, int]:
    if len(idx) == 0:
        return None, 0, 0
    g = VECTEURS[m](hist.h[idx], hist.a[idx])
    return float(g.mean()), int(g.sum()), int(len(idx))


def epreuves(hist: M.Historique, p: dict, avant: str, m: str, H: list, A: list, P: dict, noms: tuple[str, str]) -> list[dict]:
    """Toutes les épreuves d'un marché. H, A = listes de la carte [(marqués, encaissés)] ; noms = (équipe qui reçoit, équipe qui se déplace)."""
    out = []
    ajoute = lambda lib, t: out.append({"epreuve": lib, "taux": None if t[0] is None else round(t[0], 4), "reussis": t[1], "matchs": t[2]})
    for v in ("buts", "points"):
        Pv = cas(P, v)
        nom = Pv["libelle"]
        idx = selection(hist, p, Pv, avant)
        t = _taux(hist, idx, m)
        ajoute(f"Onglet {nom}", t)
        k, n = t[1], t[2]
        ajoute(f"Retrait d'un match gagnant ({nom})", (((k - 1) / (n - 1)) if n > 1 else 0.0, max(k - 1, 0), max(n - 1, 0)))
        d = hist.date[idx]
        for lib, part in ((f"Avant {P['coupure'][:4]}", idx[d < P["coupure"]]), (f"Depuis {P['coupure'][:4]}", idx[d >= P["coupure"]])):
            if len(part):
                ajoute(f"{lib} ({nom})", _taux(hist, part, m))
        for mes in Pv["mesures"]:
            for pas, sens in ((-P["pas"], "élargi"), (P["pas"], "resserré")):
                t2 = _taux(hist, selection(hist, p, Pv, avant, (mes, pas)), m)
                if t2[0] is not None:
                    ajoute(f"Voisin : {COURT[mes]} {sens} ({nom})", t2)
    gd = [bool(VECTEURS[m](np.array(mq), np.array(enc))) for mq, enc in H]          # équipe qui reçoit, à domicile : h = ses buts
    ge = [bool(VECTEURS[m](np.array(enc), np.array(mq))) for mq, enc in A]          # équipe qui se déplace : h = buts encaissés
    ajoute(f"{noms[0]} à domicile (matchs de la carte)", (sum(gd) / len(gd) if gd else None, sum(gd), len(gd)))
    ajoute(f"{noms[1]} à l'extérieur (matchs de la carte)", (sum(ge) / len(ge) if ge else None, sum(ge), len(ge)))
    return out


def evaluer(x: dict, hist: M.Historique, P: dict) -> dict | None:
    """Même forme que matrice.evaluer : candidats = marchés admis dans l'un des deux onglets ; retenu = toutes les épreuves dépassent le seuil.
    `taux` d'un marché = sa PIRE épreuve ; `reussis`/`matchs` = profil « Buts + points »."""
    eb, ep = M.evaluer(x, hist, cas(P, "buts")), M.evaluer(x, hist, cas(P, "points"))
    if eb is None or ep is None:
        return None
    H, A = M.listes_carte(x)
    Pc = cas(P, P["avance_classement"]) if P.get("avance_classement") else None
    C = CL.classement(x) if Pc else None
    marches = []
    for rb, rp in zip(eb["marches"], ep["marches"]):
        m = rp["marche"]
        onglets = [lib for lib, r in (("buts", rb), ("points", rp)) if r["admis"]]
        r = {"marche": m, "libelle": rp["libelle"], "reussis": rp["reussis"], "matchs": rp["matchs"], "cote": rp["cote"], "onglets": onglets,
             "taux": None, "retenu": False, "admis": False}
        if onglets:
            E = epreuves(hist, ep["profil"], x["date"], m, H, A, P, (x["domicile"], x["exterieur"]))
            notes = [e for e in E if e["taux"] is not None]
            pire = min(notes, key=lambda e: e["taux"])
            echecs = [e["epreuve"] for e in notes if e["taux"] <= P["seuil"]]
            if m in (P.get("marches_x1") or []) and P.get("x1_points_ext_max") is not None:
                pts, lim = ep["profil"]["ext_points"], P["x1_points_ext_max"]
                lib = f"Points de {x['exterieur']} à l'extérieur (X1 : {str(lim).replace('.', ',')} au plus)"
                E = E + [{"epreuve": lib, "taux": None, "reussis": None, "matchs": None, "valeur": pts, "limite": lim, "passe": pts <= lim + 1e-9}]
                if pts > lim + 1e-9:
                    echecs.append(lib)
            if Pc and m in P["avance_classement_marches"]:      # 7. avance au classement (Patrick, 16/12/2026) : règle de l'onglet Classement
                k = CL.decision(m, C, Pc)
                qui = x["exterieur"] if m == "dc_x2" else x["domicile"]
                lib = (f"Avance au classement de {qui} (jamais validé pour ce marché)" if k["avance_min"] is None else
                       f"Avance au classement de {qui} ({CL.M_fr(k['avance_min'])} au moins)")
                E = E + [{"epreuve": lib, "taux": None, "reussis": None, "matchs": None, **k}]
                r["classement"] = k
                if not k["passe"]:
                    echecs.append(lib)
            r.update(taux=pire["taux"], pire=pire["epreuve"], echecs=echecs, epreuves=E, retenu=not echecs)
            r["admis"] = bool(r["retenu"] and r["cote"] is not None and r["cote"] >= P["cote_min"])
        marches.append(r)
    return {**ep, "attendus_buts": eb.get("attendus"), "marches": marches, "paris": [r["marche"] for r in marches if r["admis"]],
            **({"classement": C} if C else {})}


def tester(x: dict, hist: M.Historique, P: dict, m: str, profil: dict) -> dict:
    """Épreuves 1 à 5 pour un marché venu d'ailleurs (le moins de 3,5 buts de l'onglet Catégories). `profil` = celui de `evaluer`.
    -> {taux (pire épreuve), pire, echecs, epreuves, passe}."""
    H, A = M.listes_carte(x)
    E = epreuves(hist, profil, x["date"], m, H, A, P, (x["domicile"], x["exterieur"]))
    notes = [e for e in E if e["taux"] is not None]
    if not notes:
        return {"taux": None, "pire": None, "echecs": ["Aucun match passé au même profil"], "epreuves": E, "passe": False}
    pire = min(notes, key=lambda e: e["taux"])
    echecs = [e["epreuve"] for e in notes if e["taux"] <= P["seuil"]]
    return {"taux": pire["taux"], "pire": pire["epreuve"], "echecs": echecs, "epreuves": E, "passe": not echecs}


def _fr(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def filtre_moins35(e: dict, hM: float | None, F: dict) -> dict:
    """Filtre du moins de 3,5 de l'onglet Catégories (Patrick, 14/12/2026). e = résultat de `evaluer` (profil, buts attendus des deux profils) ;
    hM = buts marqués par match à domicile de l'équipe qui reçoit (fiche Catégories) ; F = réglage `moins35_filtre`.
    -> {passe, dom_marque, ext_attendus (le plus haut des trois calculs), ext_calculs, echecs}."""
    p = e.get("profil") or {}
    calculs = {"profil Buts": (e.get("attendus_buts") or {}).get("ext"), "profil Buts + points": (e.get("attendus") or {}).get("ext"),
               "moyenne des deux équipes": round((p["ext_marque"] + p["dom_encaisse"]) / 2, 2) if p else None}
    vals = [v for v in calculs.values() if v is not None]
    ext = max(vals) if vals else None
    echecs = []
    if hM is None:
        echecs.append("Buts marqués à domicile inconnus")
    elif hM > F["dom_marque_max"] + 1e-9:
        echecs.append(f"Domicile : {_fr(hM)} but(s) marqué(s) par match à domicile > {_fr(F['dom_marque_max'])}")
    if ext is None:
        echecs.append("Buts attendus de l'extérieur inconnus")
    elif ext > F["ext_attendus_max"] + 1e-9:
        echecs.append(f"Extérieur : {_fr(ext)} but(s) attendu(s) > {_fr(F['ext_attendus_max'])}")
    return {"passe": not echecs, "dom_marque": hM, "ext_attendus": ext, "ext_calculs": calculs, "echecs": echecs}
