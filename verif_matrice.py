"""Matrice de l'onglet « Best sélection » d'Analyse Verdict (Patrick, 04/12/2026). L'onglet Catégories reste intact : la matrice ne fait que
classer, pour Best sélection, les marchés que Catégories retient.

Pour chaque marché de l'onglet Catégories, la matrice mesure sur les RÉSULTATS RÉELS (paris gelés avant le coup d'envoi, matchs terminés)
quels critères séparent les pronostics gagnés des perdus, puis note chaque nouveau candidat avec ces critères. Elle est recalculée à chaque
génération de la page (data/verif_pronostics/matrice_categories.json, pour lecture seulement). DEPUIS LE 05/12/2026 (Patrick), Best sélection
n'utilise plus cette matrice recalculée mais la matrice FIGÉE config/matrice_best_figee.json (matrice_figee) : les notes ne changent plus
automatiquement ; une nouvelle matrice figée (figer) est une décision de Patrick. Rien n'est appris sur l'archive.

- Critères : taux du match, réussite du domicile et de l'extérieur, nombre de matchs observés, cote, distance à la borne de l'intervalle,
  verdict, lecture du xG, valeurs de la fiche (hM, hC, aM, aC, EH, EA, ET, SM, SC, dE), niveau de buts du championnat (mu) et le championnat lui-même.
- Poids d'un critère dans un marché = sa corrélation avec la réussite réelle de ce marché (signe compris).
- Note d'un candidat = réussite réelle du marché + moyenne des écarts prévus par chaque critère (pondérée par la force du critère, valeur bornée à 2 écarts-types)
  + effet du championnat (réussite réelle dans ce championnat, rapprochée de celle du marché tant que le championnat a peu de paris).
- Marchés « fixes » (config) : gardés tels quels, aucune note de matrice (plus de 1,5, Patrick 04/12/2026).
- Marchés exclus (config) : écartés de Best sélection tant que leur réussite réelle DEPUIS L'EXCLUSION ne dépasse pas le taux indiqué ; ils restent
  dans l'onglet Catégories (donc gelés et mesurés) et sont réactivés automatiquement.
Configuration : config/matrice_categories.json. Doc : docs/MATRICE_CATEGORIES.md.
"""
import json, math, os, glob, gzip

RACINE = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(RACINE, "data", "verif_pronostics")
CRITERES = os.path.join(DOSSIER, "categories_criteres.jsonl")
MATRICE = os.path.join(DOSSIER, "matrice_categories.json")
CONFIG = os.path.join(RACINE, "config", "matrice_categories.json")
FIGEE = os.path.join(RACINE, "config", "matrice_best_figee.json")   # matrice FIGÉE utilisée par Best sélection (Patrick, 05/12/2026)
SELECTIONS = ("categories",)
FICHE = ("hM", "hC", "aM", "aC", "EH", "EA", "ET", "SM", "SC", "dE", "mu")
NUMERIQUES = ("taux", "tdom", "text", "n", "cote", "dist", "verdict", "xg") + FICHE
Z_MAX = 2.0
LIBELLES = {"taux": "taux du match", "tdom": "réussite du domicile", "text": "réussite de l'extérieur", "n": "matchs observés", "cote": "cote",
            "dist": "distance à la borne", "verdict": "verdict", "xg": "lecture du xG", "hM": "buts marqués du domicile chez lui",
            "hC": "buts encaissés du domicile chez lui", "aM": "buts marqués de l'extérieur dehors", "aC": "buts encaissés de l'extérieur dehors",
            "EH": "xG attendu du domicile", "EA": "xG attendu de l'extérieur", "ET": "xG attendu du match", "SM": "buts marqués cumulés",
            "SC": "buts encaissés cumulés", "dE": "écart de xG", "mu": "niveau de buts du championnat"}


def config(chemin=CONFIG):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def _verdict(v):
    return {"TIENT": 1.0, "TIENT AVEC RÉSERVE": 0.5, "NE TIENT PAS": 0.0}.get(v)


def _xg(t):
    t = (t or "").lower()
    return 1.0 if "confirme" in t else 0.0 if "contredit" in t else 0.5 if t else None


