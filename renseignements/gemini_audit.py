"""Contre-expertise des pronostics d'ARCHETYPE par Gemini (demande de Patrick, 25/12/2026).

ARCHETYPE produit le pronostic ; Gemini l'audite et décide CONFIRMER, AMÉLIORER ou REFUSER ; les deux décisions sont gardées.
Ce module écrit le dossier du match (chiffres d'ARCHETYPE seulement, aucun calcul de pari nouveau), lit l'audit de Gemini,
repère ses erreurs de chiffres et ses contradictions, et mesure les pronostics initiaux et finaux sur les matchs terminés.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

DECISIONS = {"CONFIRMER": "RETENU", "AMÉLIORER": "NON RETENU", "REFUSER": "NON RETENU"}
POINTS = ("STATISTIQUES", "DOMICILE ET EXTÉRIEUR", "CONFRONTATIONS", "ABSENCES", "ACTUALITÉ", "COTE")
AVIS = ("SOUTIENT", "CONTREDIT", "NEUTRE", "INTROUVABLE")
MEME_SENS = {"FAVORABLE": "SOUTIENT", "DÉFAVORABLE": "CONTREDIT", "INDÉTERMINÉ": "INTROUVABLE", "INDÉTERMINÉE": "INTROUVABLE"}     # mots que Gemini reprend du bilan des absences
AUDIT = re.compile(r"^\W*AUDIT\s*\|\s*([^|\n]+?)\s*\|\s*(SOUTIENT|CONTREDIT|NEUTRE|INTROUVABLE|FAVORABLE|DÉFAVORABLE|INDÉTERMINÉE?)\b[^|\n]*\|\s*([^\n]+)", re.M | re.I)


def _n(v, d=2) -> str:
    return "inconnu" if v is None else f"{v:.{d}f}"


def _serie(nom: str, lieu: str, L: list[dict], n: int) -> str:
    """Bilan chiffré d'une équipe à un lieu, puis ses scores : tout vient des matchs réels d'ARCHETYPE."""
    if not L:
        return f"{nom} {lieu} : aucun match disponible"
    m, e = [x["marques"] for x in L], [x["encaisses"] for x in L]
    v, d = sum(a > b for a, b in zip(m, e)), sum(a < b for a, b in zip(m, e))
    N = len(L)
    return (f"{nom} {lieu}, {N} matchs : {v} victoires, {N - v - d} nuls, {d} défaites ; {sum(m) / N:.2f} but marqué et {sum(e) / N:.2f} encaissé par match ; "
            f"a marqué {sum(x > 0 for x in m)}/{N}, a encaissé {sum(x > 0 for x in e)}/{N} ; "
            f"scores (buts de l'équipe d'abord) : {', '.join(f'''{x['marques']}-{x['encaisses']} {x['adversaire']} {x['date'][8:10]}/{x['date'][5:7]}''' for x in L[:n])}")


def confrontations(m: dict) -> list[str]:
    """Matchs déjà joués entre ces deux équipes et présents dans ARCHETYPE : même date, score en miroir, nom de l'adversaire reconnu."""
    d = m.get("derniers_matchs") or {}
    mots = lambda t: {w[:4].lower() for w in re.findall(r"\w{4,}", t or "")}
    R = []
    for a, b, chez in (("dom", "ext", "domicile"), ("dom_ext", "ext_dom", "exterieur")):
        for x in d.get(a) or []:
            for y in d.get(b) or []:
                if x["date"] == y["date"] and (x["marques"], x["encaisses"]) == (y["encaisses"], y["marques"]) and (mots(x["adversaire"]) & mots(m["exterieur"]) or mots(y["adversaire"]) & mots(m["domicile"])):
                    R.append(f"{x['date']} chez {m[chez]} : {m['domicile']} {x['marques']}-{x['encaisses']} {m['exterieur']}")
    return sorted(R, reverse=True)


