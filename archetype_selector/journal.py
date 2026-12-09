# -*- coding: utf-8 -*-
"""Journal horodaté immuable du sélecteur : data/selector/journal.jsonl, en ajout seul.

Chaque gel écrit une ligne « run » (jour, heure du gel, empreinte du modèle, seuil, moteurs calibrés, état de chaque source,
matchs écartés car déjà commencés) puis une ligne « pronostic » par match classé (rang, probabilité, cote BetPawa vérifiée, retenu ou non,
motif, entrées des moteurs avec l'empreinte de la version gelée dont elles viennent).
Chaque ligne porte une empreinte SHA-256 chaînée à la précédente (même calcul que les journaux gelés d'ARCHETYPE) :
modifier, supprimer ou insérer une ligne casse la chaîne, ce que `verifier` détecte.
Le bilan règle, pour chaque match, le dernier pronostic gelé AVANT le coup d'envoi."""
from __future__ import annotations

import json
import os

from . import marches as M
from . import sources as S

CHEMIN = os.path.join(S.RACINE, "data", "selector", "journal.jsonl")


def lire(chemin: str = CHEMIN) -> list[dict]:
    return [r for _, _, r in S._lignes(chemin)]


def ajouter(corps: list[dict], chemin: str = CHEMIN) -> list[dict]:
    """Ajoute des lignes à la fin du journal, chacune chaînée à la précédente. Refuse d'écrire sur un journal déjà altéré."""
    lignes = S._lignes(chemin)
    if S.rupture_chaine(lignes) is not None:
        raise ValueError(f"journal altéré (ligne {S.rupture_chaine(lignes)}) : rien n'est ajouté")
    prec = lignes[-1][2]["empreinte"] if lignes else ""
    out = []
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        for c in corps:
            e = S.empreinte_chainee(prec, c); r = {**c, "empreinte": e}; prec = e
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"); out.append(r)
    return out


def lignes_du_gel(sortie: dict, modele_sha256: str, moteurs_calibres: list[str]) -> list[dict]:
    """Une sortie de classement -> lignes du journal (un en-tête « run » puis un « pronostic » par match classé)."""
    g = sortie["gele_le"]; run = f"{sortie['jour']}@{g}"
    tete = {"type": "run", "run": run, "jour": sortie["jour"], "gele_le": g, "modele_sha256": modele_sha256, "seuil": sortie["seuil"],
            "reference": sortie["reference"], "moteurs_calibres": moteurs_calibres, "sources": sortie["sources"],
            "deja_commences": sortie["deja_commences"], "classes": len(sortie["classement"]), "retenus": sortie["retenus"], "message": sortie["message"]}
    return [tete] + [{"type": "pronostic", "run": run, "jour": sortie["jour"], "gele_le": g, **l} for l in sortie["classement"]]


_HORODATAGE = ("gele_le", "run", "empreinte")


def _sans_horodatage(o):
    if isinstance(o, dict):
        return {k: _sans_horodatage(v) for k, v in o.items() if k not in _HORODATAGE}
    if isinstance(o, list):
        return [_sans_horodatage(x) for x in o]
    return o


def contenu(corps: list[dict]) -> str:
    """Contenu d'un gel sans ses horodatages ni empreintes : deux gels de même contenu ne diffèrent que par l'heure."""
    return json.dumps(_sans_horodatage(corps), ensure_ascii=False, sort_keys=True, default=str)


def dernier_gel(jour: str, chemin: str = CHEMIN) -> list[dict] | None:
    """Lignes (en-tête + pronostics) du dernier gel de ce jour dans le journal, ou None."""
    L = lire(chemin); runs = [r["run"] for r in L if r.get("type") == "run" and r.get("jour") == jour]
    if not runs:
        return None
    return [r for r in L if r.get("run") == runs[-1]]


def doublon(corps: list[dict], chemin: str = CHEMIN) -> dict | None:
    """En-tête du dernier gel du même jour si son contenu est identique à `corps` (relance sans changement), sinon None.
    Une relance qui ne change rien n'ajoute rien au journal ; dès qu'une cote, un pronostic, une source ou la liste des matchs
    déjà commencés change, le nouveau gel est ajouté (et le bilan prend le dernier gel avant chaque coup d'envoi)."""
    d = dernier_gel(corps[0]["jour"], chemin)
    return d[0] if d and contenu(d) == contenu(json.loads(json.dumps(corps, default=str))) else None


