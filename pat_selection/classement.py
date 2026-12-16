"""Pat sélection — onglet « Classement » (Patrick, 15/12/2026).

Demande de Patrick : « On tient un paramètre décisif, on doit l'intégrer à ma matrice des marchés victoire, double chance et combos.
On doit pouvoir définir un pourcentage acceptable pour que le marché soit validé, chaque marché individuellement. Rien ne doit être
inventé et pris au hasard. » Pourcentage choisi par Patrick : 70 % pour chaque marché.

Règle : les pronostics de la matrice « Buts » (mêmes matchs passés, même seuil de 70 %, même cote minimale) pour les 5 marchés
victoire domicile, double chance X1, double chance X2, X1 + plus de 1,5 buts, X1 + moins de 4,5 buts ; chacun n'est validé que si
l'AVANCE AU CLASSEMENT atteint le minimum de son marché (`avance_min` de `parametres.json`, variante « classement »).

Avance au classement = points par match (3 par victoire, 1 par nul) de l'équipe qui reçoit − de l'équipe qui se déplace, sur TOUS leurs
matchs de la saison en cours joués avant le match (domicile et extérieur : les listes de la carte d'Analyse Verdict), une décimale.
Exemple : 29 points en 14 matchs contre 24 points en 14 matchs -> 2,07 − 1,71 = +0,4. Pour la double chance X2, l'avance est comptée
en faveur de l'équipe qui se déplace. Moins de `j_min` (6) matchs joués par l'une des équipes : classement trop jeune, marché refusé.

RÈGLE UNIQUE depuis le 16/12/2026 (Patrick) : avance de +1,0 point par match au moins pour la double chance X1 / X2 et les deux combinés
X1 ; victoire domicile jamais validée. Mesurée sur les VRAIS pronostics gelés d'Analyse Verdict (`etudes/ecart_classement_2026_12/bilan_verdict.py`,
`bilan_verdict.json`, partie `regle_unique` : +0,9 est le plus petit palier au-dessus de 70 %, +1,0 garde une marge). Elle remplace les avances
par marché du 15/12, apprises sur Football-Data (`seuils.py`, `seuils.json`), qui n'apportaient aucun progrès sur les vrais pronostics.
La même règle s'applique à l'onglet Robustes (`robuste.evaluer`, réglage `avance_classement` : il lit les réglages de cette variante).
Rapport : docs/ETUDE_ECART_CLASSEMENT.md.
"""
from __future__ import annotations

from typing import Any

from . import matrice as M


def _points(m: dict[str, Any]) -> int:
    return 3 if m["buts_marques"] > m["buts_encaisses"] else 1 if m["buts_marques"] == m["buts_encaisses"] else 0


def classement(x: dict[str, Any]) -> dict[str, Any]:
    """Points et matchs joués de chaque équipe cette saison, avant le match (domicile et extérieur), et l'avance par match."""
    import verif_pronostic as VP
    a = x.get("assemblage") or {}
    saison = a.get("saison_football_data")
    out = {}
    for cote, eq in (("dom", "equipe_dom"), ("ext", "equipe_ext")):
        L = [m for m in (a.get(eq) or {}).get("matchs") or [] if m.get("date") and m["date"] < x["date"]
             and m.get("buts_marques") is not None and m.get("buts_encaisses") is not None and VP.de_la_saison(m, saison)]
        out[cote] = {"points": sum(_points(m) for m in L), "joues": len(L)}
    d, e = out["dom"], out["ext"]
    out["ecart_points"] = d["points"] - e["points"]
    if d["joues"] and e["joues"]:
        # (pd/jd − pe/je) à une décimale, arrondi au demi supérieur, en entiers : aucun écart de flottant
        num, den = d["points"] * e["joues"] - e["points"] * d["joues"], d["joues"] * e["joues"]
        out["avance"] = ((20 * num + den) // (2 * den)) / 10
    else:
        out["avance"] = None
    return out


def avance_du_marche(cle: str, avance: float) -> float:
    """Avance comptée en faveur du pari : X2 = en faveur de l'équipe qui se déplace."""
    return -avance if cle == "dc_x2" else avance


def decision(cle: str, C: dict[str, Any], Pc: dict[str, Any]) -> dict[str, Any]:
    """Avance au classement exigée pour un marché. C = `classement(x)` ; Pc = réglages de la variante « classement » (`j_min`, `avance_min`).
    -> {avance (pour le pari), avance_min, passe, raison si refusé}. Utilisé par l'onglet Classement et par l'onglet Robustes."""
    mini = Pc["avance_min"][cle]
    jeune = min(C["dom"]["joues"], C["ext"]["joues"]) < Pc["j_min"]
    av = None if jeune or C["avance"] is None else avance_du_marche(cle, C["avance"])
    passe = mini is not None and av is not None and av >= mini - 1e-9
    raison = (f"moins de {Pc['j_min']} matchs joués" if av is None else
              "jamais validé (règle de Patrick)" if mini is None else
              None if passe else f"avance {M_fr(av)} < {M_fr(mini)}")
    return {"avance": av, "avance_min": mini, "passe": passe, **({"raison": raison} if raison else {})}


def evaluer(x: dict[str, Any], hist: M.Historique, P: dict[str, Any]) -> dict[str, Any] | None:
    """Étude de la matrice « Buts » (`matrice.evaluer` avec les mesures du cas), puis le classement pour les 5 marchés de l'onglet.
    Les autres marchés de la matrice ne font pas partie de cet onglet."""
    e = M.evaluer(x, hist, P)
    if e is None:
        return None
    C = classement(x)
    marches = []
    for r in e["marches"]:
        if r["marche"] not in P["avance_min"]:
            continue
        k = decision(r["marche"], C, P)
        r["classement"] = k
        r["retenu_matrice"] = r["retenu"]
        r["retenu"] = bool(r["retenu"] and k["passe"])
        r["admis"] = bool(r["admis"] and k["passe"])
        marches.append(r)
    e["marches"] = marches
    e["paris"] = [r["marche"] for r in marches if r["admis"]]
    e["classement"] = C
    return e


def M_fr(v: float) -> str:
    """+0,4 / −0,2 (écriture de la page)."""
    return ("+" if v > 0 else "−" if v < 0 else "") + str(abs(round(v, 1))).replace(".", ",")