def criteres(m, p):
    """Critères d'un pari de l'onglet Catégories (p) dans la fiche du match (m), tels que la page les connaît avant le coup d'envoi."""
    C, me = p.get("categorie") or {}, (m.get("categories") or {}).get("mesures") or {}
    dist = []
    for c in C.get("conditions") or []:
        v = c.get("valeur")
        if v is None: continue
        dist += [abs(v - b) / max(abs(b), 0.1) for b in (c.get("bas"), c.get("haut")) if b is not None]
    (kd, nd), (ke, ne) = p.get("reussite_dom") or (0, 0), p.get("reussite_ext") or (0, 0)
    out = {"taux": p.get("taux"), "tdom": kd / nd if nd else None, "text": ke / ne if ne else None, "n": (nd + ne) or None, "cote": p.get("cote"),
           "dist": min(dist) if dist else None, "verdict": _verdict(p.get("verdict")), "xg": _xg(p.get("lecture_xg"))}
    out.update({k: me.get(k) for k in FICHE if isinstance(me.get(k), (int, float)) and math.isfinite(me.get(k))})
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items() if v is not None}


def _lire(chemin):
    if not os.path.exists(chemin): return []
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def enregistrer(d, maintenant, chemin=CRITERES):
    """Ajoute (sans jamais réécrire) les critères de chaque pari Catégories des matchs À VENIR, seulement quand ils changent. -> lignes ajoutées."""
    dernier = {}
    for r in _lire(chemin): dernier[(r["match_id"], r["marche"])] = json.dumps(r["criteres"], sort_keys=True)
    n = 0
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as f:
        for m in d.get("matchs") or []:
            if m.get("statut") != "a_venir" or not m.get("coup_d_envoi_utc") or not m["coup_d_envoi_utc"] > maintenant: continue
            cat = m.get("categories") or {}
            for p in cat.get("paris") or []:
                c = criteres(m, p); k = (m["match_id"], p["marche"])
                if dernier.get(k) == json.dumps(c, sort_keys=True): continue
                f.write(json.dumps({"match_id": m["match_id"], "marche": p["marche"], "competition": m.get("competition"), "coup_d_envoi_utc": m["coup_d_envoi_utc"],
                                    "enregistre_le": maintenant, "criteres": c}, ensure_ascii=False, separators=(",", ":")) + "\n")
                dernier[k] = json.dumps(c, sort_keys=True); n += 1
    return n


def lignes(journal=None, chemin=CRITERES, flux=None):
    """Paris de l'onglet Catégories réellement gelés avant le coup d'envoi, matchs terminés, avec leur résultat et leurs critères.
    Cote, verdict et taux viennent du journal gelé ; les autres critères du fichier des critères (dernier état avant le coup d'envoi)."""
    import verif_pronostic as V, p1_page_donnees as pd
    journal = journal or V.JOURNAL_SELECTIONS; flux = flux or V.FLUX
    S = pd.scores(flux); etat = {}
    for r in V.lire_journal(journal):
        if r["selection"] in SELECTIONS: etat[(r["match_id"], r["selection"])] = r
    crit = {}
    for r in _lire(chemin):
        if r.get("coup_d_envoi_utc") and r["enregistre_le"] >= r["coup_d_envoi_utc"]: continue
        crit[(r["match_id"], r["marche"])] = r
    out = []
    for (mid, sel), r in etat.items():
        sc = S.get(mid)
        if sc is None: continue
        for p in r["paris"]:
            c = crit.get((mid, p["marche"])) or {}
            x = dict(c.get("criteres") or {})
            x.update({"cote": p["cote"], "taux": p.get("taux"), "verdict": _verdict(p.get("verdict"))})
            out.append({"match_id": mid, "date": r["date"], "marche": p["marche"], "competition": c.get("competition"), "selection": sel,
                        "gagne": bool(V.TABLE[min(sc["buts_dom"], V.CAP), min(sc["buts_ext"], V.CAP), V.IDX[p["marche"]]]),
                        "criteres": {k: v for k, v in x.items() if v is not None}})
    return out


def _stats(v):
    n = len(v); m = sum(v) / n
    return m, math.sqrt(sum((a - m) ** 2 for a in v) / n)


def _corr(x, y):
    mx, sx = _stats(x); my, sy = _stats(y)
    if not sx or not sy: return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (len(x) * sx * sy)


