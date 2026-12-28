"""Prototype du parcours : instantané des vraies données du site (lecture seule). Aucun calcul de pronostic, aucune sélection nouvelle.
Usage : python prototype/construire_donnees.py  ->  prototype/donnees.js"""
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parents[1]
J = lambda f: json.loads((R / f).read_text(encoding="utf-8"))
fr = lambda x: str(x).replace(".", ",")
signe = lambda x: ("+" if x > 0 else "−") + fr(f"{abs(x):g}")


def nom(m, d, e):
    """Nom simple d'un pari. Un marché inconnu garde son nom."""
    if "&" in m:
        a, b = (nom(x, d, e) for x in m.split("&", 1))
        return f"{a} et {b[0].lower()}{b[1:]}"
    S = {"1": f"{d} gagne", "2": f"{e} gagne", "N": "Match nul", "1N": f"{d} ou nul", "N2": f"{e} ou nul", "12": "Pas de match nul", "btts_oui": "Les deux équipes marquent",
         "btts_non": "Une équipe au moins ne marque pas", "cage_dom_non": f"{e} marque", "cage_ext_non": f"{d} marque", "cage_dom_oui": f"{e} ne marque pas", "cage_ext_oui": f"{d} ne marque pas"}
    if m in S:
        return S[m]
    if r := re.match(r"total_(plus|moins)_(\d+\.5)$", m):
        return f"{r[1].capitalize()} de {fr(r[2])} buts"
    if r := re.match(r"(dom|ext)_(plus|moins)_(\d+\.5)$", m):
        return f"{d if r[1] == 'dom' else e} : {r[2]} de {fr(r[3])} but{'s' if float(r[3]) > 1 else ''}"
    if r := re.match(r"handicap_(-?\d+\.5)\|(domicile|exterieur)$", m):
        return f"Handicap {d} {signe(float(r[1]))}" if r[2] == "domicile" else f"Handicap {e} {signe(-float(r[1]))}"
    if r := re.match(r"handicap_3issues_(-?\d+)\|(1|2)$", m):
        return f"Handicap 3 issues {signe(float(r[1]))} : {d if r[2] == '1' else e}"
    return m.replace("_", " ")


def famille(m):
    if "&" in m:
        return "Deux conditions"
    if m.startswith("total") or m.startswith("btts"):
        return "Buts du match"
    if re.match(r"(dom|ext)_|cage_", m):
        return "Buts d'une équipe"
    if m.startswith("handicap"):
        return "Handicap"
    return "Résultat du match"


def canon(k):
    """Clé BetPawa (Sigma, Élites) -> nom canonique du Selector."""
    E = {"victoire_domicile": "1", "double_chance_1x": "1N", "plus_1_5": "total_plus_1.5", "dc_moins_4_5": "1N&total_moins_4.5"}
    if k in E:
        return E[k]
    if r := re.match(r"1x2\|(.)$", k):
        return {"X": "N"}.get(r[1], r[1])
    if r := re.match(r"double_chance\|(\w+)$", k):
        return r[1]
    if r := re.match(r"over_under_(\d+\.5)\|(\w+)$", k):
        return f"total_{r[2]}_{r[1]}"
    if r := re.match(r"over_under_(dom|ext)\w+_(\d+\.5)\|(\w+)$", k):
        return f"{r[1]}_{r[3]}_{r[2]}"
    if r := re.match(r"cages_inviolees_(dom|ext)\w+\|(\w+)$", k):
        return f"cage_{r[1]}_{r[2]}"
    if r := re.match(r"dc_total_(\d+\.5)\|(\w+)\|(\w+)$", k):
        return f"{r[2]}&total_{r[3]}_{r[1]}"
    return k


