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
        m = VM.get(l["match"]) or {}
        p = next((q for g in (m.get("paris") or {}).values() for q in g if q["marche"] == l["marche"]), None)
        x = {**base({**l, "match_id": l["match"]}), "j": f.stem, "m": l["marche"], "p": nom(l["marche"], l["domicile"], l["exterieur"]), "f": famille(l["marche"]), "cote": l["cote"], "proba": l["probabilite"],
             "moteurs": [[a["moteur"], a["avis"]] for a in l["entrees"]], "opposes": l.get("opposes") or 0, "cote_le": (l.get("cote_betpawa") or {}).get("prise_le")}
        if p:
            x.update(rd=p["reussite_dom"], re=p["reussite_ext"], v=p["verdict"], xg=p["lecture_xg"])
        pronos.append(x)


HIST, INFO, H0 = {}, {}, J("data/derniers_onglets.json")["matchs"]


def infos(i, *secours):
    """Historique complet (mêmes cinq listes que le site : domicile, extérieur, H2H), classement et absents d'un match."""
    if i in INFO:
        return
    k, a = C.get(i) or {}, F.get(i)
    INFO[i] = {"cd": k.get("dom"), "ce": k.get("ext"), "n": k.get("n"), "au": k.get("au")}
    for z in ("div", "ch", "eu"):
        if k.get(z):
            INFO[i][z] = k[z]
    if a:
        INFO[i]["abs"] = [[(y["joueur"], {"injury": "blessé", "suspension": "suspendu"}.get(y.get("type"), y.get("type") or "absent")) for y in a["equipes"][z]["absents"]] for z in ("domicile", "exterieur")]
    if i in H0:
        HIST[i] = H0[i]
        return
    for D0 in ((VM.get(i) or {}).get("derniers_matchs"), *secours):
        if D0 and (D0.get("dom") or D0.get("ext")):
            HIST[i] = {z: [[q["date"], q["adversaire"], q["marques"], q["encaisses"]] for q in D0.get(z) or []] for z in ("dom", "dom_ext", "ext", "ext_dom")}
            HIST[i]["h2h"] = [[q["date"], int(q["domicile"]), q["marques"], q["encaisses"]] for q in D0.get("h2h") or []]
            return


def passe(p):
    a, z = p["reussite_dom"], p["reussite_ext"]
    return f"Passé {a[0]} fois sur {a[1]} à domicile et {z[0]} fois sur {z[1]} à l'extérieur. {p['lecture_xg'][0].upper()}{p['lecture_xg'][1:]}."


def filtre(p):
    q = p.get("filtre_championnat") or {}
    return "" if q.get("garde") is None else f" Championnat : {fr(q['moyenne'])} buts par match, {'gardé' if q['garde'] else 'écarté'} par le filtre."


def avis(p):
    return {"TIENT": "Tient. ", "TIENT AVEC RÉSERVE": "Tient avec réserve. "}.get(p["verdict"], "Ne tient pas. ") + passe(p) + f" Réussi à {round(p['taux'] * 100)} %." + (" Règle validée." if p.get("regle") else "") + filtre(p)


def carte(m, P):
    infos(m["match_id"], (m.get("vf") or {}).get("derniers_matchs"), m.get("derniers_matchs"))
    x = {**base(m), "P": P}
    q = m.get("score") or (m.get("resultat") if isinstance(m.get("resultat"), dict) else None)
    if q:
        x["s"] = q if isinstance(q, list) else [q["buts_dom"], q["buts_ext"]]
    return x


def fin(p, m=None):
    """Résultat du pari tel que le site l'a réglé : 1 gagné, 0 perdu, rien si pas encore réglé."""
    v = p.get("gagne") if "gagne" in p else {"WIN": True, "LOSS": False}.get(p.get("resultat") if isinstance(p.get("resultat"), str) else None)
    return {} if v is None else {"ok": int(v)}


def lister(L, raison):
    return [carte(m, [{"p": p["libelle"], "cote": p["cote"], "r": raison(p, m), **fin(p)} for p in m["paris"]]) for m in L]