def calculer(L, cfg=None):
    """Matrice marché × critère sur les résultats réels L (lignes()). -> dict écrit dans matrice_categories.json et dans la page."""
    cfg = cfg or config(); K = cfg["lissage_championnat"]
    tous = [r["gagne"] for r in L]; p_tous = sum(tous) / len(tous) if tous else None
    champ = {}
    for r in L:
        c = champ.setdefault(r.get("competition") or "?", [0, 0]); c[0] += r["gagne"]; c[1] += 1
    champ_eff = {k: ((s + K * p_tous) / (n + K) - p_tous) for k, (s, n) in champ.items()} if p_tous is not None else {}
    marches = {}
    for mk in sorted({r["marche"] for r in L} | set(cfg["fixes"]) | set(cfg["exclusions"])):
        R = [r for r in L if r["marche"] == mk]; s = sum(r["gagne"] for r in R); n = len(R)
        M = {"paris": n, "reussis": s, "taux": round(s / n, 4) if n else None, "statut": "actif", "criteres": {}, "championnats": {}}
        if mk in cfg["fixes"]: M["statut"] = "fixe"
        ex = cfg["exclusions"].get(mk)
        if ex is not None:                       # seuls les résultats obtenus depuis l'exclusion peuvent réactiver le marché
            Rx = [r for r in R if r.get("date", "") >= ex["depuis"]]; sx_ = sum(r["gagne"] for r in Rx)
            M["depuis_exclusion"] = {"depuis": ex["depuis"], "paris": len(Rx), "reussis": sx_}
            if not Rx or sx_ / len(Rx) <= ex["reactiver_si_taux_superieur_a"]: M["statut"] = "exclu"
        if n and M["statut"] == "actif":
            y = [1.0 if r["gagne"] else 0.0 for r in R]; _, sy = _stats(y)
            for k in NUMERIQUES:
                P = [(r["criteres"][k], yy) for r, yy in zip(R, y) if k in r["criteres"]]
                if len(P) < 2: continue
                c = _corr([a for a, _ in P], [b for _, b in P])
                if c is None: continue
                mx, sx = _stats([a for a, _ in P])
                M["criteres"][k] = {"corr": round(c, 4), "moyenne": round(mx, 4), "ecart": round(sx, 4), "ecart_reussite": round(sy, 4),
                                    "moyenne_gagnes": round(sum(a for a, b in P if b) / max(1, sum(b for _, b in P)), 4),
                                    "moyenne_perdus": round(sum(a for a, b in P if not b) / max(1, sum(1 - b for _, b in P)), 4)}
            for comp in {r.get("competition") or "?" for r in R}:
                Rc = [r for r in R if (r.get("competition") or "?") == comp]; sc_, nc = sum(r["gagne"] for r in Rc), len(Rc)
                prior = min(1.0, max(0.0, s / n + champ_eff.get(comp, 0.0)))
                M["championnats"][comp] = {"paris": nc, "reussis": sc_, "effet": round((sc_ + K * prior) / (nc + K) - s / n, 4)}
        marches[mk] = M
    return {"paris": len(L), "reussis": sum(tous), "marches": marches,
            "championnats": {k: {"paris": n, "reussis": s, "effet": round(champ_eff[k], 4)} for k, (s, n) in sorted(champ.items())}}


def noter(marche, competition, crit, matrice):
    """Note d'un candidat (réussite attendue d'après les résultats réels) et les critères qui pèsent le plus. None si le marché est fixe, exclu ou sans résultat."""
    M = (matrice.get("marches") or {}).get(marche)
    if not M or M["statut"] != "actif" or not M["paris"]: return None
    poids = ajust = 0.0; detail = []
    for k, w in M["criteres"].items():
        if k not in crit or not w["ecart"]: continue
        z = max(-Z_MAX, min(Z_MAX, (crit[k] - w["moyenne"]) / w["ecart"])); d = w["corr"] * w["ecart_reussite"] * z      # valeur extrême : effet borné à Z_MAX écarts-types
        ajust += abs(w["corr"]) * d; poids += abs(w["corr"]); detail.append((abs(w["corr"]), k, d))
    ajust = ajust / poids if poids else 0.0
    comp = M["championnats"].get(competition or "?")
    eff = comp["effet"] if comp else (matrice.get("championnats") or {}).get(competition or "?", {}).get("effet", 0.0)
    score = M["taux"] + ajust + eff
    detail.sort(reverse=True)
    return {"note": round(min(0.99, max(0.01, score)), 4), "score": round(score, 4), "base": M["taux"], "criteres": round(ajust, 4), "championnat": round(eff, 4),
            "principaux": [{"critere": k, "libelle": LIBELLES[k], "effet": round(dd, 4)} for _, k, dd in detail[:3]]}


def appliquer(d, matrice):
    """Attache à chaque pari de l'onglet Catégories sa note de matrice, lue seulement par Best sélection. L'onglet Catégories n'est pas modifié :
    aucun pari retiré, rien d'affiché ; un marché exclu porte seulement {"exclu": True} et Best sélection l'écarte."""
    for m in d.get("matchs") or []:
        for p in (m.get("categories") or {}).get("paris") or []:
            M = (matrice.get("marches") or {}).get(p["marche"]) or {}
            if M.get("statut") == "exclu": p["matrice"] = {"exclu": True}
            elif M.get("statut") == "fixe": p["matrice"] = {"fixe": True}
            else:
                nt = noter(p["marche"], m.get("competition"), criteres(m, p), matrice)
                if nt: p["matrice"] = nt
    d["matrice_categories"] = resume(matrice)
    return d


