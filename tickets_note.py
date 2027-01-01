"""Page « Tickets » : tickets faits avec la NOTE des pronostics d'Analyse Verdict (Patrick, 15/12/2026). Remplace l'ancien tirage au hasard.

Méthode (étude du 15/12/2026, SANS AUCUNE COTE dans le choix) :
  - candidats = les pronostics que la page Analyse Verdict recommande pour les matchs à venir (verif_pronostic.selections_page : Top 20,
    Règles, Étude, +1,5, +2,5, Catégories, −3,5…), un pronostic = un match + un marché, avec la liste des onglets qui le proposent ;
  - note = moyenne de 6 réussites apprises sur les paris gelés et terminés d'Analyse Verdict : marché, verdict, taux du match, moyenne de
    buts du championnat (saison en cours, matchs joués avant le match), nombre d'onglets qui le proposent, et lesquels ; chaque réussite est
    tirée vers la réussite moyenne (poids K) pour ne pas suivre un petit groupe chanceux ;
  - gardés : les pronostics dont la note atteint le seuil (les 10 % les mieux notés de l'apprentissage) ;
  - tickets du jour (heure de Douala) de 2, 3, 4 et 5 matchs : un pronostic par match, les mieux notés d'abord, sans match commun entre les
    tickets d'une même taille, 2 matchs du même championnat au plus par ticket.
Étude : appris sur 12/11 -> 01/12 (2 523 paris), testé une fois sur 01/12 -> 14/12 (2 523 paris jamais vus) : 70,8 % contre 63,3 %, même avance
chaque semaine. La cote BetPawa est seulement AFFICHÉE (pour jouer le ticket) et lue pour compter le gain réel ; elle ne choisit rien.

TICKETS DES DEUX MARCHÉS CORIACES (Patrick, 15/12/2026, en plus des tickets de la note) : les plus de 1,5 et moins de 3,5 buts recommandés par
Analyse Verdict, QUELLE QUE SOIT leur note, sauf le moins de 3,5 proposé par le seul onglet Top 20 (63,6 % puis 59,6 %) ; chaque jour, quand il y
en a assez, UN ticket des 2 meilleurs et UN ticket des 3 meilleurs (rangés par la note, un pronostic par match, 2 du même championnat au plus).
Étude (paris gelés, sans cote, règle choisie sur 12/11 -> 30/11, testée sur 01/12 -> 14/12) : 75,6 % contre 71,4 % ; ticket des 2 meilleurs
10 jours gagnés sur 14 contre 7 avec la note, des 3 meilleurs 8 sur 14 contre 6. Réglages dans config/tickets_note.json (`coriaces`).

Réglages FIGÉS dans config/tickets_note.json (`apprendre` les refait : décision de Patrick).
Registre en ajout seulement (empreintes chaînées) : data/tickets_note/journal.jsonl, une ligne par jour quand les tickets changent,
seulement AVANT le premier coup d'envoi du jour ; bilan réel = la dernière version gelée avant ce premier coup d'envoi.

TICKETS DES MARCHÉS CONFIRMÉS (Patrick, 01/01/2027 : « j'aimerais que le générateur de tickets utilise ce filtre ») : candidats = les pronostics
de la page Pronostics des moteurs dont le marché est RETENU par le filtre (moteur_moteurs/filtre.py : réussite réelle du marché sur la page).
Rangés comme sur cette page : plus de 1,5 buts de Catégories d'abord, puis la part de l'équipe la moins favorable au même lieu. Mêmes tickets
de 2 à 5 matchs (`tickets`). Fichiers à part, écrits par le passage de Pronostics des moteurs (data/tickets_note/filtres.json et
journal_filtres.jsonl) : les tickets de la note et les coriaces ne changent pas, chacun garde son bilan. Les tickets d'un jour sont figés avant
son premier match, et plus refaits ensuite.

Commandes : python tickets_note.py apprendre [AAAA-MM-JJ] | page | filtres | bilan
"""
import collections, datetime, hashlib, json, os, sys