def dossier(m: dict, pari: dict, classement: dict, passages: dict | None, genere_le: str | None) -> str:
    """Tout ce qu'ARCHETYPE sait du match et de son pronostic initial. Un chiffre absent est écrit « inconnu », jamais estimé."""
    d, E, b = m.get("derniers_matchs") or {}, m.get("equipes") or {}, m.get("buts_attendus") or [None, None]
    q = next((p for p in ((m.get("categories") or {}).get("paris") or []) if p.get("marche") == pari["marche"]), {})
    cat, ch = q.get("categorie") or {}, E.get("championnat") or {}
    L = [f"Dossier ARCHETYPE, données du {genere_le or 'inconnu'}"]
    cl = [f"{m[e]} {c[0]}e, {c[1]} points en {c[2]} matchs" for k, e in (("dom", "domicile"), ("ext", "exterieur")) if (c := (classement or {}).get(k))]
    L.append("Classement : " + (" ; ".join(cl) or "inconnu"))
    L.append(_serie(m["domicile"], "à domicile", d.get("dom") or [], 10))
    L.append(_serie(m["domicile"], "à l'extérieur", d.get("dom_ext") or [], 5))
    L.append(_serie(m["exterieur"], "à l'extérieur", d.get("ext") or [], 10))
    L.append(_serie(m["exterieur"], "à domicile", d.get("ext_dom") or [], 5))
    for k, e in (("dom", "domicile"), ("ext", "exterieur")):
        s = E.get(k) or {}
        L.append(f"{m[e]}, saison ({s.get('n', 'inconnu')} matchs) : {_n(s.get('buts_marques'))} marqué, {_n(s.get('buts_encaisses'))} encaissé ; xG créé {_n(s.get('xg_cree'))}, concédé {_n(s.get('xg_concede'))}"
                 + (" (xG estimé, pas mesuré)" if s.get("xg_est") else ""))
    L.append(f"Buts attendus par ARCHETYPE : {m['domicile']} {_n(b[0])}, {m['exterieur']} {_n(b[1])}" + (f", total {b[0] + b[1]:.2f}" if None not in b else ""))
    L.append(f"Championnat : {_n(ch.get('buts'))} but par équipe et par match, sur {ch.get('matchs', 'inconnu')} résultats d'équipe")
    H = confrontations(m)
    L.append("Confrontations présentes dans ARCHETYPE : " + (" ; ".join(H) or "aucune"))
    L.append(f"PRONOSTIC INITIAL : {pari['libelle']} ({pari['marche']}), cote {pari['cote']}, probabilité contenue dans la cote {100 / pari['cote']:.1f} %")
    if passages:
        L.append(f"Le pari serait passé {passages['dom'][0]}/{passages['dom'][1]} chez {m['domicile']} à domicile, {passages['ext'][0]}/{passages['ext'][1]} chez {m['exterieur']} à l'extérieur, soit {100 * passages['taux']:.1f} %")
    if cat.get("vus"):
        L.append(f"Matchs semblables de la saison (onglet Catégories) : passé {cat['vus'][0]} fois sur {cat['vus'][1]}, soit {100 * cat['taux_vu']:.1f} %")
    f = lambda v: "sans borne" if v is None else f"{v:.2f}"
    L.append(f"Justification du moteur : verdict {q.get('verdict') or 'inconnu'} ; {q.get('lecture_xg') or 'xG non lu'}"
             + "".join(f" ; {c['libelle']} {c['valeur']:.2f}, intervalle {f(c.get('bas'))} à {f(c.get('haut'))}" for c in cat.get("conditions") or []))
    return "\n".join(L)


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:16]


def lire_audit(detail: str) -> list[dict]:
    """Les six points de contrôle, un avis chacun."""
    R = {}
    for point, avis, preuve in AUDIT.findall(detail or ""):
        p = next((k for k in POINTS if point.upper().replace("É", "E").startswith(k.replace("É", "E")[:6])), None)
        if p and p not in R:
            R[p] = {"point": p, "avis": MEME_SENS.get(avis.upper(), avis.upper()), "preuve": preuve.strip(" |")}
    return [R[p] for p in POINTS if p in R]