def resume(matrice):
    """Ce que la page affiche : par marché, réussite réelle, statut et les 3 critères les plus liés à la réussite."""
    out = {}
    for mk, M in (matrice.get("marches") or {}).items():
        top = sorted(M["criteres"].items(), key=lambda kv: -abs(kv[1]["corr"]))[:3]
        out[mk] = {"paris": M["paris"], "reussis": M["reussis"], "taux": M["taux"], "statut": M["statut"],
                   "criteres": [{"critere": k, "libelle": LIBELLES[k], "corr": w["corr"], "moyenne_gagnes": w["moyenne_gagnes"], "moyenne_perdus": w["moyenne_perdus"]} for k, w in top]}
    return out


def matrice_figee(chemin=FIGEE):
    """Matrice FIGÉE de Best sélection (Patrick, 05/12/2026) : plus aucun recalcul automatique des notes ; calculée une fois sur les paris
    Catégories gelés du 25/11 au 03/12 (les normes des combinés ont été trouvées avec ces notes). Toute nouvelle matrice est une décision de Patrick."""
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)["matrice"]


def figer(fin, chemin=FIGEE, fige_le=None, **kw):
    """Écrit la matrice figée calculée sur les résultats réels jusqu'au jour `fin` inclus (à lancer seulement sur décision de Patrick)."""
    import datetime
    L = [r for r in lignes(**kw) if r["date"] <= fin]
    m = calculer(L)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump({"fige_le": fige_le or datetime.date.today().isoformat(), "resultats_jusqu_au": fin, "matrice": m}, f, ensure_ascii=False, indent=1)
    return m


def recalculer(ecrire=True, **kw):
    """Recalcule la matrice sur tous les résultats réels disponibles et l'écrit (data/verif_pronostics/matrice_categories.json)."""
    m = calculer(lignes(**kw))
    if ecrire:
        with open(MATRICE, "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False, indent=1)
    return m


def amorcer(page=None, flux=None, journal=None, chemin=CRITERES):
    """Amorçage unique (04/12/2026) : critères des paris déjà gelés, relus dans la page (fiches calculées avec les seuls matchs précédents) ;
    pour ceux que la page n'a plus, seulement le championnat (relu dans le flux). Écrit avec enregistre_le = gele_le du journal."""
    import verif_pronostic as V
    page = page or V.PAGE; flux = flux or V.FLUX; journal = journal or V.JOURNAL_SELECTIONS
    etat = {}
    for r in V.lire_journal(journal):
        if r["selection"] in SELECTIONS: etat[(r["match_id"], r["selection"])] = r
    with open(page, encoding="utf-8") as f: P = {m["match_id"]: m for m in json.load(f)["matchs"]}
    comp = {}
    for fz in sorted(glob.glob(os.path.join(flux, "*.json.gz"))):
        for mid, x in json.load(gzip.open(fz)).items():
            if any(k[0] == mid for k in etat): comp[mid] = x.get("competition")
    deja = {(r["match_id"], r["marche"]) for r in _lire(chemin)}; n = 0
    with open(chemin, "a", encoding="utf-8") as f:
        for (mid, sel), r in sorted(etat.items()):
            m = P.get(mid); pp = {p["marche"]: p for p in ((m or {}).get("categories") or {}).get("paris") or []}
            for g in r["paris"]:
                if (mid, g["marche"]) in deja: continue
                c = criteres(m, pp[g["marche"]]) if g["marche"] in pp else {}
                f.write(json.dumps({"match_id": mid, "marche": g["marche"], "competition": (m or {}).get("competition") or comp.get(mid), "coup_d_envoi_utc": r["coup_d_envoi_utc"],
                                    "enregistre_le": r["gele_le"], "amorcage": True, "criteres": c}, ensure_ascii=False, separators=(",", ":")) + "\n")
                deja.add((mid, g["marche"])); n += 1
    return n


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "amorcer": print(json.dumps({"lignes_ajoutees": amorcer()}, ensure_ascii=False))
    m = recalculer()
    for mk, M in sorted(resume(m).items(), key=lambda kv: -kv[1]["paris"]):
        print(f"{mk:22} {M['statut']:6} {M['reussis']}/{M['paris']}  " + " | ".join(f"{c['libelle']} {c['corr']:+.2f}" for c in M["criteres"]))