V = J("data/verif_pronostics/page_verif.json")
VM = {m["match_id"]: m for m in V["matchs"]}
C = J("data/classements_matchs.json")["matchs"]
F = J("data/renseignements/fotmob/page.json")["matchs"]
BIL = J("data/selector/bilan.json")
GEL = J("data/verif_pronostics/bilan.json")["par_verdict"]["TIENT"]
VB = V["bilan_selections"]


def base(m):
    return {"id": m["match_id"], "ko": m["coup_d_envoi_utc"], "c": re.sub(r"\s+", " ", m["competition"]).strip(), "d": m["domicile"], "e": m["exterieur"]}


pronos, jours = [], []
for f in sorted((R / "data/selector/classements").glob("*.json")):
    if f.stem < J("data/selector/classement.json")["classement"][0]["coup_d_envoi_utc"][:10]:
        continue
    j = json.loads(f.read_text(encoding="utf-8"))
    jours.append({"j": f.stem, "analyses": len(j["classement"]), "gele": j.get("gele_le")})
    for l in j["classement"]:
        if not l["retenu"]:
            continue
        m, k = VM.get(l["match"]) or {}, C.get(l["match"]) or {}
        p = next((q for g in (m.get("paris") or {}).values() for q in g if q["marche"] == l["marche"]), None)
        x = {**base({**l, "match_id": l["match"]}), "j": f.stem, "m": l["marche"], "p": nom(l["marche"], l["domicile"], l["exterieur"]), "f": famille(l["marche"]), "cote": l["cote"], "proba": l["probabilite"],
             "moteurs": [[a["moteur"], a["avis"]] for a in l["entrees"]], "opposes": l.get("opposes") or 0, "cd": k.get("dom"), "ce": k.get("ext"), "cote_le": (l.get("cote_betpawa") or {}).get("prise_le")}
        if p:
            x.update(rd=p["reussite_dom"], re=p["reussite_ext"], v=p["verdict"], xg=p["lecture_xg"])
        D = m.get("derniers_matchs") or {}
        x["ld"], x["le"] = ([[q["adversaire"], q["marques"], q["encaisses"], q["date"]] for q in (D.get(z) or [])[:5]] for z in ("dom", "ext"))
        q = m.get("equipes") or {}
        if q.get("dom") and q.get("ext"):
            x["ba"] = m.get("buts_attendus")
        a = F.get(l["match"])
        if a:
            x["abs"] = [[(y["joueur"], {"injury": "blessé", "suspension": "suspendu"}.get(y.get("type"), y.get("type") or "absent")) for y in a["equipes"][z]["absents"]] for z in ("domicile", "exterieur")]
        pronos.append(x)


def liste(f):
    return J(f)["a_venir"]


def paris(L, canonise=False):
    S = []
    for m in L:
        for p in (m.get("paris") or [m])[:1]:
            k = canon(p["marche"]) if canonise else None
            S.append({**base(m), "p": nom(k, m["domicile"], m["exterieur"]) if k else p["libelle"], "cote": p["cote"]})
    return S


def verdict():
    S = []
    for m in V["matchs"]:
        L = [p for g in m["paris"].values() for p in g]
        if m["statut"] != "a_venir" or not L:
            continue
        p = sorted(L, key=lambda p: (-p["taux"], p["verdict"] != "TIENT", -(p["reussite_dom"][1] + p["reussite_ext"][1])))[0]
        if p["verdict"] == "TIENT":
            S.append({**base(m), "p": p["libelle"], "cote": p["cote"]})
    return S


