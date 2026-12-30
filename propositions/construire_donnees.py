"""Photo des vraies données du site pour les propositions visuelles (lecture seule ; écrit seulement propositions/donnees.js).
Aucun moteur, calcul, cote ni donnée du site n'est modifié. Usage : python propositions/construire_donnees.py"""
import json
from datetime import datetime, timedelta
from pathlib import Path

R = Path(__file__).resolve().parents[1]
lire = lambda f: json.loads((R / f).read_text(encoding="utf-8"))
heure = lambda k: (datetime.fromisoformat(k.replace("Z", "+00:00")) + timedelta(hours=1)).strftime("%H:%M")   # Douala = UTC+1
C, B, V = lire("data/selector/classement.json"), lire("data/selector/bilan.json"), lire("data/verif_pronostics/page_verif.json")
K, T, A, J = lire("data/classements_matchs.json")["matchs"], lire("data/tickets_note/page.json"), lire("data/accueil/tickets_accueil.json"), lire("journal.json")
FICHES = {m["match_id"]: m for m in V["matchs"]}


def nom(m, d, e):
    simple = {"1": f"{d} gagne", "2": f"{e} gagne", "1N": f"{d} ou nul", "N2": f"{e} ou nul", "12": "Pas de match nul", "btts_oui": "Les deux équipes marquent",
              "btts_non": "Une équipe ne marque pas", "cage_dom_non": f"{e} marque", "cage_ext_non": f"{d} marque"}
    if "&" in m:
        a, b = (nom(x, d, e) for x in m.split("&", 1))
        return f"{a} et {b[0].lower()}{b[1:]}"
    if m in simple:
        return simple[m]
    for p, q in (("total_", ""), ("dom_", d), ("ext_", e)):
        if m.startswith(p):
            sens, ligne = m[len(p):].split("_")
            return f"{q + ' : ' if q else ''}{sens} de {ligne.replace('.', ',')} buts" if q else f"{sens.capitalize()} de {ligne.replace('.', ',')} buts"
    raise ValueError(m)


def match(x):
    i, d, e = x["match"], x["domicile"], x["exterieur"]
    f, k = FICHES.get(i, {}), K.get(i)
    pari = next((p for g in (f.get("paris") or {}).values() for p in g if p["marche"] == x["marche"]), None)
    forme = lambda c: [[m["marques"], m["encaisses"], m["adversaire"]] for m in (f.get("derniers_matchs") or {}).get(c, [])[:5]]
    but = lambda c: [f["equipes"][c]["buts_marques"], f["equipes"][c]["buts_encaisses"]] if f.get("equipes") else None
    return {"id": i, "rang": x["rang"], "comp": x["competition"], "d": d, "e": e, "h": heure(x["coup_d_envoi_utc"]), "ko": x["coup_d_envoi_utc"], "pari": nom(x["marche"], d, e),
            "cote": x["cote"], "chance": round(x["probabilite"] * 100), "rd": pari and pari["reussite_dom"], "re": pari and pari["reussite_ext"],
            "fd": forme("dom"), "fe": forme("ext"), "bd": but("dom"), "be": but("ext"), "cd": k and k["dom"], "ce": k and k["ext"], "n": k and k["n"]}


def jambe(p):
    return {"d": p["domicile"], "e": p["exterieur"], "comp": " ".join(p["competition"].split()), "h": heure(p["coup_d_envoi_utc"]), "jour": p["jour"] if "jour" in p else p["date"],
            "pari": p.get("libelle") or p["marche"], "cote": p["cote"]}


def ticket(titre, legs):
    c = 1.0
    for p in legs:
        c *= p["cote"]
    return {"titre": titre, "cote": round(c, 2), "legs": [jambe(p) for p in legs]}


tickets = [ticket(A["tickets"][0]["nom"], A["tickets"][0]["selection"])]
for jour in sorted(T["jours"])[:2]:
    co = T["jours"][jour].get("coriaces") or {"tickets": {}}
    P = (co.get("pronostics") or [])
    for t, lib in (("2", "Les 2 meilleurs"), ("3", "Les 3 meilleurs")):
        for legs in co["tickets"].get(t, [])[:1]:
            tickets.append(ticket(lib, [P[l] if isinstance(l, int) else l for l in legs]))
jours = [{"j": j, "g": v["retenus"]["gagnes"], "n": v["retenus"]["regles"]} for j, v in sorted(B["par_jour"].items()) if v["retenus"]["regles"]]
dernier = jours[-1]["j"]
res = [{"d": p["domicile"], "e": p["exterieur"], "comp": p["competition"], "score": p["score"], "ok": p["gagne"], "pari": nom(p["marche"], p["domicile"], p["exterieur"]), "cote": p["cote"]}
       for p in B["pronostics"] if p["jour"] == dernier and p["retenu"] and p.get("gagne") is not None and p.get("score")]
suivre = [{"eq": q["equipe"], "ligue": q["ligue"], "marche": q["marche"], "g": q["gagnes"], "n": q["joues"], "adv": q["prochain_match"]["adversaire"], "date": q["prochain_match"]["date"], "h": q["prochain_match"]["heure"]}
          for q in J["equipes_a_suivre"] if q.get("prochain_match") and q["joues"] >= 10][:8]
D = {"jour": C["jour"], "matchs": [match(x) for x in C["classement"] if x["retenu"]], "bilan": {"g": B["retenus"]["gagnes"], "n": B["retenus"]["regles"], "jours": jours}, "hier": {"jour": dernier, "res": res},
     "tickets": tickets, "tb": {"g": T["bilan"]["coriaces"]["pronostics"]["gagnes"], "n": T["bilan"]["coriaces"]["pronostics"]["paris"], "du": T["bilan"]["coriaces"]["du"], "au": T["bilan"]["coriaces"]["au"]},
     "journal": {"matchs": J["donnees"]["matchs"], "cotes": J["donnees"]["cotes_reglees"], "du": J["donnees"]["periode"][0], "suivre": suivre}}
(R / "propositions" / "donnees.js").write_text("/* Photo des données réelles du site : voir construire_donnees.py */\nwindow.D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(len(D["matchs"]), "matchs,", len(jours), "jours,", len(res), "résultats,", len(tickets), "tickets,", len(suivre), "équipes")
assert sum(j["g"] for j in jours) == D["bilan"]["g"] and sum(j["n"] for j in jours) == D["bilan"]["n"]