RACINE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(RACINE, "config", "tickets_note.json")
DOSSIER = os.path.join(RACINE, "data", "tickets_note")
JOURNAL = os.path.join(DOSSIER, "journal.jsonl")
PAGE = os.path.join(DOSSIER, "page.json")
PAGE_VERDICT = os.path.join(RACINE, "data", "verif_pronostics", "page_verif.json")
JOURNAL_VERDICT = os.path.join(RACINE, "data", "verif_pronostics", "journal_selections.jsonl")
CRITERES = ("marche", "verdict", "taux", "championnat", "nb_onglets", "onglets")
TAILLES = (2, 3, 4, 5)
PAGE_MOTEURS = os.path.join(RACINE, "data", "moteurs", "pronostics.json")
JOURNAL_FILTRES = os.path.join(DOSSIER, "journal_filtres.jsonl")
PAGE_FILTRES = os.path.join(DOSSIER, "filtres.json")


def config(chemin=None):
    return json.load(open(chemin or CONFIG, encoding="utf-8"))


def jour_douala(ko):
    try: return (datetime.datetime.strptime(ko, "%Y-%m-%dT%H:%M:%SZ") + datetime.timedelta(hours=1)).date().isoformat()
    except (TypeError, ValueError): return ""


# ---------------------------------------------------------------- les 6 critères d'un pronostic (aucune cote)
def tranche_taux(t):
    return "?" if t is None else "< 70" if t < .7 else "70-80" if t < .8 else "80-90" if t < .9 else ">= 90"


def tranche_championnat(m):
    return "?" if m is None else "< 2,5" if m < 2.5 else "2,5-3" if m < 3 else ">= 3"


def criteres(marche, verdict, taux, moyenne_championnat, onglets):
    o = sorted(set(onglets))
    return {"marche": marche, "verdict": str(verdict), "taux": tranche_taux(taux), "championnat": tranche_championnat(moyenne_championnat),
            "nb_onglets": str(min(len(o), 3)), "onglets": "+".join(o) if len(o) <= 2 else "3 onglets ou plus"}


def note(c, cfg):
    """Moyenne des réussites apprises de ses 6 critères (un groupe jamais vu vaut la réussite moyenne)."""
    R, base = cfg["reussites"], cfg["reussite_moyenne"]
    return sum(R[k].get(c[k], base) for k in CRITERES) / len(CRITERES)


def moyenne_championnat(match_id):
    import filtre_championnat as FC
    A, T = FC.charger(FC.FLUX); x = A.get(match_id)
    return FC.evaluer(x, T)["moyenne"] if x else None


# ---------------------------------------------------------------- apprentissage (réglages figés ensuite)
def paris_gages(jusqu_au=None, journal=JOURNAL_VERDICT):
    """Paris d'Analyse Verdict gelés AVANT le coup d'envoi (dernière version par match, marché et onglet), matchs terminés.
    -> [{match_id, marche, jour, criteres, gagne}] ; jusqu_au : dernier jour (heure de Douala) gardé."""
    import p1_page_donnees as PD, filtre_championnat as FC
    S = PD.scores(); der = {}
    for l in open(journal, encoding="utf-8"):
        r = json.loads(l)
        if r["gele_le"] >= r["coup_d_envoi_utc"]: continue
        for p in r["paris"]:
            k = (r["match_id"], p["marche"], r["selection"])
            if k not in der or der[k][0]["gele_le"] <= r["gele_le"]: der[k] = (r, p)
    grp = {}
    for (mid, mk, sel), (r, p) in der.items():
        j = jour_douala(r["coup_d_envoi_utc"])
        if jusqu_au and j > jusqu_au: continue
        s = S.get(mid)
        s = (tuple(s) if isinstance(s, (list, tuple)) else (s.get("buts_dom"), s.get("buts_ext"))) if s else (None, None)
        if s[0] is None: continue
        w = FC.gagne(mk, *s)
        if w is None: continue
        e = grp.setdefault((mid, mk), {"match_id": mid, "marche": mk, "jour": j, "verdict": p.get("verdict"), "taux": p.get("taux"), "onglets": set(), "gagne": bool(w)})
        e["onglets"].add(sel)
    out = []
    for e in grp.values():
        e["criteres"] = criteres(e["marche"], e["verdict"], e["taux"], moyenne_championnat(e["match_id"]), e["onglets"])
        out.append(e)
    return out