def best():
    dernier = {}
    for l in (R / "data/verif_pronostics/best_selection").glob("journal_*.jsonl"):
        for t in l.read_text(encoding="utf-8").splitlines():
            x = json.loads(t)
            if x["type"] == "pronostic":
                dernier[x["match_id"]] = x["fiche"]
    return [{**base(p), "p": nom(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"]} for i, p in dernier.items() if p.get("marche") and i in VM and VM[i]["statut"] == "a_venir"]


def b(d, cle="paris"):
    return {"g": d["gagnes"], "n": d.get(cle) or d["matchs"], "du": d.get("du"), "au": d.get("au")} if d.get("gagnes") is not None else None


pat, tri, moi, sce, eli, sig = (J(f"data/{x}/pronostics.json") for x in ("pat_selection/robustes", "trident", "moteurs", "scenarios", "elites", "sigma"))
v3 = J("data/v3/pronostics_v3.json")
gem = J("data/gemini_pronostics/pronostics.json")
eu = J("data/sigma_europe/pronostics.json")
moteurs = {
    "verdict": {"b": {"g": GEL["reussis"], "n": GEL["paris"]}, "L": verdict()},
    "categories": {"b": {"g": VB["categories"]["reussis"], "n": VB["categories"]["paris"], "du": VB["categories"]["du"], "au": VB["categories"]["au"]},
                   "L": [{**base(m), "p": p["libelle"], "cote": p["cote"]} for m in V["matchs"] if m["statut"] == "a_venir" for p in ((m.get("categories") or {}).get("paris") or [])]},
    "best": {"b": b(J("data/verif_pronostics/best_selection/bilan.json")["tout"]), "L": best()},
    "sigma": {"b": b(sig["bilan"]["tout"], "matchs"), "L": paris(sig["a_venir"], True)},
    "elites": {"b": b(eli["bilan"]["tout"], "matchs"), "L": paris([m for m in eli["a_venir"]], True)},
    "pat": {"b": b(pat["bilan"]["tout"]), "L": paris(pat["a_venir"])},
    "trident": {"b": b(tri["bilan"]["tout"]), "L": paris(tri["a_venir"])},
    "moteurs": {"b": b(moi["bilan"]["tout"]), "L": paris(moi["a_venir"])},
    "scenarios": {"b": b(sce["bilan"]["tout"]), "L": paris(sce["a_venir"])},
    "gemini": {"b": {"g": gem["bilan"]["total"]["finaux_gagnes"], "n": gem["bilan"]["total"]["finaux"]}, "L": []},
    "europe": {"b": b(eu["bilan"]["tout"], "matchs"), "L": paris(eu["a_venir"], True)},
    "v3": {"b": None, "L": [{"id": m["match_id"], "j": m["date"], "h": m["heure"], "ko": None, "c": m["competition"], "d": m["domicile"], "e": m["exterieur"], "p": m["selections"][0]["libelle"], "cote": m["selections"][0]["cote"]} for m in v3["matchs"] if m["selections"]]},
    "selections": {"b": None, "L": []},
}
for x in moteurs.values():
    x["L"].sort(key=lambda m: m["ko"] or m.get("j") or "")
T = J("data/tickets_note/page.json")
PJ = {j: {"g": x["retenus"]["gagnes"], "n": x["retenus"]["regles"]} for j, x in BIL["par_jour"].items() if x["retenus"].get("regles")}
finis = [{"j": p["jour"], "d": p["domicile"], "e": p["exterieur"], "s": p["score"], "p": nom(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"], "ok": p["gagne"]} for p in BIL["pronostics"] if p["retenu"] and isinstance(p["gagne"], bool)]
D = {"genere_le": J("data/selector/classement.json").get("gele_le"), "jours": jours, "pronos": pronos, "moteurs": moteurs, "bilan": {"g": BIL["retenus"]["gagnes"], "n": BIL["retenus"]["regles"], "jours": PJ}, "finis": finis,
     "tickets": {j: x for j, x in T["jours"].items()}}
sortie = R / "prototype/donnees.js"
sortie.write_text("window.D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(sortie.stat().st_size, len(pronos), {k: (len(x["L"]), x["b"]) for k, x in moteurs.items()})
print(sorted({p["p"] for p in pronos})[:60])
print(json.dumps(next(iter(T["jours"].values())), ensure_ascii=False)[-1500:], list(next(iter(T["jours"].values()))))