def b(d, cle="paris"):
    return {"g": d["gagnes"], "n": d.get(cle) or d["matchs"], "du": d.get("du"), "au": d.get("au")} if d and d.get("gagnes") is not None else None


def bs(k):
    d = VB.get(k)
    return {"g": d["reussis"], "n": d["paris"], "du": d["du"], "au": d["au"]} if d else None


AV = [m for m in V["matchs"] if m["statut"] == "a_venir"]
FI = sorted((m for m in V["matchs"] if m["statut"] == "termine"), key=lambda m: m["coup_d_envoi_utc"] or m["date"], reverse=True)


def verif(f, L=AV):
    """Un onglet d'Analyse Verdict : f(match) -> paris du site, dans l'ordre du taux."""
    S = []
    for m in L:
        P = sorted((p for p in f(m) if p), key=lambda p: -p["taux"])
        if P:
            S.append(carte(m, [{"p": p["libelle"], "cote": p["cote"], "r": avis(p), **fin(p), **({"z": p["z"]} if "z" in p else {})} for p in P]))
    return S


def tous(m):
    return [{**p, "z": [z] + (["regles"] if p.get("regle") else [])} for z in ("buts", "equipes", "victoire", "combos") for p in m["paris"].get(z) or []]


def best(statut="a_venir"):
    dernier, regle = {}, {}
    for l in sorted((R / "data/verif_pronostics/best_selection").glob("journal_*.jsonl")):
        for t in l.read_text(encoding="utf-8").splitlines():
            x = json.loads(t)
            if x["type"] == "pronostic":
                dernier[x["match_id"]] = x["fiche"]
            elif x["type"] == "resultat":
                regle[x["match_id"]] = {"gagne": x["gagne"]}
    S = []
    for i, p in dernier.items():
        if p.get("marche") and i in VM and VM[i]["statut"] == statut:
            q = next((q for q in (VM[i].get("categories") or {}).get("paris") or [] if q["marche"] == p["marche"]), None)
            S.append(carte(VM[i], [{"p": q["libelle"] if q else nom(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"], "r": avis(q) if q else "", **fin(regle.get(i) or q or {})}]))
    return sorted(S, key=lambda m: m["ko"] or "", reverse=statut == "termine")


def sigma(L):
    return [carte(m, [{"p": m.get("libelle") or nom(canon(m["marche"]), m["domicile"], m["exterieur"]), "cote": m["cote"], "r": f"Règle n° {m['regle'] + 1} remplie. Elle a réussi {m['etude'][0]} fois sur {m['etude'][1]} dans l'étude des saisons passées" + (f" et {m['archive'][0]} sur {m['archive'][1]} avec les vraies cotes BetPawa." if m.get("archive") else "."), **fin(m)}]) for m in L]


def elites(L):
    S = []
    for m in L:
        q = m.get("pari")
        S.append(carte(m, [{"p": (q or {}).get("libelle") or nom(canon(m["marche"]), m["domicile"], m["exterieur"]), "cote": m["cote"], "r": passe(q) if q and q.get("reussite_dom") else "", **fin(m)}]))
    return S


def europe(cle):
    """Matchs terminés des deux méthodes Europe : dernier pronostic gelé avant le match et son résultat, lus dans le journal."""
    P, S, H = {}, [], {}
    for f in dict.fromkeys(("sigma_europe", cle)):
        for t in (R / f"data/{f}/journal.jsonl").read_text(encoding="utf-8").splitlines():
            x = json.loads(t)
            if x["type"] == "pronostic":
                H.setdefault(x["match_id"], x["fiche"].get("derniers_matchs"))
                if f == cle:
                    P[x["match_id"]] = x["fiche"]
            elif f == cle and x["match_id"] in P:
                m = {**P[x["match_id"]], "score": x["score"]}
                if cle == "sigma_europe":
                    q = {"p": m["libelle"].split(" (")[0], "cote": m["cote"], "r": "Règle Sigma Europe remplie, cote BetPawa dans sa fourchette.", **fin(x)}
                else:
                    g, y = m.get("principal"), next((y for y in x["paris"] if y["role"] == "principal" and y.get("gagne") is not None and not y.get("rembourse")), None)
                    if not g or not y:
                        continue
                    q = {"p": nom(canon("|".join(y["cle"])), m["domicile"], m["exterieur"]), "cote": y["cote"], "r": f"Vrai dans {g['k']} scénarios sur {g['n']}, d'après les matchs passés des deux équipes.", **fin(y)}
                S.append((m, q))
    return [carte({**m, "derniers_matchs": H.get(m["match_id"])}, [q]) for m, q in sorted(S, key=lambda z: z[0]["coup_d_envoi_utc"], reverse=True)]


PS = {x: J(f"data/pat_selection/{x}/pronostics.json") for x in ("buts", "points", "robustes", "classement", "btts")}
tri, moi, sce, eli, sig = (J(f"data/{x}/pronostics.json") for x in ("trident", "moteurs", "scenarios", "elites", "sigma"))
v3, gem = J("data/v3/pronostics_v3.json"), J("data/gemini_pronostics/pronostics.json")
eg, eu = J("data/europe_gamma/pronostics.json"), J("data/sigma_europe/pronostics.json")
ts = tri["trident_sigma"]
profil = lambda p, m: f"{p['reussis']} réussis sur {p['matchs']} matchs passés du même profil." if "reussis" in p else "Vient de l'onglet Catégories d'Analyse Verdict."
G = [m for m in gem["matchs"] if m["coup_d_envoi_utc"] > gem["genere_le"][:19] and m["verdict"] == "RETENU" and m.get("pronostic")]
DEC = {"CONFIRMER": "Confirmé. ", "AMÉLIORER": "Amélioré. "}


rt = lambda p, m: ". ".join(x["texte"][0].upper() + x["texte"][1:] for x in p["sources"]) + "."
rs = lambda p, m: " ".join(p.get("raisons") or [])
rc = lambda p, m: f"Scénario {p['scenario']} : {p['condition']}. {p['historique'][0]} réussis sur {p['historique'][1]} dans l'histoire."
rm = lambda p, m: f"Source : {p['source']}. {p['constat']}"
cat = lambda m: (m.get("categories") or {}).get("paris") or []
GF = sorted((m for m in gem["matchs"] if (m.get("pronostic") or {}).get("resultat")), key=lambda m: m["coup_d_envoi_utc"] or m["date"], reverse=True)


def gemini(L):
    return [carte(m, [{"p": m["pronostic"]["libelle"], "cote": m["pronostic"]["cote"], "r": DEC.get(m.get("decision"), "") + (m.get("raison") or ""), **fin(m["pronostic"])}]) for m in L]


def onglet(t, L, bilan=None, finis=()):
    return {"t": t, "L": sorted(L, key=lambda m: m["ko"] or m.get("j") or ""), "b": bilan, "F": list(finis)}


for p in pronos:
    infos(p["id"])
moteurs = {
    # Buts, Équipes, Combos, Victoire et Règles sont des filtres de « Tous » (z), comme sur la page
    "verdict": [onglet("Tous", verif(tous), {"g": GEL["reussis"], "n": GEL["paris"]}, verif(tous, FI))] + [{"t": t, "z": z, "b": bs(z)} for t, z in (("Buts", "buts"), ("Équipes", "equipes"), ("Combos", "combos"), ("Victoire", "victoire"), ("Règles", "regles"))]
    + [onglet("Étude", verif(lambda m: m.get("etude_paris") or []), bs("etude"), verif(lambda m: m.get("etude_paris") or [], FI))]
    + [onglet(t, verif(f), bs(z), verif(f, FI)) for t, z in (("+1,5 buts", "plus15"), ("+2,5 buts", "plus25"), ("−3,5 buts", "moins35")) for f in [lambda m, z=z: [(m.get(z) or {}).get("pari")]]],
    "categories": [onglet("Catégories", verif(cat), bs("categories"), verif(cat, FI))],
    "best": [onglet("Best sélection", best(), b(J("data/verif_pronostics/best_selection/bilan.json")["tout"]), best("termine"))],
    "sigma": [onglet(o["titre"], sigma(q("a_venir")), b(sig["bilan"].get(o["cle"]), "matchs"), sigma(q("reglees"))) for o in sig["onglets"] for q in [lambda z, o=o: [m for m in sig[z] if o["cle"] in ("tout", m["famille"])]]],
    "elites": [onglet(o["titre"], elites(q("a_venir")), b(eli["bilan"].get(o["cle"]), "matchs"), elites(q("reglees"))) for o in eli["onglets"] for q in [lambda z, o=o: [m for m in eli[z] if o["cle"] in ("tout", m["marche"])]]],
    "pat": [onglet(t, lister(PS[k]["a_venir"], profil), b(PS[k]["bilan"]["tout"]), lister(PS[k]["reglees"], profil)) for t, k in (("Buts", "buts"), ("Buts + points", "points"), ("Robustes", "robustes"), ("Classement", "classement"), ("Les deux marquent", "btts"))],
    "trident": [onglet("Trident", lister(tri["a_venir"], rt), b(tri["bilan"]["tout"]), lister(tri["reglees"], rt)), onglet("Trident + Sigma", lister(ts["a_venir"], rs), b(ts["bilan"].get("tout")), lister(ts["reglees"], rs))],
    "scenarios": [onglet("Scénarios", lister(sce["a_venir"], rc), b(sce["bilan"]["tout"]), lister(sce["reglees"], rc))],
    "moteurs": [onglet("Pronostics des moteurs", lister(moi["a_venir"], rm), b(moi["bilan"]["tout"]), lister(moi["reglees"], rm))],
    "gemini": [onglet("Gemini", gemini(G), {"g": gem["bilan"]["total"]["finaux_gagnes"], "n": gem["bilan"]["total"]["finaux"]}, gemini(GF))],
    "europe": [onglet("Europe-Gamma", [], {"g": eg["bilan"]["apercu_non_calibre"]["gagnes"], "n": eg["bilan"]["apercu_non_calibre"]["regles"]}, europe("europe_gamma")), onglet("Sigma Europe", [], b(eu["bilan"]["tout"], "matchs"), europe("sigma_europe"))],
    "v3": [onglet("V3", [{**carte({**m, "coup_d_envoi_utc": None}, [{"p": p["libelle"], "cote": p["cote"], "r": p["justification"].replace("✓ ", "").replace(" ; ", ". ") + "."} for p in m["selections"]]), "j": m["date"], "h": m["heure"]} for m in v3["matchs"] if m["selections"]])],
    "selections": [onglet("Équipe nationale", [])],
    "corners": [onglet("Corners et cartons", [])],
}
assert not eg["a_venir"] and not eu["a_venir"], "Europe a des matchs à venir : à brancher"
T = J("data/tickets_note/page.json")
PJ = {j: {"g": x["retenus"]["gagnes"], "n": x["retenus"]["regles"]} for j, x in BIL["par_jour"].items() if x["retenus"].get("regles")}
finis = [{"j": p["jour"], "d": p["domicile"], "e": p["exterieur"], "s": p["score"], "p": nom(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"], "ok": p["gagne"]} for p in BIL["pronostics"] if p["retenu"] and isinstance(p["gagne"], bool)]
D = {"genere_le": J("data/selector/classement.json").get("gele_le"), "jours": jours, "pronos": pronos, "moteurs": moteurs, "hist": HIST, "infos": INFO, "bilan": {"g": BIL["retenus"]["gagnes"], "n": BIL["retenus"]["regles"], "jours": PJ}, "finis": finis,
     "tickets": {j: x for j, x in T["jours"].items()}}
sortie = R / "prototype/donnees.js"
sortie.write_text("window.D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(sortie.stat().st_size, len(pronos), len(HIST), len(INFO))
for k, O in moteurs.items():
    print(k, [(o["t"], len(o["L"]), len(o["F"]), [m["s"] for m in o["F"][:1]], sum("ok" not in p for m in o["F"] for p in m["P"])) for o in O if "L" in o])