def verifier(chemin: str = CHEMIN) -> dict:
    """Chaîne d'empreintes intacte ; chaque pronostic gelé avant son coup d'envoi ; tout retenu éligible et au-dessus du seuil de son gel."""
    L = S._lignes(chemin); rup = S.rupture_chaine(L); anomalies = []
    seuils, vus = {}, set()
    for i, _, r in L:
        if r.get("type") == "run":
            if r["run"] in seuils:
                anomalies.append({"ligne": i, "match": None, "motif": f"gel {r['run']} en double (même jour, même seconde)"})
            seuils[r["run"]] = r["seuil"]
        elif r.get("type") == "pronostic":
            if (r.get("run"), r.get("match")) in vus:
                anomalies.append({"ligne": i, "match": r.get("match"), "motif": "match classé deux fois dans le même gel"})
            vus.add((r.get("run"), r.get("match")))
    for i, _, r in L:
        if r.get("type") != "pronostic":
            continue
        m = S.controle_horodatage(r.get("gele_le"), r.get("coup_d_envoi_utc"))
        if m:
            anomalies.append({"ligne": i, "match": r.get("match"), "motif": m})
        if r.get("retenu") and (r.get("probabilite") is None or r["probabilite"] < seuils.get(r.get("run"), 2) or r.get("motif")):
            anomalies.append({"ligne": i, "match": r.get("match"), "motif": "retenu sans être éligible ou sous le seuil"})
        if r.get("run") not in seuils:
            anomalies.append({"ligne": i, "match": r.get("match"), "motif": "pronostic sans en-tête de gel"})
    return {"lignes": len(L), "gels": len(seuils), "pronostics": sum(1 for _, _, r in L if r.get("type") == "pronostic"),
            "chaine_intacte": rup is None, "rupture_ligne": rup, "anomalies": anomalies, "valide": rup is None and not anomalies}


def bilan(F: dict, chemin: str = CHEMIN) -> dict:
    """Règle le dernier pronostic gelé avant le coup d'envoi de chaque match, avec le score réel du flux."""
    dern: dict[str, dict] = {}
    for r in lire(chemin):
        if r.get("type") == "pronostic" and S.controle_horodatage(r.get("gele_le"), r.get("coup_d_envoi_utc")) is None:
            if r["match"] not in dern or S.instant(r["gele_le"]) >= S.instant(dern[r["match"]]["gele_le"]):
                dern[r["match"]] = r
    lignes = []
    for mid, r in sorted(dern.items(), key=lambda kv: (kv[1]["jour"], kv[1]["rang"])):
        sc = (F.get(mid) or {}).get("score")
        lignes.append({"jour": r["jour"], "match": mid, "domicile": r.get("domicile"), "exterieur": r.get("exterieur"), "marche": r["marche"],
                       "competition": r.get("competition"), "coup_d_envoi_utc": r.get("coup_d_envoi_utc"), "moteurs": r.get("moteurs"), "rang": r.get("rang"),
                       "marche_betpawa": (r.get("cote_betpawa") or {}).get("marche"),
                       "cote": r["cote"], "probabilite": r.get("probabilite"), "retenu": r["retenu"], "gele_le": r["gele_le"],
                       "score": None if sc is None else f"{sc[0]}-{sc[1]}", "gagne": None if sc is None else M.gagne_sig(int(r["sig"]), *sc)})

    def res(x):
        x = [l for l in x if l["gagne"] is not None]; k = sum(l["gagne"] for l in x)
        return {"regles": len(x), "gagnes": k, "reussite": round(k / len(x), 4) if x else None,
                "cote_moyenne": round(sum(l["cote"] for l in x) / len(x), 3) if x else None}
    par_jour = {}
    for l in lignes:
        par_jour.setdefault(l["jour"], []).append(l)
    return {"retenus": res([l for l in lignes if l["retenu"]]), "tout_le_classement": res(lignes),
            "par_jour": {j: {"retenus": res([l for l in x if l["retenu"]]), "en_attente": sum(1 for l in x if l["retenu"] and l["gagne"] is None)}
                         for j, x in sorted(par_jour.items())},
            "pronostics": lignes}
