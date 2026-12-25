"""Contre-expertise des pronostics d'ARCHETYPE par Gemini (demande de Patrick, 25/12/2026).

ARCHETYPE produit le pronostic ; Gemini cherche et rapporte les preuves ; `decider` applique toujours la même règle aux mêmes
preuves (CONFIRMER, AMÉLIORER, REFUSER) : une décision ne dépend plus de l'humeur d'une réponse. L'avis brut de Gemini est gardé à part.
Ce module écrit le dossier du match (chiffres d'ARCHETYPE seulement, aucun calcul de pari nouveau), lit l'audit de Gemini,
repère ses erreurs de chiffres et ses contradictions, et mesure les pronostics initiaux et finaux sur les matchs terminés.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from pathlib import Path

DECISIONS = {"CONFIRMER": "RETENU", "AMÉLIORER": "NON RETENU", "REFUSER": "NON RETENU"}
POINTS = ("STATISTIQUES", "DOMICILE ET EXTÉRIEUR", "CONFRONTATIONS", "ABSENCES", "ACTUALITÉ", "COTE")
AVIS = ("SOUTIENT", "CONTREDIT", "NEUTRE", "INTROUVABLE")
REGLE_STABLE = 11                                          # première méthode à règle unique ; les essais antérieurs sont comptés à part
EXTERNES = ("CONFRONTATIONS", "ABSENCES", "ACTUALITÉ")      # ce que la recherche apporte ; les statistiques sont déjà dans le pronostic initial
MATCHS_MIN = 4                                             # règle d'ARCHETYPE : moins de 4 matchs = rien à conclure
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


def bilans_marches(selections: Path, archives: Path, catalogue: dict) -> dict:
    """Vrais résultats, marché par marché, des pronostics Catégories gelés avant le coup d'envoi (dernier gel de chaque match)."""
    choix, scores = {}, {}
    for l in selections.open(encoding="utf-8"):
        r = json.loads(l)
        if r.get("selection") == "categories" and r["gele_le"] < r["coup_d_envoi_utc"]:
            choix[r["match_id"]] = r["paris"]
    for g in sorted(archives.glob("*.json.gz")):
        with gzip.open(g, "rt", encoding="utf-8") as j:
            for i, m in json.load(j).items():
                b = m.get("score") or {}
                if i in choix and isinstance(b, dict) and None not in (b.get("buts_dom"), b.get("buts_ext")):
                    scores[i] = (b["buts_dom"], b["buts_ext"])
    R = {}
    for i, s in scores.items():
        for p in choix[i]:
            if p["marche"] in catalogue:
                t = R.setdefault(p["marche"], [0, 0])
                t[0] += bool(catalogue[p["marche"]](*s))
                t[1] += 1
    return {k: {"reussis": g, "paris": n, "taux": round(g / n, 4)} for k, (g, n) in R.items()}


def nettement_meilleur(autre: dict, initial: dict) -> bool:
    """Le bilan réel de l'autre marché dépasse celui du marché initial au-delà de sa propre marge d'erreur : 8 sur 9 ne prouve rien."""
    if not autre.get("paris") or not initial.get("paris"):
        return False
    t = autre["taux"]
    return t - 2 * (max(t * (1 - t), 1 / autre["paris"]) / autre["paris"]) ** 0.5 > initial["taux"]      # deux écarts types : certitude usuelle de 95 %