def apprendre(jusqu_au=None, k=30, part=0.10):
    """Réussites de chaque groupe (tirées vers la moyenne, poids k) et seuil = note des `part` mieux notés. -> réglages (non écrits)."""
    P = paris_gages(jusqu_au)
    base = sum(p["gagne"] for p in P) / len(P)
    R = {}
    for c in CRITERES:
        g = collections.defaultdict(list)
        for p in P: g[p["criteres"][c]].append(p["gagne"])
        R[c] = {v: round((sum(w) + k * base) / (len(w) + k), 4) for v, w in g.items()}
    cfg = {"reussites": R, "reussite_moyenne": round(base, 4)}
    notes = sorted((note(p["criteres"], cfg) for p in P), reverse=True)
    return {"regle": "Tickets de la note (Patrick, 15/12/2026) : voir tickets_note.py et docs/TICKETS_NOTE.md", "poids_k": k, "part_gardee": part,
            "seuil": round(notes[max(0, int(len(notes) * part) - 1)], 4), "tailles": list(TAILLES), "meme_championnat_max": 2,
            "appris_sur": {"du": min(p["jour"] for p in P), "au": max(p["jour"] for p in P), "paris": len(P)}, **cfg,
            "etude": "Appris sur 12/11 -> 01/12, testé une fois sur 01/12 -> 14/12 (jamais vu) : 346 retenus sur 2 523, 70,8 % contre 63,3 % "
                     "(semaine du 30/11 : 70,2 % contre 63,4 % ; du 07/12 : 70,3 % contre 63,0 %). Tickets du test, réussite : 2 matchs 49 % "
                     "(hasard 40 %), 3 matchs 34 % (26 %), 4 matchs 26 % (16 %), 5 matchs 19 % (11 %). Gain à mise fixe encore négatif "
                     "(−13 à −17 %) : pronostics plus sûrs, donc moins bien payés."}


# ---------------------------------------------------------------- les pronostics notés et les tickets du jour
def pronostics(d, cfg, tous=False):
    """Pronostics à venir de la page Analyse Verdict, notés ; seulement ceux qui atteignent le seuil (tous=True : tous). -> liste triée par note."""
    import verif_pronostic as VP
    M = {m["match_id"]: m for m in d.get("matchs") or []}; grp = {}
    for (mid, sel), L in VP.selections_page(d)[0].items():
        for p in L:
            e = grp.setdefault((mid, p["marche"]), {"p": p, "onglets": set()}); e["onglets"].add(sel)
            if p["cote"] < e["p"]["cote"]: e["p"] = p
    out = []
    for (mid, mk), e in grp.items():
        m = M[mid]; p = e["p"]
        c = criteres(mk, p.get("verdict"), p.get("taux"), moyenne_championnat(mid), e["onglets"])
        n = note(c, cfg)
        if n < cfg["seuil"] and not tous: continue
        libelle = next((q.get("libelle") for k in VP.ORDRE_FAMILLES for q in (m.get("paris") or {}).get(k) or [] if q["marche"] == mk), None) \
            or next((q.get("libelle") for q in ((m.get("categories") or {}).get("paris") or []) + (m.get("etude_paris") or []) if q["marche"] == mk), None) or mk
        out.append({"match_id": mid, "jour": jour_douala(m["coup_d_envoi_utc"]), "coup_d_envoi_utc": m["coup_d_envoi_utc"], "competition": m.get("competition"),
                    "domicile": m.get("domicile"), "exterieur": m.get("exterieur"), "marche": mk, "libelle": libelle, "cote": p["cote"],
                    "verdict": p.get("verdict"), "taux": p.get("taux"), "onglets": sorted(e["onglets"]), "note": round(n, 4)})
    return sorted(out, key=lambda x: (-x["note"], x["coup_d_envoi_utc"], x["match_id"], x["marche"]))


