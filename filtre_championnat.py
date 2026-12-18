"""Filtre du championnat pour le marché « moins de 3,5 buts » (Patrick, 14/12/2026), PARTOUT où ce marché est proposé.

Règle : moyenne de buts par match du championnat du match, SAISON EN COURS, matchs joués AVANT le jour du match seulement
(même mesure que l'onglet « +2,5 buts » : verif_pronostic.championnat_total_avant). Moins de `seuil_buts`
(3,0) : le moins de 3,5 est gardé ; `seuil_buts` ou plus : il est écarté. Moins de `matchs_min` matchs joués : non évaluable.
Réglages : config/filtre_championnat.json.

MODE ACTIF depuis le 18/12/2026 (Patrick) : les moins de 3,5 écartés (seuls et combinés) sont RETIRÉS d'Analyse Verdict, tous les onglets
(`retirer_match`, appelé par verif_pronostic.page_donnees ; Best sélection et Robustes de Pat sélection lisent l'onglet Catégories filtré).
Seuil vérifié le 18/12/2026 sur les vrais paris gelés d'Analyse Verdict (docs/FILTRE_CHAMPIONNAT_MOINS_3_5.md). Avant (MODE MESURE) : rien
n'était retiré. Dans les deux modes, la décision est
  - affichée à côté de chaque moins de 3,5 (combinés compris) d'Analyse Verdict (tous les onglets) et de Pat sélection (Robustes) ;
  - gelée AVANT le coup d'envoi dans un registre en ajout seulement (empreintes chaînées) : data/filtre_championnat/journal.jsonl ;
  - comptée à part : data/filtre_championnat/bilan.json (paris gardés contre paris écartés, résultats réels).
Rendre la règle active reste une décision de Patrick.

Étude (Football-Data 2005-2026, 149 639 matchs, 22 championnats) : moins de 3,5 réussi 73,3 % sous 3,0 buts par match, 64,0 % à 3,0
ou plus, écart de 8 à 10 points dans chaque période de 5 ans. La cote BetPawa en tient déjà compte en partie (cote plus haute).

Commandes : python filtre_championnat.py geler | bilan | match <match_id>
"""
import datetime, hashlib, json, os, sys

RACINE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(RACINE, "config", "filtre_championnat.json")
DOSSIER = os.path.join(RACINE, "data", "filtre_championnat")
JOURNAL = os.path.join(DOSSIER, "journal.jsonl")
BILAN = os.path.join(DOSSIER, "bilan.json")
FLUX = os.path.join(RACINE, "data", "archive_test")
PAGE_VERDICT = os.path.join(RACINE, "data", "verif_pronostics", "page_verif.json")
PAGE_PAT = os.path.join(RACINE, "data", "pat_selection", "robustes", "pronostics.json")
SEUL, COMBINE = "seul", "combine"


def config(chemin=None):
    return json.load(open(chemin or CONFIG, encoding="utf-8"))


def type_marche(marche):
    """« seul » (moins de 3,5 buts), « combine » (un combiné qui contient le moins de 3,5) ou None (autre marché)."""
    m = str(marche or "")
    if m in ("total_moins_3.5", "moins35", "over_under_3.5|moins"):
        return SEUL
    if "total_moins_3.5" in m or (m.startswith("dc_total_3.5|") and m.endswith("|moins")):
        return COMBINE
    return None


# ---------------------------------------------------------------- moyenne du championnat (saison en cours, matchs AVANT le match)
# Même mesure que l'onglet « +2,5 buts » d'Analyse Verdict (rien de recopié) : verif_pronostic.totaux_championnats (matchs joués de chaque
# championnat lus dans les historiques des équipes du flux, saison en cours, chaque match compté une fois par l'équipe qui reçoit) et
# verif_pronostic.championnat_total_avant (total de buts et nombre de matchs joués AVANT la date du match).
_CACHE = {}


def charger(flux=FLUX):
    """-> (fiches {match_id: enregistrement}, totaux {championnat: [(date, total de buts)]}), lu une fois par flux."""
    if flux not in _CACHE:
        import archive_donnees_test as ADT, verif_pronostic as VP
        _CACHE[flux] = (ADT.lire_archive(flux, None, None), VP.totaux_championnats(flux))
    return _CACHE[flux]