def dossier(m: dict, pari: dict, classement: dict, passages: dict | None, genere_le: str | None, bilan_marche: dict | None = None) -> str:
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
        L.append(f"Le pari serait passé {passages['dom'][0]}/{passages['dom'][1]} chez {m['domicile']} à domicile, {passages['ext'][0]}/{passages['ext'][1]} chez {m['exterieur']} à l'extérieur, soit {100 * passages['taux']:.1f} % (fréquence passée, pas une probabilité garantie)")
    if cat.get("vus"):
        L.append(f"Matchs semblables de la saison (onglet Catégories) : passé {cat['vus'][0]} fois sur {cat['vus'][1]}, soit {100 * cat['taux_vu']:.1f} %")
    if bilan_marche:
        L.append(f"Bilan réel de ce marché dans l'onglet Catégories (pronostics gelés avant match) : {bilan_marche['reussis']} gagnés sur {bilan_marche['paris']}")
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
    paires = re.findall(r"\b(\d{1,2})/(\d{1,2})\b", dossier_ + " " + autres) + re.findall(r"(\d+) (?:gagnés|fois) sur (\d+)", dossier_)
    for N, v, n, d in re.findall(r"(\d+) matchs : (\d+) victoires, (\d+) nuls, (\d+) défaites", dossier_):
        v, n, d = int(v), int(n), int(d)
        paires += [(x, N) for x in (v, n, d, v + n, n + d, v + d)]
    couples = re.findall(r"\b(\d{1,2})/(\d{1,2})\b[^/]{0,60}?\b(\d{1,2})/(\d{1,2})\b", autres)
    paires += [(int(a) + int(c), int(b) + int(e)) for a, b, c, e in couples]                       # total des deux équipes
    paires += [(int(b) - int(a), b) for a, b in paires if int(b) >= int(a)]                         # le contraire : « n'a pas marqué 1/10 »
    vrais = {f"{a}/{b}" for a, b in paires}
    return sorted({x for x in re.findall(r"(?<![\d/])\d{1,2}/\d{1,2}(?![\d/])", texte or "") if x not in vrais})


def scores_confrontations(texte: str, x: dict, avant: str) -> list[tuple[str, int, int]]:
    """Confrontations trouvées sur Google : date, buts de l'équipe qui reçoit aujourd'hui, buts de l'autre. Une ligne ambiguë est ignorée."""
    mots = lambda t: [w[:4].lower() for w in re.findall(r"\w{4,}", t or "")]
    communs = set(mots(x["domicile"])) & set(mots(x["exterieur"]))
    D, E = [w for w in mots(x["domicile"]) if w not in communs], [w for w in mots(x["exterieur"]) if w not in communs]
    R = {}
    for l in (texte or "").splitlines():
        for bout in re.split(r"\s;\s|;(?=\s*\d{2}/)", l):
            d = re.search(r"(\d{4})-(\d{2})-(\d{2})|(\d{2})/(\d{2})/(\d{4})", bout)
            if not d:
                continue
            jour = "-".join(d.groups()[:3]) if d.group(1) else f"{d.group(6)}-{d.group(5)}-{d.group(4)}"
            reste = (bout[:d.start()] + " " + bout[d.end():]).lower()
            sc = re.findall(r"(?<![\d/.-])(\d{1,2})\s?[-–:]\s?(\d{1,2})(?![\d/-])", reste)
            pd, pe = (min([reste.find(w) for w in W if w in reste] or [-1]) for W in (D, E))
            if len(sc) != 1 or jour >= avant[:10] or pd == pe or (pd < 0 and pe < 0):
                continue
            a, b = map(int, sc[0])
            recoit = pe < 0 or 0 <= pd < pe          # l'équipe citée en premier est celle qui recevait
            R.setdefault(jour, (jour, a, b) if recoit else (jour, b, a))
    return sorted(R.values(), reverse=True)[:5]


def point_confrontations(H: list[tuple], marche: str, catalogue: dict) -> dict:
    g = catalogue.get(marche)
    n, k = len(H), sum(bool(g(a, b)) for _, a, b in H) if g else 0
    avis = "INTROUVABLE" if not n or not g else "NEUTRE" if n < MATCHS_MIN or 2 * k == n else "SOUTIENT" if 2 * k > n else "CONTREDIT"
    return {"point": "CONFRONTATIONS", "avis": avis, "preuve": f"Pari passé {k} fois sur {n} confrontations trouvées" + (f", moins de {MATCHS_MIN} : rien à conclure" if 0 < n < MATCHS_MIN else "") if n else "Aucune confrontation datée avec son score"}


def point_absences(joueurs: list[dict]) -> dict:
    """Seuls comptent les titulaires, absents confirmés, avec des statistiques, dont le nom a été retrouvé dans une source ouverte par Python."""
    U = [j for j in joueurs if "TITULAIRE" in (j.get("statut") or "").upper() and "CONFIRM" in (j.get("confirmation") or "").upper() and j.get("verifie") and re.search(r"\d", j.get("stats") or "")]
    pour, contre = [j["joueur"] for j in U if j["impact_pari"] == "FAVORABLE"], [j["joueur"] for j in U if j["impact_pari"] == "DÉFAVORABLE"]
    avis = "INTROUVABLE" if not joueurs else "SOUTIENT" if len(pour) > len(contre) else "CONTREDIT" if len(contre) > len(pour) else "NEUTRE"
    t = "Aucun absent important trouvé" if not joueurs else f"{len(U)} titulaires absents confirmés et vérifiés" + (f" ; favorables au pari : {', '.join(pour)}" if pour else "") + (f" ; défavorables : {', '.join(contre)}" if contre else "")
    return {"point": "ABSENCES", "avis": avis, "preuve": t}