def chiffres_faux(texte: str, dossier_: str, autres: str = "") -> list[str]:
    """Fractions « 7/10 » attribuées à ARCHETYPE mais introuvables dans ses données : à vérifier, affichées sur la carte."""
    paires = re.findall(r"\b(\d{1,2})/(\d{1,2})\b", dossier_ + " " + autres)
    for N, v, n, d in re.findall(r"(\d+) matchs : (\d+) victoires, (\d+) nuls, (\d+) défaites", dossier_):
        v, n, d = int(v), int(n), int(d)
        paires += [(x, N) for x in (v, n, d, v + n, n + d, v + d)]
    couples = re.findall(r"\b(\d{1,2})/(\d{1,2})\b[^/]{0,60}?\b(\d{1,2})/(\d{1,2})\b", autres)
    paires += [(int(a) + int(c), int(b) + int(e)) for a, b, c, e in couples]                       # total des deux équipes
    paires += [(int(b) - int(a), b) for a, b in paires if int(b) >= int(a)]                         # le contraire : « n'a pas marqué 1/10 »
    vrais = {f"{a}/{b}" for a, b in paires}
    return sorted({x for x in re.findall(r"(?<![\d/])\d{1,2}/\d{1,2}(?![\d/])", texte or "") if x not in vrais})


def contradictions(decision: str | None, code: str, audit: list[dict], bilan: str | None) -> list[str]:
    """Une décision qui va contre l'audit que Gemini vient lui-même d'écrire."""
    pour, contre = (sum(a["avis"] == v for a in audit) for v in ("SOUTIENT", "CONTREDIT"))
    vides = sum(a["avis"] == "INTROUVABLE" for a in audit)
    R = []
    if decision == "CONFIRMER" and contre > pour:
        R.append("confirmé alors que l'audit le contredit")
    if decision == "REFUSER" and pour and not contre and not vides:
        R.append("refusé alors que rien ne le contredit")
    if decision == "AMÉLIORER" and not contre and pour == len(audit):
        R.append("amélioré alors que tout soutient le pari initial")
    return R


def code_attendu(decision: str, code: str) -> bool:
    return {"CONFIRMER": code == "A", "AMÉLIORER": bool(re.fullmatch(r"R\d{1,2}", code)), "REFUSER": code == "AUCUN"}[decision]


def bilan(chemin: Path, fiches: list[dict], methode: int) -> dict:
    """Pronostics initiaux et finaux sur les matchs terminés, décision par décision. Une ligne par match, écrite une seule fois."""
    lignes = [json.loads(l) for l in chemin.read_text(encoding="utf-8").splitlines() if l.strip()] if chemin.exists() else []
    vus = {l["match_id"] for l in lignes}
    neufs = [{"match_id": f["match_id"], "coup_d_envoi_utc": f["coup_d_envoi_utc"], "decision": f["decision"], "confiance": f.get("confiance"), "methode": f["methode"], "score": f["score"],
              "initial": {k: f["pari"].get(k) for k in ("marche", "cote", "resultat")}, "final": {k: f["pronostic"].get(k) for k in ("marche", "cote", "resultat")} if f.get("pronostic") else None}
             for f in fiches if f.get("score") and f.get("decision") and f["statut"] == "COMPLET" and f["match_id"] not in vus and f["pari"].get("resultat")]
    if neufs:
        with chemin.open("a", encoding="utf-8") as j:
            j.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in neufs)
    T = lignes + neufs
    def compte(L: list[dict]) -> dict:
        fin = [l for l in L if l["final"]]
        return {"matchs": len(L), "initiaux_gagnes": sum(l["initial"]["resultat"] == "WIN" for l in L), "finaux": len(fin), "finaux_gagnes": sum(l["final"]["resultat"] == "WIN" for l in fin)}
    return {"methode": methode, "total": compte(T), **{d: compte([l for l in T if l["decision"] == d]) for d in DECISIONS}}