def evaluer(x, totaux, cfg=None):
    """Décision du filtre pour le match x (fiche du flux) : {moyenne, matchs, seuil, garde (True / False / None = non évaluable), mode, competition}."""
    import verif_pronostic as VP
    cfg = cfg or config()
    buts, n = VP.championnat_total_avant(x, totaux)
    moy = buts / n if n >= cfg["matchs_min"] else None
    return {"moyenne": None if moy is None else round(moy, 2), "matchs": n, "seuil": cfg["seuil_buts"], "matchs_min": cfg["matchs_min"],
            "garde": None if moy is None else moy < cfg["seuil_buts"], "mode": cfg["mode"], "competition": x.get("competition")}


def pour_match(match_id, flux=FLUX, cfg=None):
    A, I = charger(flux)
    x = A.get(match_id)
    return evaluer(x, I, cfg) if x else None


# ---------------------------------------------------------------- MODE ACTIF (Patrick, 18/12/2026) : les moins de 3,5 écartés sont retirés d'Analyse Verdict
def actif(cfg=None):
    return (cfg or config()).get("mode") == "actif"


def retirer_match(fm, info):
    """Retire de la fiche Analyse Verdict d'un match (tous les onglets : Tous, Top 20, Règles, Étude, −3,5 buts, Catégories, donc aussi Best
    sélection et Robustes de Pat sélection qui lisent Catégories) chaque moins de 3,5, seul ou combiné, quand le filtre l'écarte
    (info["garde"] is False). Gardé ou non évaluable : rien ne change. -> [(onglet, pari)] retirés (gardés pour le registre et le bilan)."""
    if not info or info.get("garde") is not False:
        return []
    out = []
    for k, onglet in ONGLETS_VERDICT.items():
        v = fm.get(k)
        if isinstance(v, dict) and isinstance(v.get("pari"), dict):                  # onglets à un seul pari (−3,5 buts, +1,5, +2,5)
            if type_marche(v["pari"].get("marche")):
                out.append((onglet, v["pari"])); fm[k] = None
            continue
        conteneurs = list(v.values()) if k == "paris" and isinstance(v, dict) else [v.get("paris")] if isinstance(v, dict) else [v]
        for L in conteneurs:
            if not isinstance(L, list):
                continue
            garde = [p for p in L if not (isinstance(p, dict) and type_marche(p.get("marche")))]
            out += [(onglet, p) for p in L if isinstance(p, dict) and type_marche(p.get("marche"))]
            L[:] = garde
    return out


# ---------------------------------------------------------------- affichage : chaque moins de 3,5 des pages reçoit la décision
ONGLETS_VERDICT = {"paris": "tous", "categories": "categories", "moins35": "moins35", "etude_paris": "etude", "plus15": "plus15", "plus25": "plus25"}


def _paris(o):
    """Tous les paris (dict avec « marche » et « cote ») contenus dans o, à toute profondeur."""
    if isinstance(o, dict):
        if "marche" in o and "cote" in o:
            yield o
        for v in o.values():
            yield from _paris(v)
    elif isinstance(o, list):
        for v in o:
            yield from _paris(v)


def paris_moins35_verdict(m):
    """[(onglet, pari)] des moins de 3,5 d'un match de la page Analyse Verdict."""
    return [(ONGLETS_VERDICT.get(k, k), p) for k, v in m.items() if k in ONGLETS_VERDICT for p in _paris(v) if type_marche(p.get("marche"))]


def annoter_verdict(d, flux=FLUX, cfg=None):
    """Page Analyse Verdict : décision du filtre sur chaque moins de 3,5 (tous onglets) et sur le match ; résumé et bilan pour la page. -> nb de matchs annotés."""
    cfg = cfg or config(); n = 0
    for m in d.get("matchs") or []:
        L = paris_moins35_verdict(m)
        if not L:
            continue
        info = pour_match(m.get("match_id"), flux, cfg)
        if info is None:
            continue
        m["filtre_championnat"] = info; n += 1
        for _, p in L:
            p["filtre_championnat"] = info
    d["filtre_championnat"] = resume(cfg)
    return n


def annoter_pat(out, flux=FLUX, cfg=None):
    """Page de Pat sélection : décision du filtre sur chaque moins de 3,5. -> nb de paris annotés."""
    cfg = cfg or config(); n = 0
    for cle in ("a_venir", "en_cours", "reglees"):
        for f in out.get(cle) or []:
            for p in f.get("paris") or []:
                if type_marche(p.get("marche")):
                    info = pour_match(f.get("match_id"), flux, cfg)
                    if info is not None:
                        p["filtre_championnat"] = info; n += 1
    out["filtre_championnat"] = resume(cfg)
    return n


