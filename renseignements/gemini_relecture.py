"""Applique la règle de décision actuelle aux preuves déjà gardées, sans rien redemander à Gemini.
Sert quand la règle change avant le coup d'envoi : preuves, sources et pronostic initial ne bougent pas.
Lancer : python -m renseignements.gemini_relecture
"""
from __future__ import annotations

import gzip
import json

from renseignements import gemini_audit as A
from renseignements import gemini_navigateur as G
from renseignements import gemini_pronostics as P


def relire(f: dict, x: dict, bilans: dict, catalogue: dict) -> dict:
    """Même fiche, décision recalculée. Un match commencé ou d'une autre méthode n'est jamais touché."""
    if f.get("methode") != P.METHODE or not f.get("audit") or (x["pari"]["marche"], x["pari"]["cote"]) != (f["pari"]["marche"], f["pari"]["cote"]):
        return f
    H = [tuple(h) for h in f.get("confrontations") or []]
    decision, final, confiance, raison = A.decider({**x, "pari": f["pari"]}, f["audit"], A.meilleur_marche({**x, "pari": f["pari"]}, bilans, H, catalogue))
    autres = " ".join(f"{p['passages'][k][0]}/{p['passages'][k][1]}" for p in [f["pari"], *x["remplacements"]] if p.get("passages") for k in ("dom", "ext"))
    f = {**f, "erreurs": A.chiffres_faux((f.get("origines") or {}).get("donnees", ""), f.get("dossier") or "", autres), "promesses": A.promesses(f.get("analyse"))}
    return {**{k: v for k, v in f.items() if k != "deuxieme_lecture"}, "decision": decision, "pronostic": {k: v for k, v in final.items() if k != "verdict"} if final else None, "confiance": confiance, "raison": raison, "verdict": A.DECISIONS[decision]}


def main() -> int:
    from verif_pronostic import CATALOGUE
    page, sortie, maintenant = G.charger(G.PAGE), G.charger(P.SORTIE), P.utc()
    X = {x["match_id"]: x for x in P.selection(page, [], maintenant, G.charger(P.CLASSEMENTS).get("matchs"), CATALOGUE)}
    bilans, n = A.bilans_marches(P.SELECTIONS, P.ARCHIVES, CATALOGUE), 0
    lus = {}                             # deuxièmes lectures déjà faites avec les mêmes preuves
    for g in P.AUDITS.glob("*.jsonl.gz"):
        with gzip.open(g, "rt", encoding="utf-8") as j:
            lus.update({r["match_id"]: r for r in map(json.loads, j) if r.get("rejeu") and r.get("methode") == P.METHODE})
    for i, f in enumerate(sortie["matchs"]):
        g = relire(f, X[f["match_id"]], bilans, CATALOGUE) if f["match_id"] in X else f
        deux = lus.get(f["match_id"])
        if f["match_id"] in X and g["statut"] == "COMPLET" and g.get("decision", "CONFIRMER") != "CONFIRMER" and deux and deux["empreinte_preuves"] == g["empreinte_preuves"]:
            g = P.trancher(g, relire(deux, X[f["match_id"]], bilans, CATALOGUE))
        if g != f:
            n += 1
            sortie["matchs"][i] = g
            A.archiver(P.AUDITS, {**g, "relecture": P.utc().isoformat(timespec="seconds")}, g["date"])
            if g["statut"] == "COMPLET":
                with P.JOURNAL.open("a", encoding="utf-8") as j:
                    j.write(json.dumps({k: v for k, v in g.items() if k not in P.LOURDS}, ensure_ascii=False) + "\n")
    P.controler(sortie["matchs"], page, CATALOGUE, maintenant)
    P.SORTIE.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[gemini] {n} fiches changées par la règle actuelle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