def noms_verifies(noms: list[str], pages: dict[str, str]) -> set[str]:
    """Un nom est vérifié si son dernier mot figure en toutes lettres dans une page source réellement ouverte."""
    import unicodedata
    plat = lambda t: "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    T = [plat(t) for t in pages.values()]
    R = set()
    for n in noms:
        w = re.findall(r"[\w'’-]{3,}", plat(re.sub(r"\(.*?\)", "", n)))
        if w and any(re.search(rf"(?<!\w){re.escape(w[-1])}(?!\w)", t) for t in T):
            R.add(n)
    return R


def comparer(m: dict, initial: str, autre: str, catalogue: dict) -> dict | None:
    """Les deux marchés sur les MÊMES matchs réels des deux équipes : combien de fois l'un passe quand l'autre rate."""
    d = m.get("derniers_matchs") or {}
    S = [(x["marques"], x["encaisses"]) for x in d.get("dom") or []] + [(x["encaisses"], x["marques"]) for x in d.get("ext") or []]
    a, b = catalogue.get(initial), catalogue.get(autre)
    if not S or not a or not b:
        return None
    return {"matchs": len(S), "initial": sum(bool(a(*s)) for s in S), "autre": sum(bool(b(*s)) for s in S),
            "autre_seul": sum(bool(b(*s)) and not a(*s) for s in S), "initial_seul": sum(bool(a(*s)) and not b(*s) for s in S)}


def meilleur_marche(x: dict, bilans: dict, H: list[tuple], catalogue: dict) -> dict | None:
    """Un remplacement n'existe que s'il est meilleur partout sur le même match : verdict TIENT, mêmes matchs réels, bilan réel du marché, confrontations."""
    ini, R = x["pari"], []
    bi = (bilans or {}).get(ini["marche"]) or {}
    for q in x["remplacements"]:
        c, bq = q.get("comparaison"), (bilans or {}).get(q["marche"]) or {}
        if q.get("verdict") != "TIENT" or not c or c["autre_seul"] <= c["initial_seul"] or not nettement_meilleur(bq, bi):
            continue
        if point_confrontations(H, q["marche"], catalogue)["avis"] == "CONTREDIT":
            continue
        R.append((bq["taux"], c["autre_seul"] - c["initial_seul"], q["marche"], q))
    return max(R, key=lambda t: t[:3])[3] if R else None


def decider(x: dict, points: list[dict], mieux: dict | None) -> tuple[str, dict | None, str, str]:
    """Règle unique : mêmes preuves, même décision. La cote n'y entre pas.
    Le pronostic initial est gardé, sauf si la majorité des trois points de la recherche le contredit et qu'aucun ne le soutient.
    Fondement : 883 pronostics gelés (25/11 au 24/12/2026), 73,6 % réussis quelle que soit leur fréquence passée ; remplacer sur la seule
    fréquence fait tomber la réussite de 73,1 % à 63,9 % (108 matchs)."""
    avis = {p["point"]: p["avis"] for p in points}
    contre, pour = ([k for k in EXTERNES if avis.get(k) == v] for v in ("CONTREDIT", "SOUTIENT"))
    c = (x["pari"].get("passages") or {})
    if c and min(c["dom"][1], c["ext"][1]) < MATCHS_MIN:
        return "REFUSER", None, "FAIBLE", f"Moins de {MATCHS_MIN} matchs au même lieu : statistiques trop peu fiables."
    nom = lambda L: " et ".join(k.lower() for k in L)
    if 2 * len(contre) > len(EXTERNES) and not pour:
        conf = "ÉLEVÉE" if len(contre) == len(EXTERNES) else "MOYENNE"
        if mieux:
            return "AMÉLIORER", mieux, conf, f"La recherche contredit le pronostic initial ({nom(contre)}) et {mieux['libelle']} est mieux soutenu sur les mêmes matchs."
        return "REFUSER", None, conf, f"La recherche contredit le pronostic initial ({nom(contre)}) et aucun autre marché du match n'est mieux soutenu."
    conf = "ÉLEVÉE" if len(pour) > len(EXTERNES) / 2 and not contre else "FAIBLE" if len(contre) > len(pour) or not (pour or contre) else "MOYENNE"
    fin = f"la recherche le soutient ({nom(pour)})" if pour and not contre else f"la recherche est partagée ({nom(pour)} pour, {nom(contre)} contre)" if pour else f"seul un point le contredit ({nom(contre)})" if contre else "la recherche n'apporte rien contre lui"
    return "CONFIRMER", x["pari"], conf, f"Le pronostic d'ARCHETYPE tient et {fin}."