def resume(cfg=None):
    """Règle et bilan réel (dernier bilan écrit) pour les pages."""
    cfg = cfg or config()
    try:
        b = json.load(open(BILAN, encoding="utf-8"))
    except (OSError, ValueError):
        b = None
    return {"mode": cfg["mode"], "seuil": cfg["seuil_buts"], "matchs_min": cfg["matchs_min"], "bilan": b}


# ---------------------------------------------------------------- registre gelé avant le coup d'envoi
def _empreinte(prec, rec):
    return hashlib.sha256((prec + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def lire_journal(chemin=None):
    chemin = chemin or JOURNAL
    if not os.path.exists(chemin):
        return []
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]


def verifier_journal(chemin=None):
    """Lignes modifiées, supprimées ou insérées après coup ; [] si le registre est intact."""
    prec, anom = "", []
    for i, r in enumerate(lire_journal(chemin)):
        e = r.get("empreinte"); rec = {k: v for k, v in r.items() if k != "empreinte"}
        if _empreinte(prec, rec) != e:
            anom.append(i)
        prec = e or ""
    return anom


def candidats(page_verdict=None, page_pat=None):
    """{match_id: {coup_d_envoi_utc, date, paris: {(page, marché): {page, marche, cote, onglets}}}} : tous les moins de 3,5 proposés par les pages."""
    C = {}

    def ajouter(mid, ko, date, page, onglet, p):
        c = C.setdefault(mid, {"coup_d_envoi_utc": ko, "date": date, "paris": {}})
        q = c["paris"].setdefault((page, p["marche"]), {"page": page, "marche": p["marche"], "cote": p.get("cote"), "onglets": []})
        if onglet not in q["onglets"]:
            q["onglets"].append(onglet)
    for m in (page_verdict or {}).get("matchs") or []:
        if m.get("statut") != "a_venir":
            continue
        for onglet, p in paris_moins35_verdict(m):
            ajouter(m["match_id"], m.get("coup_d_envoi_utc"), m.get("date"), "verdict", onglet, p)
    for r in (page_verdict or {}).get("filtre_championnat_retires") or []:      # mode actif : les écartés retirés de la page restent comptés
        if r.get("statut") == "a_venir":
            ajouter(r["match_id"], r.get("coup_d_envoi_utc"), r.get("date"), "verdict", r["onglet"], r["pari"])
    for cle in ("a_venir",):
        for f in (page_pat or {}).get(cle) or []:
            for p in f.get("paris") or []:
                if type_marche(p.get("marche")):
                    ajouter(f["match_id"], f.get("coup_d_envoi_utc"), f.get("jour") or f.get("date"), "pat", "robustes", p)
    return C


def geler(maintenant, page_verdict=None, page_pat=None, chemin=None, flux=FLUX, cfg=None):
    """Ajoute au registre la décision du filtre pour chaque match à venir qui a un moins de 3,5 sur une page, seulement AVANT le coup d'envoi
    (heure connue) et seulement si la décision, la moyenne ou les paris ont changé. maintenant : « AAAA-MM-JJTHH:MM:SSZ ». -> nb de lignes ajoutées."""
    cfg = cfg or config(); chemin = chemin or JOURNAL
    A, _ = charger(flux)
    ex = lire_journal(chemin); prec = ex[-1]["empreinte"] if ex else ""
    dernier = {r["match_id"]: _cle(r) for r in ex}; n = 0
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as fh:
        for mid, c in sorted(candidats(page_verdict, page_pat).items(), key=lambda kv: (kv[1]["coup_d_envoi_utc"] or "", kv[0])):
            ko = c["coup_d_envoi_utc"] or (A.get(mid) or {}).get("coup_d_envoi_utc")
            if not ko or not ko > maintenant:              # sans heure de coup d'envoi ou match commencé : jamais de gel
                continue
            info = pour_match(mid, flux, cfg)
            if info is None:
                continue
            rec = {"match_id": mid, "date": c["date"], "coup_d_envoi_utc": ko, "gele_le": maintenant, **info,
                   "paris": sorted(c["paris"].values(), key=lambda q: (q["page"], q["marche"]))}
            if dernier.get(mid) == _cle(rec):
                continue
            prec = _empreinte(prec, rec); fh.write(json.dumps({**rec, "empreinte": prec}, ensure_ascii=False, separators=(",", ":")) + "\n"); n += 1
            dernier[mid] = _cle(rec)
    return n


def _cle(r):
    return json.dumps([r.get("moyenne"), r.get("matchs"), r.get("garde"), r.get("seuil"), [(q["page"], q["marche"], q["cote"], q["onglets"]) for q in r.get("paris") or []]])


# ---------------------------------------------------------------- bilan réel (paris gelés avant le coup d'envoi, matchs terminés)
def gagne(marche, h, a):
    import verif_pronostic as VP
    if marche in ("moins35", "over_under_3.5|moins"):
        return h + a <= 3
    if marche in VP.IDX:
        return bool(VP.TABLE[min(h, VP.CAP), min(a, VP.CAP), VP.IDX[marche]])
    return None


def bilan(chemin=None, flux=FLUX):
    """Réussite réelle des moins de 3,5 gardés et écartés par le filtre : dernier gel avant le coup d'envoi de chaque match, matchs terminés.
    Groupes : page (verdict, pat, page/onglet comme « verdict/categories », toutes = chaque match et marché compté une fois)
    x type (seul, combiné) x décision (garde, ecarte, non_evaluable)."""
    anom = verifier_journal(chemin)
    if anom:
        raise RuntimeError(f"registre du filtre championnat non intact : lignes {anom[:3]}")
    import p1_page_donnees as PD
    S = PD.scores(flux); etat = {}
    for r in lire_journal(chemin):
        if r["gele_le"] < r["coup_d_envoi_utc"]:
            etat[r["match_id"]] = r
    G, vus, jours = {}, set(), set()
    for mid, r in etat.items():
        sc = S.get(mid)
        if sc is None:
            continue
        dec = "non_evaluable" if r["garde"] is None else "garde" if r["garde"] else "ecarte"
        for q in r["paris"]:
            ok = gagne(q["marche"], sc["buts_dom"], sc["buts_ext"])
            if ok is None:
                continue
            t = type_marche(q["marche"]); jours.add(r["date"])
            canon = "total_moins_3.5" if t == SEUL else q["marche"]
            pages = [q["page"]] + [f"{q['page']}/{o}" for o in q.get("onglets") or []] + (["toutes"] if (mid, canon) not in vus else [])
            vus.add((mid, canon))
            for pg in pages:
                g = G.setdefault(pg, {}).setdefault(t, {}).setdefault(dec, {"paris": 0, "reussis": 0, "gain": 0.0, "cotes": 0.0})
                g["paris"] += 1; g["reussis"] += ok; g["cotes"] += q["cote"] or 0; g["gain"] += ((q["cote"] or 1) - 1) if ok else -1.0
    for pg in G.values():
        for t in pg.values():
            for g in t.values():
                g["taux"] = round(g["reussis"] / g["paris"], 4); g["rapport"] = round(g["gain"] / g["paris"], 4); g["cote_moyenne"] = round(g["cotes"] / g["paris"], 3)
                del g["gain"], g["cotes"]
    return {"description": "Moins de 3,5 buts gardés ou écartés par le filtre du championnat (mode mesure) : paris gelés avant le coup d'envoi, matchs terminés.",
            "du": min(jours) if jours else None, "au": max(jours) if jours else None, "groupes": G}


def ecrire_bilan(chemin=None, flux=FLUX, sortie=None):
    b = bilan(chemin, flux)
    os.makedirs(DOSSIER, exist_ok=True)
    json.dump(b, open(sortie or BILAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    return b


def pipeline(page_verdict=None, maintenant=None):
    """Gel des décisions (pages Analyse Verdict et Pat sélection) puis bilan. page_verdict : données de la page déjà en mémoire (sinon lues sur disque)."""
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lire = lambda f: json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
    n = geler(maintenant, page_verdict if page_verdict is not None else lire(PAGE_VERDICT), lire(PAGE_PAT))
    b = ecrire_bilan()
    return {"lignes_gelees": n, "matchs_regles": sum(g["paris"] for t in (b["groupes"].get("toutes") or {}).values() for g in t.values())}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "geler":
        print(json.dumps(pipeline(), ensure_ascii=False))
    elif cmd == "bilan":
        print(json.dumps(ecrire_bilan(), ensure_ascii=False, indent=1))
    elif cmd == "match":
        print(json.dumps(pour_match(sys.argv[2]), ensure_ascii=False))
    else:
        print(__doc__)