def coriace(p, cfg):
    """Plus de 1,5 ou moins de 3,5 buts (réglage `coriaces`), sauf s'il n'est proposé que par un onglet écarté (le moins de 3,5 du seul Top 20)."""
    C = cfg.get("coriaces") or {}
    if p["marche"] not in C.get("marches", []): return False
    return set(p["onglets"]) - set((C.get("exclure_si_seulement") or {}).get(p["marche"], [])) != set()


def coriaces(tous, cfg):
    """Les pronostics coriaces parmi TOUS les pronostics notés (quelle que soit la note), triés par note."""
    return [p for p in tous if coriace(p, cfg)]


def tickets(pronos, taille, meme_championnat_max=2):
    """Tickets d'une taille, pour UN jour : un pronostic par match (le mieux noté), les mieux notés d'abord, aucun match dans deux tickets."""
    par_match = {}
    for p in pronos:
        if p["match_id"] not in par_match: par_match[p["match_id"]] = p      # pronos déjà triés par note décroissante
    pool = list(par_match.values()); T = []
    while True:
        t, comp = [], collections.Counter()
        for p in pool:
            if comp[p["competition"]] >= meme_championnat_max: continue
            t.append(p); comp[p["competition"]] += 1
            if len(t) == taille: break
        if len(t) < taille: return T
        T.append(t); ids = {p["match_id"] for p in t}; pool = [p for p in pool if p["match_id"] not in ids]


def jours(pronos, cfg, maintenant, cor=None):
    """{jour: {pronostics, tickets {taille: [[pronostics]]}, coriaces {pronostics, tickets {taille: [le ticket des meilleurs]}}}}
    pour les matchs pas encore commencés ; cor = pronostics coriaces (sinon aucun)."""
    out, cor = {}, cor or []
    tc = (cfg.get("coriaces") or {}).get("tailles", [])
    for j in sorted({p["jour"] for p in pronos} | {p["jour"] for p in cor}):
        P = [p for p in pronos if p["jour"] == j and p["coup_d_envoi_utc"] > maintenant]
        C = [p for p in cor if p["jour"] == j and p["coup_d_envoi_utc"] > maintenant]
        if not P and not C: continue
        out[j] = {"pronostics": P, "tickets": {str(k): tickets(P, k, cfg["meme_championnat_max"]) for k in cfg["tailles"]}}
        if C: out[j]["coriaces"] = {"pronostics": C, "tickets": {str(k): tickets(C, k, cfg["meme_championnat_max"])[:1] for k in tc}}
    return out


# ---------------------------------------------------------------- registre en ajout seulement
def _empreinte(prec, rec):
    return hashlib.sha256((prec + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def lire_journal(chemin=None):
    chemin = chemin or JOURNAL
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()] if os.path.exists(chemin) else []


def verifier_journal(chemin=None):
    prec, anom = "", []
    for i, r in enumerate(lire_journal(chemin)):
        e = r.get("empreinte")
        if _empreinte(prec, {k: v for k, v in r.items() if k != "empreinte"}) != e: anom.append(i)
        prec = e or ""
    return anom


def _court(p):
    return {k: p[k] for k in ("match_id", "coup_d_envoi_utc", "marche", "cote", "note")}


def geler(J, maintenant, chemin=None):
    """Une ligne par jour quand ses tickets ou ses pronostics changent, seulement AVANT le premier coup d'envoi du jour. -> nb de lignes."""
    chemin = chemin or JOURNAL; ex = lire_journal(chemin); prec = ex[-1]["empreinte"] if ex else ""
    dernier = {r["jour"]: (r["pronostics"], r["tickets"], r.get("coriaces")) for r in ex}; n = 0
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as fh:
        for j, v in sorted(J.items()):
            vc = v.get("coriaces") or {"pronostics": [], "tickets": {}}
            premier = min(p["coup_d_envoi_utc"] for p in v["pronostics"] + vc["pronostics"])
            if premier <= maintenant: continue
            court = lambda w: ([_court(p) for p in w["pronostics"]], {k: [[_court(p) for p in t] for t in T] for k, T in w["tickets"].items()})
            cc = court(vc) if vc["pronostics"] else None
            contenu = court(v) + ({"pronostics": cc[0], "tickets": cc[1]} if cc else None,)
            if dernier.get(j) == contenu: continue
            rec = {"jour": j, "gele_le": maintenant, "premier_coup_d_envoi": premier, "pronostics": contenu[0], "tickets": contenu[1]}
            if cc: rec["coriaces"] = contenu[2]
            rec["empreinte"] = prec = _empreinte(prec, rec)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); n += 1
    return n


