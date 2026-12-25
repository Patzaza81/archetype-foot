"""Essai du 25/12/2026 : code source en début de conversation, comparé au système actuel et à la PR 258. Branche d'essai seulement."""
import json, os, sys, time
from pathlib import Path
import verif_pronostic as V
from renseignements import gemini_contexte as C, gemini_navigateur as G, gemini_pronostics as P, gp_ancien as O
MODES = os.environ.get("MODES", "E"); TOURS = int(os.environ.get("TOURS", "1"))
page = G.charger(G.PAGE); M = {m["match_id"]: m for m in page["matchs"]}; CL = G.charger(P.CLASSEMENTS).get("matchs")
R = G.charger(Path("data/pat_selection/robustes/pronostics.json")); ROB = {x["match_id"]: x for x in R["a_venir"]}
S = [x for x in P.selection(page, [], P.utc(), CL, V.CATALOGUE) if x["date"] == "2026-12-26"][:20]
for x in S: x["archetype"] = P.donnees_archetype(M[x["match_id"]], x["pari"], ROB)
OS = {x["match_id"]: x for x in O.selection(page, [], P.utc(), CL)}
LISTES = [S[:10], S[10:]]
D = Path("data/gemini_pronostics/essai_code"); D.mkdir(parents=True, exist_ok=True); import datetime as _d; print("[gemini] départ", _d.datetime.now(), flush=True)
out = []
with G.sync_playwright() as p:
    nav = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-dev-shm-usage"]); ctx = nav.new_context(viewport={"width": 1440, "height": 1100}, locale="fr-FR", timezone_id="Africa/Douala")
    pg = ctx.new_page()
    for tour in range(1, TOURS + 1):
        for k, L in enumerate(LISTES, 1):
            for mode in MODES:
                r = {"mode": mode, "tour": tour, "liste": k, "notes": [], "debut": P.utc().isoformat(timespec="seconds")}
                try:
                    pg.goto(G.GEMINI_URL, wait_until="domcontentloaded", timeout=60000); pg.wait_for_timeout(5000)
                    if mode in "EF":
                        for j, t in enumerate(C.messages()):
                            etat, rep = G.poser(pg, (C.rappel(r["notes"][-1]["corrige"]) if r["notes"] else "") + t); print(f"[gemini] message {j+1} : {etat}, {len(rep)} caractères, model-response {pg.locator('model-response').count()}, copies {pg.evaluate(G.COMPTER)}", flush=True); r["notes"].append({"etat": etat, "longueur": len(t), "reponse": rep[:1500], "corrige": C.corriger(j, rep)})
                    enq = ""
                    if mode == "F":
                        etat, enq = G.poser(pg, (C.rappel(r["notes"][-1]["corrige"]) if r["notes"] else "") + P.construire_prompt_recherche(L)); r["enquete"] = enq; print(f"[gemini] enquête : {etat}, {len(enq)} caractères", flush=True); r["notes_ok"] = True
                    q = P.construire_prompt_code(L).replace("La recherche Google est maintenant OBLIGATOIRE", "Utilise ton enquête du message précédent et complète-la : la recherche Google reste OBLIGATOIRE") if mode == "F" else P.construire_prompt_code(L) if mode == "E" else P.construire_prompt(L) if mode == "C" else O.construire_prompt([OS[x["match_id"]] for x in L])
                    avant = {l["url"] for l in G.extraire_sources(pg)}
                    r["question"] = len(q); q = (C.rappel(r["notes"][-1]["corrige"]) if r["notes"] and mode == "E" else "") + q; r["etat"], rep = G.poser(pg, q)
                    cit = pg.evaluate("""() => { const R = document.querySelectorAll('model-response'); const z = R.length ? R[R.length - 1] : document.querySelector('main'); return [...z.querySelectorAll('*')].filter(e => /source|citation/i.test(e.tagName + ' ' + e.className) && e.innerText && e.innerText.length < 120).map(e => e.tagName.toLowerCase() + ' : ' + e.innerText.replace(/\\s+/g, ' ').trim()); }""")
                    try:
                        z = pg.locator("text=/^MATCH M2/").last; z.scroll_into_view_if_needed(timeout=4000); pg.wait_for_timeout(600)
                    except Exception: pass
                    liens = [l for l in G.extraire_sources(pg) if l["url"] not in avant]
                    pg.screenshot(path=str(D / f"{mode}-{tour}-{k}.png"))
                    lu = P.decouper(rep, len(L))
                    if enq:
                        E2 = P.decouper(enq, len(L))
                        for i in lu: lu[i]["detail"] += "\n\nENQUÊTE :\n" + E2[i]["detail"]
                    F = [P.juger(x, lu[i], liens) for i, x in enumerate(L, 1)]; P.controler(F, page, V.CATALOGUE, P.utc())
                    for f in F: f["parties"] = P.parties(f["analyse"])
                    r.update(reponse=rep, citations=cit, liens=liens, fiches=F)
                    # une adresse citée par Google (lien de la page) ou seulement écrite par Gemini ? et répond-elle ?
                    U = sorted({u for f in F for u in f["sources"]}); r["adresses"] = {}
                    for u in U:
                        try: st = ctx.request.get(u, timeout=12000, max_redirects=5).status
                        except Exception as e: st = type(e).__name__
                        r["adresses"][u] = {"http": st, "lien_google": any(l["url"].split("#")[0].rstrip("/") == u.rstrip("/") for l in liens)}
                    print(f"[gemini] {mode} t{tour} l{k} : code {[sum(c['juste'] for c in n['corrige']) for n in r['notes']]}, question {r['question']}, {r['etat']}, réponse {len(rep)}, citations {len(cit)}, liens {len(liens)}, complets {sum(f['statut']=='COMPLET' for f in F)}/{len(F)}, parties {sum(bool(f['parties']) for f in F)}", flush=True)
                except Exception as e:
                    r["erreur"] = f"{type(e).__name__} {str(e)[:300]}"; print("[gemini]", mode, tour, k, r["erreur"], flush=True)
                out.append(r)
                (D / "resultats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    ctx.close(); nav.close()