def promesses(texte: str) -> list[str]:
    """Phrases qui présentent une fréquence passée comme une chance future ou une certitude."""
    return [p.strip()[:160] for p in re.split(r"(?<=[.;\n])", texte or "") if re.search(r"\d\s?%\s+de\s+(?:chances?|probabilité\s+(?:de\s+réussite|de\s+gagner))|garanti(?!r)|à coup sûr|sans risque|certitude de gagner", p, re.I) and not re.search(r"(?:pas|sans|aucune?|ni)\s+(?:une |de )?(?:probabilité |certitude )?garanti|non garanti", p, re.I)]


def archiver(dossier_: Path, fiche: dict, jour: str) -> None:
    """Archive complète, en ajout seulement : données, enquête, réponse, sources, version de Gemini et du code, analyses incomplètes comprises."""
    dossier_.mkdir(parents=True, exist_ok=True)
    with gzip.open(dossier_ / f"{jour}.jsonl.gz", "at", encoding="utf-8") as j:
        j.write(json.dumps(fiche, ensure_ascii=False) + "\n")


def bilan(chemin: Path, fiches: list[dict], methode: int) -> dict:
    """Après les vrais résultats : pronostic initial contre pronostic final, et avis brut de Gemini. Une ligne par match, écrite une seule fois,
    seulement si l'audit était terminé avant le coup d'envoi."""
    lignes = [json.loads(l) for l in chemin.read_text(encoding="utf-8").splitlines() if l.strip()] if chemin.exists() else []
    vus = {l["match_id"] for l in lignes}
    court = lambda p: {k: p.get(k) for k in ("marche", "libelle", "cote", "resultat")} if p else None
    neufs = [{"match_id": f["match_id"], "match": f"{f.get('domicile')} – {f.get('exterieur')}", "coup_d_envoi_utc": f["coup_d_envoi_utc"], "analyse_le": f["analyse_le"], "decision": f["decision"], "confiance": f.get("confiance"),
              "methode": f["methode"], "score": f["score"], "initial": court(f["pari"]), "final": court(f.get("pronostic")), "gemini": {"decision": (f.get("avis_gemini") or {}).get("decision"), "pronostic": court((f.get("avis_gemini") or {}).get("pronostic"))}}
             for f in fiches if f.get("score") and f.get("decision") and f["statut"] == "COMPLET" and f["match_id"] not in vus and f["pari"].get("resultat") and f["analyse_le"][:19] < f["coup_d_envoi_utc"][:19]]
    if neufs:
        with chemin.open("a", encoding="utf-8") as j:
            j.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in neufs)
    tout = lignes + neufs
    T, anciens = [l for l in tout if l["methode"] >= REGLE_STABLE], [l for l in tout if l["methode"] < REGLE_STABLE]
    gagne = lambda p: bool(p) and p["resultat"] == "WIN"
    def compte(L: list[dict], cle: str = "final") -> dict:
        fin = [l for l in L if (l["final"] if cle == "final" else l["gemini"]["pronostic"])]
        val = lambda l: l["final"] if cle == "final" else l["gemini"]["pronostic"]
        return {"matchs": len(L), "initiaux_gagnes": sum(gagne(l["initial"]) for l in L), "finaux": len(fin), "finaux_gagnes": sum(gagne(val(l)) for l in fin)}
    R = [l for l in T if l["decision"] == "REFUSER"]
    return {"methode": methode, "total": compte(T), **{d: compte([l for l in T if l["decision"] == d]) for d in DECISIONS},
            "refus": {"justifies": sum(not gagne(l["initial"]) for l in R), "a_tort": sum(gagne(l["initial"]) for l in R)},
            "avant_regle_stable": compte(anciens), "gemini_seul": compte([l for l in T if l["gemini"]["decision"]], "gemini")}