# ---------------------------------------------------------------- bilan réel (versions gelées avant le premier coup d'envoi du jour)
def bilan(chemin=None):
    import p1_page_donnees as PD, filtre_championnat as FC
    S = PD.scores(); fin = {}
    for r in lire_journal(chemin):
        if r["gele_le"] < r["premier_coup_d_envoi"]: fin[r["jour"]] = r
    def res(p):
        s = S.get(p["match_id"])
        s = (tuple(s) if isinstance(s, (list, tuple)) else (s.get("buts_dom"), s.get("buts_ext"))) if s else (None, None)
        return None if s[0] is None else FC.gagne(p["marche"], *s)
    def compte(versions):
        pr = {"paris": 0, "gagnes": 0}; tk = {}; jrs = []
        for j, r in sorted(versions.items()):
            R = [res(p) for p in r["pronostics"]]
            if any(x is None for x in R): continue                  # jour pas encore fini
            jrs.append(j); pr["paris"] += len(R); pr["gagnes"] += sum(bool(x) for x in R)
            for k, T in r["tickets"].items():
                b = tk.setdefault(k, {"tickets": 0, "gagnes": 0, "mise": 0, "retour": 0.0})
                for t in T:
                    ok = all(res(p) for p in t); c = 1.0
                    for p in t: c *= p["cote"]
                    b["tickets"] += 1; b["gagnes"] += ok; b["mise"] += 1; b["retour"] += c if ok else 0
        pr["reussite"] = round(pr["gagnes"] / pr["paris"], 4) if pr["paris"] else None
        for b in tk.values():
            b["reussite"] = round(b["gagnes"] / b["tickets"], 4) if b["tickets"] else None
            b["rendement"] = round(b["retour"] / b["mise"] - 1, 4) if b["mise"] else None; b["retour"] = round(b["retour"], 2)
        return {"jours": len(jrs), "du": min(jrs) if jrs else None, "au": max(jrs) if jrs else None, "pronostics": pr, "tickets": tk}
    out = compte({j: r for j, r in fin.items() if r["pronostics"]})
    out["coriaces"] = compte({j: r["coriaces"] for j, r in fin.items() if r.get("coriaces")})  # tickets des deux marchés coriaces, à part
    return out


