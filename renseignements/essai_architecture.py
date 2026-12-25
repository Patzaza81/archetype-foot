"""Essai du 25/12/2026 : 4 façons de donner la même liste à Gemini. Branche d'essai seulement, jamais fusionné."""
import inspect, json, re
from pathlib import Path
import verif_pronostic as V
from renseignements import gemini_navigateur as G, gemini_pronostics as P
page = G.charger(G.PAGE); M = {m["match_id"]: m for m in page["matchs"]}
S = [x for x in P.selection(page, [], P.utc(), G.charger(P.CLASSEMENTS).get("matchs")) if x["date"] == "2026-12-26"][:20]
LISTES = [S[:10], S[10:20]]
def passe(m, marche):
    g, d = V.CATALOGUE[marche], m["derniers_matchs"]
    a = [bool(g(q["marques"], q["encaisses"])) for q in d["dom"]]; b = [bool(g(q["encaisses"], q["marques"])) for q in d["ext"]]
    return f"passé {sum(a)}/{len(a)} dom, {sum(b)}/{len(b)} ext"
CODE = "Voici le vrai code source Python d'ARCHETYPE qui sélectionne ces paris (verif_pronostic.py). Lis-le pour comprendre les règles avant de juger :\n" + inspect.getsource(V.constat) + "\n" + inspect.getsource(V._ajuster) + "\n--- verif_categories.py ---\n" + Path("verif_categories.py").read_text(encoding="utf-8")[:14000] + "\n\n"
REGLE = "Règle d'ARCHETYPE : un pari tient si, dans les matchs déjà joués cette saison, il serait passé plus d'une fois sur deux chez l'équipe à domicile ET chez l'équipe à l'extérieur. Les passages réels sont donnés à côté de chaque pari et de chaque remplacement (dom = l'équipe à domicile, ext = l'équipe à l'extérieur). Ne choisis pas un remplacement passé moins souvent que le pari proposé, sauf information précise et sourcée (absence, suspension, enjeu).\n\n"
def prompt(liste, mode):
    L = json.loads(json.dumps(liste))
    if mode in "CD":
        for x in L:
            m = M[x["match_id"]]
            for p in [x["pari"]] + x["remplacements"]: p["libelle"] += f" [{passe(m, p['marche'])}]"
    t = P.construire_prompt(L)
    return (CODE if mode in "BD" else "") + (REGLE if mode in "CD" else "") + t
R = []
G.CAPTURES.mkdir(parents=True, exist_ok=True); G.VIDEOS.mkdir(parents=True, exist_ok=True); G.ATTENTE_MAX_SECONDES = 200
with G.sync_playwright() as p:
    nav = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-dev-shm-usage"]); ctx = nav.new_context(viewport={"width": 1440, "height": 1100}, locale="fr-FR", timezone_id="Africa/Douala"); pg = ctx.new_page()
    arret = False
    for tour in (1, 2):
        for k, liste in enumerate(LISTES):
            for mode in "ABCD":
                if arret: break
                q = prompt(liste, mode); etat, rep, liens = "ERREUR", "", []
                try:
                    pg.goto(G.GEMINI_URL, wait_until="domcontentloaded", timeout=60000); pg.wait_for_timeout(5000)
                    etat, rep, liens, _ = G.envoyer_prompt(pg, q, len(liste))
                except Exception as e: etat = f"ERREUR {type(e).__name__} {str(e)[:150]}"
                lu = P.decouper(rep, len(liste)); F = [P.juger(x, lu[i], liens) for i, x in enumerate(liste, 1)]
                P.controler(F, page, V.CATALOGUE, P.utc())
                print(f"[gemini] {mode} tour {tour} liste {k+1} : question {len(q)} car., réponse {len(rep)}, {etat}, {sum(f['statut']=='COMPLET' for f in F)}/{len(F)}", flush=True)
                R.append({"mode": mode, "tour": tour, "liste": k, "question": len(q), "etat": etat, "debut": rep[:400], "fiches": F})
                arret = etat in P.REFUS
    ctx.close(); nav.close()
Path("data/gemini_pronostics/essai_architecture.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