def page(maintenant=None, page_verdict=PAGE_VERDICT, chemin=PAGE):
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cfg = config(); d = json.load(open(page_verdict, encoding="utf-8"))
    tous = pronostics(d, cfg, tous=True)
    J = jours([p for p in tous if p["note"] >= cfg["seuil"]], cfg, maintenant, coriaces(tous, cfg)); n = geler(J, maintenant)
    out = {"genere_le": maintenant, "verdict_genere_le": d.get("genere_le"), "seuil": cfg["seuil"], "tailles": cfg["tailles"],
           "coriaces": {k: (cfg.get("coriaces") or {}).get(k) for k in ("marches", "tailles", "etude")},
           "appris_sur": cfg["appris_sur"], "etude": cfg["etude"], "jours": J, "bilan": bilan(), "lignes_gelees": n}
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    json.dump(out, open(chemin, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return out


# ---------------------------------------------------------------- tickets des marchés confirmés (Patrick, 01/01/2027)
def pronostics_filtres(d):
    """Pronostics à venir de la page Pronostics des moteurs dont le marché est retenu par le filtre, les plus fiables d'abord."""
    from moteur_moteurs import filtre as FI
    out = []
    for f in d.get("a_venir") or []:
        if not FI.est_retenu(f): continue
        p, s = f["paris"][0], f["filtre"]
        out.append({"match_id": f["match_id"], "jour": jour_douala(f["coup_d_envoi_utc"]), "coup_d_envoi_utc": f["coup_d_envoi_utc"], "competition": f.get("competition"),
                    "domicile": f.get("domicile"), "exterieur": f.get("exterieur"), "marche": p["marche"], "libelle": p["libelle"], "cote": p["cote"],
                    "source": p.get("source"), "tel_quel": bool(p.get("tel_quel")), "meme_lieu_min": p.get("meme_lieu_min"),
                    "bilan_marche": {k: s[k] for k in ("gagnes", "paris", "reussite")}})
    return sorted([p for p in out if p["jour"]], key=lambda x: (not x["tel_quel"], -(x["meme_lieu_min"] or 0), -(x["bilan_marche"]["reussite"] or 0), x["coup_d_envoi_utc"], x["match_id"]))


def geler_filtres(pronos, cfg, maintenant, chemin=None):
    """Une ligne par jour quand ses tickets changent. Dès que le premier match figé du jour a commencé, ce jour n'est plus refait. -> nb de lignes."""
    chemin = chemin or JOURNAL_FILTRES; ex = lire_journal(chemin); prec = ex[-1]["empreinte"] if ex else ""
    dernier = {r["jour"]: r for r in ex}; n = 0
    J = {}
    for p in pronos:
        if p["coup_d_envoi_utc"] > maintenant: J.setdefault(p["jour"], []).append(p)
    for j, r in dernier.items():                                   # jour à venir dont plus aucun pronostic n'est retenu : ses tickets sont retirés
        if r["pronostics"] and r["premier_coup_d_envoi"] > maintenant: J.setdefault(j, [])
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as fh:
        for j, P in sorted(J.items()):
            d = dernier.get(j)
            if d and d["premier_coup_d_envoi"] <= maintenant: continue
            T = {str(k): tickets(P, k, cfg["meme_championnat_max"]) for k in cfg["tailles"]}
            if d and (d["pronostics"], d["tickets"]) == (P, T): continue
            premier = min((p["coup_d_envoi_utc"] for p in P), default=d["premier_coup_d_envoi"] if d else "")
            rec = {"jour": j, "gele_le": maintenant, "premier_coup_d_envoi": premier, "pronostics": P, "tickets": T}
            rec["empreinte"] = prec = _empreinte(prec, rec)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); n += 1
    return n


def page_filtres(maintenant=None, page_moteurs=PAGE_MOTEURS, chemin=None, journal=None):
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    chemin, journal = chemin or PAGE_FILTRES, journal or JOURNAL_FILTRES
    cfg = config(); d = json.load(open(page_moteurs, encoding="utf-8")); F = d.get("filtre")
    if not F: raise SystemExit("tickets des marchés confirmés : la page Pronostics des moteurs n'a pas encore le filtre")
    n = geler_filtres(pronostics_filtres(d), cfg, maintenant, journal)
    aujourdhui = jour_douala(maintenant)
    J = {r["jour"]: {k: r[k] for k in ("pronostics", "tickets", "gele_le", "premier_coup_d_envoi")} for r in lire_journal(journal) if r["jour"] >= aujourdhui}
    b = bilan(journal); b.pop("coriaces", None)
    out = {"genere_le": maintenant, "moteurs_genere_le": d.get("genere_le"), "tailles": cfg["tailles"], "filtre": {k: F[k] for k in ("paris_min", "reussite_min", "regle")},
           "jours": {j: v for j, v in sorted(J.items()) if v["pronostics"]}, "bilan": b, "lignes_gelees": n}
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    json.dump(out, open(chemin, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "page"
    if cmd == "apprendre":
        c = apprendre(sys.argv[2] if len(sys.argv) > 2 else None)
        json.dump(c, open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("réglages figés :", c["appris_sur"], "seuil", c["seuil"])
    elif cmd == "filtres":
        o = page_filtres(); print(f"tickets des marchés confirmés : {sum(len(v['pronostics']) for v in o['jours'].values())} pronostics sur {len(o['jours'])} jours, {o['lignes_gelees']} lignes gelées")
    elif cmd == "bilan":
        print(json.dumps(bilan(), ensure_ascii=False, indent=1))
    else:
        o = page(); print(f"{sum(len(v['pronostics']) for v in o['jours'].values())} pronostics notés sur {len(o['jours'])} jours, {o['lignes_gelees']} lignes gelées")
