"""Page « Gemini pronostics » (Patrick, 24/12/2026) : une liste de paris, comme un coupon, est donnée à Gemini.

Gemini lit d'abord le vrai code d'ARCHETYPE (`gemini_contexte`), puis enquête sur Google, puis rend ses verdicts.
La liste vient de l'onglet Catégories : un pari par match, avec sa cote BetPawa. Gemini cherche les informations sur
chaque match (absents, classement, style de jeu, confrontations…) puis audite le pronostic initial (`gemini_audit`) : CONFIRMER,
AMÉLIORER (un autre marché BetPawa du même match, au moins aussi souvent passé) ou REFUSER (aucun remplacement). La cote affichée est toujours celle d'ARCHETYPE,
jamais celle de Gemini. Aucun moteur ne lit ces données. Navigateur invité : ni compte Google, ni API.
Lancer : python -m renseignements.gemini_pronostics --listes 18
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from renseignements import gemini_audit as A
from renseignements import gemini_contexte as C
from renseignements import gemini_navigateur as G

DOSSIER = Path("data/gemini_pronostics")
SORTIE = DOSSIER / "pronostics.json"
ROBUSTES = Path("data/pat_selection/robustes/pronostics.json")
CLASSEMENTS = Path("data/classements_matchs.json")   # place, points, matchs joués de chaque équipe (page commune d'ARCHETYPE)
BILAN = DOSSIER / "bilan.jsonl"          # en ajout seulement : résultat du pronostic initial et du pronostic final de chaque match terminé
JOURNAL = DOSSIER / "journal.jsonl"      # en ajout seulement : une ligne par match, écrite avant le coup d'envoi
TAILLE_LISTE = 3                         # matchs par liste : l'examen de chaque absent demande de la place (essais du 25/12/2026 : à 5, le dernier message était coupé)
COTE_MIN = 1.23                          # demande de Patrick (24/12/2026) : « une cote jouable au moins 1.23 »
METHODE = 10                             # 10 = contre-expertise : dossier complet d'ARCHETYPE, puis CONFIRMER, AMÉLIORER ou REFUSER ; garde la méthode 3 (vrai code, enquête Google, verdicts) + noms des absents, 5 confrontations, effet du style de jeu, importance mesurée de chaque absent (25/12/2026) ; une analyse d'une méthode plus ancienne est refaite avant le coup d'envoi
ESSAIS_MAX = 3                           # une analyse incomplète est redemandée deux fois au plus
REFUS = ("AUTH_REQUIRED", "BOT_CHECK", "SIGN_IN_REQUIRED")
RANG = {"TIENT": 0, "TIENT AVEC RÉSERVE": 1}
URL = re.compile(r"https?://[^\s)\]>\"']+")
LIGNE = re.compile(r"M(\d{1,2})\s*\|\s*(NON\s+RETENU|RETENU|CONFIRMER|AMÉLIORER|REFUSER)\s*\|\s*(AUCUN|[A-Z]\d{0,2})\s*\|\s*(?:(?:CONFIANCE\s+)?(ÉLEVÉE|MOYENNE|FAIBLE)\s*\|\s*)?([^\n]+)", re.I)


def utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def passages(m: dict, marche: str, catalogue: dict | None) -> dict | None:
    """Combien de fois le pari serait passé dans les vrais matchs : l'un à domicile, l'autre à l'extérieur."""
    g, d = (catalogue or {}).get(marche), m.get("derniers_matchs") or {}
    dom = [bool(g(x["marques"], x["encaisses"])) for x in d.get("dom") or []] if g else []
    ext = [bool(g(x["encaisses"], x["marques"])) for x in d.get("ext") or []] if g else []
    return {"dom": [sum(dom), len(dom)], "ext": [sum(ext), len(ext)], "taux": round(sum(dom + ext) / len(dom + ext), 4)} if dom and ext else None


def pari_du_match(m: dict) -> dict | None:
    """Un seul pari par match, comme sur un coupon : le mieux noté de l'onglet Catégories (jamais un « NE TIENT PAS »)."""
    P = [p for p in G.extraire_marches_categories(m) if p.get("verdict") in RANG and (p.get("cote") or 0) >= COTE_MIN]
    return min(P, key=lambda p: (RANG[p["verdict"]], -(p.get("taux") or 0))) if P else None


def remplacements(m: dict, pari: dict) -> list[dict]:
    """Les autres marchés BetPawa du match, avec leur vraie cote : Gemini choisit dedans, il n'invente pas de cote."""
    vus, R = {pari["marche"]}, []
    for l in (m.get("paris") or {}).values():
        for p in l or []:
            if p.get("marche") in vus or (p.get("cote") or 0) < COTE_MIN or p.get("verdict") not in RANG:
                continue
            vus.add(p["marche"])
            R.append({"marche": p["marche"], "libelle": p["libelle"], "cote": p["cote"]})
    return sorted(R, key=lambda p: p["cote"])


def scores_recents(m: dict, cote: str) -> list[str]:
    """5 derniers scores de l'équipe au lieu du match (« 2-1 » = buts de l'équipe d'abord)."""
    return [f"{x['marques']}-{x['encaisses']}" for x in ((m.get("derniers_matchs") or {}).get(cote) or [])[:5]]


def selection(page: dict, anciens: list[dict], maintenant: dt.datetime, classements: dict | None = None, catalogue: dict | None = None) -> list[dict]:
    """Matchs à donner à Gemini : à venir, avec un pari Catégories, pas encore analysés ; le plus proche d'abord."""
    deja = {r["match_id"]: r for r in anciens}
    S = []
    for m in page.get("matchs", []):
        ko = G.date_utc(m.get("coup_d_envoi_utc"))
        if m.get("statut") != "a_venir" or not m.get("match_id") or ko is None or ko <= maintenant:
            continue
        r = deja.get(m["match_id"])
        if r and r.get("methode") == METHODE and (r["statut"] == "COMPLET" or r.get("essais", 0) >= ESSAIS_MAX):
            continue
        pari = pari_du_match(m)
        if pari:
            origine = passages(m, pari["marche"], catalogue)
            R = [{**p, "passages": passages(m, p["marche"], catalogue)} for p in remplacements(m, pari)]
            if origine:                  # améliorer = un marché mieux soutenu par les données : ceux qui passent moins souvent ne sont pas proposés
                R = [p for p in R if p["passages"] and p["passages"]["taux"] >= origine["taux"]]
            S.append({"match_id": m["match_id"], "date": m.get("date"), "coup_d_envoi_utc": m["coup_d_envoi_utc"],
                      "competition": " ".join(str(m.get("competition") or "").split()), "domicile": m["domicile"], "exterieur": m["exterieur"],
                      "pari": {**{k: pari.get(k) for k in ("marche", "libelle", "cote")}, "passages": origine}, "remplacements": R,
                      "classement": {k: c[k] for k in ("dom", "ext") if (c := (classements or {}).get(m["match_id"]) or {}).get(k)},
                      "recents": {k: scores_recents(m, k) for k in ("dom", "ext")},
                      "essais": r.get("essais", 0) if r and r.get("methode") == METHODE else 0})
    return sorted(S, key=lambda x: (x["coup_d_envoi_utc"], x["match_id"]))


def construire_prompt(liste: list[dict]) -> str:
    def nom(p: dict) -> str:
        c = p.get("passages")
        return p["libelle"] + (f" [passé {c['dom'][0]}/{c['dom'][1]} dom, {c['ext'][0]}/{c['ext'][1]} ext]" if c else "")

    L = []
    for i, x in enumerate(liste, 1):
        cl = " ; ".join(f"{x[e]} {c[0]}e avec {c[1]} points en {c[2]} matchs" for k, e in (("dom", "domicile"), ("ext", "exterieur")) if (c := x["classement"].get(k)))
        rec = " ; ".join(f"{x[e]} {lieu} : {', '.join(x['recents'][k])}" for k, e, lieu in (("dom", "domicile", "à domicile"), ("ext", "exterieur", "à l'extérieur")) if x["recents"].get(k))
        choix = " ; ".join(f"R{j} = {nom(p)} ({p['cote']})" for j, p in enumerate(x["remplacements"], 1)) or "aucun"
        L.append(f"M{i}. {x['domicile']} – {x['exterieur']} | {x['competition']} | coup d'envoi {x['coup_d_envoi_utc']} (UTC)\n"
                 + (f"   Classement vérifié : {cl}\n" if cl else "") + (f"   Derniers scores vérifiés (buts de l'équipe d'abord) : {rec}\n" if rec else "") +
                 f"   Pari proposé : {nom(x['pari'])} | cote BetPawa {x['pari']['cote']}\n   Remplacements possibles : {choix}")
    n = len(liste)
    return f"""Voici une liste de {n} matchs de football à venir, chacun avec un pari proposé et sa cote BetPawa.

Règle d'ARCHETYPE : un pari tient si, dans les matchs déjà joués cette saison, il serait passé plus d'une fois sur deux chez l'équipe à domicile ET chez l'équipe à l'extérieur. Les passages réels sont donnés à côté de chaque pari et de chaque remplacement (dom = l'équipe à domicile, ext = l'équipe à l'extérieur). Ne choisis pas un remplacement passé moins souvent que le pari proposé, sauf information précise et sourcée (absence, suspension, enjeu) : cite-la alors dans la raison.
ARCHETYPE a déjà fait ces calculs : ne les répète pas. Ton rôle est d'apporter ce qu'il ne sait pas (absents, suspendus, enjeu, fatigue, changement d'entraîneur, style de jeu, confrontations). Même un pari aux bons passages doit être NON RETENU si une information sourcée le contredit.

{chr(10).join(L)}

Donne-moi toutes tes informations possibles sur chacun des matchs de cette liste : blessures, impact des absents, cartons et suspensions, classement, écart de points au classement, style de jeu, conséquences pour les équipes, forme à domicile et à l'extérieur, historique des confrontations, enjeu, nouvelles récentes. Fais une recherche Google pour chaque match. Chaque information doit provenir d'une source fiable et vérifiable. Écris « non trouvé » quand tu ne trouves pas : n'invente rien. Le classement et les scores donnés dans la liste sont vérifiés : reprends-les tels quels ; si une page dit autre chose (autre saison, autre équipe), ne l'utilise pas.

Chaque pari proposé doit être examiné et un verdict doit être donné : RETENU ou NON RETENU. S'il n'est pas retenu, trouve le meilleur pronostic adapté et robuste, uniquement parmi les remplacements possibles de ce match.

Réponds en français, dans cet ordre exact :

1) Commence par le tableau des verdicts, une ligne par match, les {n} lignes, sans en oublier, chaque ligne exactement sous cette forme :
M1 | RETENU | A | raison principale en une phrase
M2 | NON RETENU | R3 | raison principale en une phrase
(la raison est une information de football trouvée dans ta recherche, jamais un simple rappel des passages ; A = le pari proposé est gardé ; R3 = le code du remplacement choisi ; AUCUN si aucun remplacement n'est bon.)

2) Ensuite, pour chaque match, une partie courte qui commence par « MATCH M1 », puis « MATCH M2 », etc. :
Absents : …
Classement : …
Forme et style de jeu : …
Confrontations : …
Pour : …
Contre : …
Sources : les adresses complètes (https://…) des pages lues pour ce match."""


def donnees_archetype(m: dict, pari: dict, robustes: dict) -> dict:
    """Ce qu'ARCHETYPE a calculé pour ce match : verdict, xG, intervalle de Catégories, paris Robustes."""
    q = next((p for p in G.extraire_marches_categories(m) if p.get("marche") == pari["marche"]), {})
    f = lambda v: "sans borne" if v is None else f"{v:.2f}"
    return {"verdict": q.get("verdict"), "xg": q.get("lecture_xg"),
            "categories": [f"{c['libelle']} = {c['valeur']:.2f} (intervalle retenu : {f(c['bas'])} à {f(c['haut'])})" for c in (q.get("categorie") or {}).get("conditions") or []],
            "robustes": [f"{p['libelle']} ({p['cote']}), pire épreuve {p['taux']:.2f}" for p in (robustes.get(m["match_id"]) or {}).get("paris") or [] if p.get("taux") is not None]}


CONSIGNE_ABSENTS = """Importance réelle des absents : connaître les noms ne suffit pas.
- Mesure ce que chaque absent représente (titulaire ou non, matchs, buts, passes, rôle défensif, arrêts) et ce que vaut son remplaçant, puis ce que cela change pour le pari : victoire, double chance, plus ou moins de buts, équipe qui marque.
- Aucune absence n'est favorable ou défavorable automatiquement : un remplaçant peu utilisé absent est NEUTRE ; sans statistique trouvée, l'impact est INDÉTERMINÉ. Quand les chiffres du joueur sont connus, tranche (FAVORABLE, DÉFAVORABLE ou NEUTRE) même si le remplaçant n'est pas chiffré, en le disant.
- L'impact sur le match est ton raisonnement de football à partir de ces chiffres : ne réponds jamais « non trouvé » à cet endroit.
- Vérifie que chaque joueur, absent ou remplaçant, appartient bien à l'équipe indiquée.
- Un buteur absent fragilise la victoire de son équipe et les paris « plus de buts », mais peut renforcer un pari « moins de buts ». Un gardien ou un défenseur titulaire absent agit dans l'autre sens.
- Ne compte jamais deux fois le même effet : si le joueur manque depuis plusieurs matchs, la forme et les scores récents contiennent déjà son absence, et la baisse de buts de son équipe est la même conséquence que son absence.
- Si les absences contredisent le pari que tu gardes, améliore-le, refuse-le, ou explique dans le bilan pourquoi tu le confirmes quand même.

"""


def construire_prompt_code(liste: list[dict], manquants: dict[int, list[str]] | None = None, dossiers: dict[int, str] | None = None) -> str:
    """Dernier message : l'audit de chaque pronostic initial, après le code, le dossier d'ARCHETYPE et l'enquête Google."""
    def nom(p: dict) -> str:
        c = p.get("passages")
        return f"{p['libelle']} ({p['cote']})" + (f" [passé {c['dom'][0]}/{c['dom'][1]} dom, {c['ext'][0]}/{c['ext'][1]} ext]" if c else "")

    n, blocs = len(liste), []
    for i, x in enumerate(liste, 1):
        rob = (x.get("archetype") or {}).get("robustes") or []
        blocs.append(f"M{i}. {x['domicile']} – {x['exterieur']}\n   Pronostic initial d'ARCHETYPE (A) : {nom(x['pari'])}\n   Autres marchés disponibles : "
                     + (" ; ".join(f"R{j} = {nom(p)}" for j, p in enumerate(x["remplacements"], 1)) or "aucun, donc CONFIRMER ou REFUSER")
                     + (f"\n   Paris Robustes d'ARCHETYPE : {' ; '.join(rob)}" if rob else ""))
    debut = ""
    if manquants:
        debut = ("Ton enquête est incomplète. Avant l'audit, refais une recherche Google pour chercher précisément :\n"
                 + "\n".join(f"M{i} ({liste[i - 1]['domicile']} – {liste[i - 1]['exterieur']}) : {' ; '.join(L)}" for i, L in sorted(manquants.items()))
                 + "\nCe que tu ne trouves toujours pas : écris « non trouvé », n'invente aucun nom, aucune date, aucun score.\n\n")
    fiches = "".join(f"Fiches des absents de M{i}, trouvées sur Google dans une recherche séparée (utilise ces chiffres) :\n{t}\n\n" for i, t in sorted((dossiers or {}).items()))
    return debut + f"""Tu es l'auditeur indépendant des pronostics d'ARCHETYPE, pas un deuxième moteur. Tu ne cherches pas ton propre pari : tu vérifies si le pronostic initial tient. La recherche Google reste OBLIGATOIRE pour les {n} matchs : le code et les dossiers ne la remplacent jamais.

{chr(10).join(blocs)}
(passé = nombre de fois où le pari serait passé dans les vrais matchs de l'équipe à domicile, puis de l'équipe à l'extérieur)

Une seule décision par pronostic :
CONFIRMER : le pronostic initial est suffisamment soutenu.
AMÉLIORER : un des autres marchés disponibles ci-dessus est mieux soutenu par les données ET par ton enquête. Une cote plus haute n'est pas une raison.
REFUSER : les éléments le contredisent ou ne permettent pas de le soutenir. Ne le remplace pas artificiellement : le code est alors AUCUN.

Règles : reprends les chiffres du dossier ARCHETYPE tels quels, ne les remplace jamais par une estimation. N'invente aucune statistique, absence ou source. Sépare ce qui est vérifié, ce qui est ton estimation et ce qui est introuvable. L'accord de plusieurs calculs d'ARCHETYPE (Catégories, Robustes) n'est pas une preuve : ils utilisent les mêmes matchs. Aucun marché hors de la liste. Peu de matchs = preuve faible, dis-le. Le but est le taux de réussite, pas de battre BetPawa : une cote sans marge ne suffit jamais, seule, à refuser un pronostic.

""" + CONSIGNE_ABSENTS + fiches + f"""Réponds en français, dans cet ordre exact : l'audit d'abord, les décisions à la fin.

1) Pour chaque match, une partie courte qui commence par « MATCH M1 », puis « MATCH M2 », etc., avec ces rubriques, sans mélanger les origines :
CODE : la règle du code qui a produit ce pronostic (nom du fichier et de la fonction).
DONNÉES : les statistiques déterminantes du dossier ARCHETYPE pour ce marché, recopiées exactement, avec le nombre de matchs.
GOOGLE : seulement ce que tu as trouvé sur Internet, avec les dates.
Absents : le nom de chaque absent, équipe par équipe. Reprends TOUS les noms de ton enquête. N'écris jamais un nombre d'absents sans donner les noms ; si une source donne seulement un nombre, écris « noms non trouvés ».
Audit du pronostic initial : six lignes, exactement sous cette forme, sans tableau (avis sur le PRONOSTIC INITIAL) :
AUDIT | STATISTIQUES | SOUTIENT ou CONTREDIT ou NEUTRE ou INTROUVABLE | la preuve chiffrée
AUDIT | DOMICILE ET EXTÉRIEUR | … | …
AUDIT | CONFRONTATIONS | … | …
AUDIT | ABSENCES | … | …
AUDIT | ACTUALITÉ | … | forme, compositions probables, enjeu, nouvelles
AUDIT | COTE | … | compare la probabilité contenue dans la cote aux fréquences du dossier
Pari final : A (confirmé), ou le code du marché amélioré (R3), ou AUCUN (refusé), puis son nom. C'est le même choix que dans les décisions.
Impact des absences : mesuré par rapport au PARI FINAL ci-dessus (au pronostic initial si tu refuses). Une ligne par absent qui compte, exactement sous cette forme, sans tableau :
ABSENT | équipe | joueur | poste | statistiques de la saison | TITULAIRE ou ROTATION ou REMPLAÇANT ou INCONNU | CONFIRMÉE ou INCERTAINE | remplaçant probable et son niveau | impact sur le match | FAVORABLE ou DÉFAVORABLE ou NEUTRE ou INDÉTERMINÉ | pourquoi
(écris « ABSENT | aucun » si aucun absent important n'est connu)
Bilan des absences : FAVORABLE ou DÉFAVORABLE ou NEUTRE ou INDÉTERMINÉ, puis une phrase qui nomme le pari et explique l'effet total des absents sur lui.
Classement : …
Forme : …
Style de jeu : une phrase par équipe sur sa MANIÈRE de jouer (système, pressing haut ou bloc bas, possession ou contre-attaque, jeu direct ou construit, solidité ou fragilité défensive). Le classement, les absents et les résultats ne sont pas un style de jeu.
Confrontations : les 5 dernières, avec la date et le score de chacune.
Effet sur le pari : ce que les styles de jeu et les absents changent concrètement (plus ou moins de buts, équipe avantagée).
Pour : …
Contre : …
Estimations : ce qui est ton raisonnement et non un fait vérifié.
Informations manquantes : ce que tu n'as pas trouvé et qui pourrait changer la décision.
Sources : les adresses complètes (https://…) des pages lues pour ce match.

2) Termine par « DÉCISIONS », une ligne par match, les {n} lignes, sans en oublier, chaque ligne exactement sous cette forme :
M1 | CONFIRMER | A | MOYENNE | raison précise en une phrase
M2 | AMÉLIORER | R3 | ÉLEVÉE | raison précise en une phrase
M3 | REFUSER | AUCUN | FAIBLE | raison précise en une phrase
(quatrième case : ta confiance, ÉLEVÉE, MOYENNE ou FAIBLE)"""


def construire_prompt_joueurs(x: dict, absents: str) -> str:
    """Recherche séparée, un match par message : ce que chaque absent représente vraiment dans son équipe (Patrick, 25/12/2026)."""
    return f"""Match : {x['domicile']} – {x['exterieur']} | {x['competition']} | {x['coup_d_envoi_utc']} (UTC).
Absents annoncés :
{absents}

Pour chacun de ces joueurs, fais une recherche Google de ses statistiques de la saison en cours (par exemple son nom suivi de « stats 2026-27 », sur FotMob, Sofascore, Transfermarkt, FBref, BBC, WhoScored ou le site du club). Aucun pronostic.
Réponds avec une ligne par joueur, sans tableau, exactement sous cette forme :
JOUEUR | équipe | nom | poste | matchs joués et titularisations | minutes | buts et passes décisives (joueur offensif), ou tacles, interceptions, duels (défenseur, milieu défensif), ou arrêts, buts encaissés et matchs sans but encaissé (gardien) | TITULAIRE ou ROTATION ou REMPLAÇANT | absence CONFIRMÉE ou INCERTAINE, motif, depuis quand il manque | remplaçant probable dans la même équipe, avec ses matchs et ses buts
Commence par les joueurs qui jouent le plus. Saison précédente seulement si la saison en cours ne suffit pas, en l'écrivant. Écris « non trouvé » pour un chiffre introuvable : n'invente aucun chiffre.
Termine par « Sources : » et les adresses complètes (https://…) des pages lues."""


def construire_prompt_recherche(liste: list[dict]) -> str:
    """Le dossier d'ARCHETYPE (chiffres et pronostic initial), puis la recherche Google, sans décision (demande de Patrick, 25/12/2026)."""
    L = "\n\n".join(f"M{i}. {x['domicile']} – {x['exterieur']} | {x['competition']} | {x['coup_d_envoi_utc']} (UTC)" + (f"\n{x['dossier']}" if x.get("dossier") else "") for i, x in enumerate(liste, 1))
    return f"""Voici les dossiers d'ARCHETYPE. Leurs chiffres sont vérifiés : garde-les pour l'audit du prochain message, ne les recopie pas ici.
Maintenant, uniquement une enquête sur Internet. Fais une recherche Google pour CHACUN des {len(liste)} matchs ci-dessous, sans donner de décision ni de pronostic. Cherche autant ce qui contredit le pronostic initial que ce qui le soutient. Le dossier ne remplace jamais la recherche.

{L}

Pour chaque match, une partie qui commence par « MATCH M1 », puis « MATCH M2 », etc. :
Absents : le NOM de chaque blessé, suspendu et incertain, équipe par équipe, avec le motif et la date de l'information. Jamais un simple nombre (« six joueurs absents ») : ouvre l'avant-match ou le site du club pour trouver les noms.
Compositions et entraîneurs : composition probable, rotation annoncée, changement d'entraîneur.
Style de jeu : une phrase par équipe sur sa MANIÈRE de jouer (système habituel, pressing haut ou bloc bas, possession ou contre-attaque, jeu direct ou construit, solidité ou fragilité défensive), trouvée dans les analyses, les déclarations de l'entraîneur ou les statistiques, puis ce que cette opposition peut donner. Le classement et les résultats ne sont pas un style de jeu.
Forme et enjeu : …
Confrontations : les 5 dernières entre ces deux équipes, une par une : date, compétition, équipe à domicile, score. Pas seulement un bilan de victoires. S'il y en a moins de 5, donne celles qui existent et dis-le.
Actualités récentes : …
Sources : les adresses complètes (https://…) des pages lues pour ce match.
Cherche les avant-matchs, les sites des clubs et la presse locale, dans la langue du pays. Écris « non trouvé » seulement après avoir vraiment cherché ; n'invente rien."""


def parties(detail: str) -> dict:
    """Les trois origines, séparées : code, données d'ARCHETYPE, recherche Google."""
    m = re.search(r"CODE\s*:(.*?)\n\s*DONNÉES\s*:(.*?)\n\s*GOOGLE\s*:(.*)", detail, re.S)
    return {"code": m.group(1).strip(), "donnees": m.group(2).strip(), "google": m.group(3).strip()} if m else {}


RUBRIQUES = "Absents|Audit du pronostic initial|Estimations|Informations manquantes|Pari proposé face aux absences|Pari final|Importance des absents|Impact des absences|Bilan des absences|Compositions|Classement|Forme|Style de jeu|Confrontations|Actualités|Effet sur le pari|Pour|Contre|Sources"
NOMBRES = {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "plusieurs": 2}
COMPTE = re.compile(r"(?<!effectif de )(?<!groupe de )(?<!liste de )\b(" + "|".join(NOMBRES) + r"|\d{1,2})\s+(?:autres\s+|principaux\s+)?(?:joueurs?|absents|blessés|forfaits|indisponibles|défenseurs|cadres|titulaires|éléments)\b", re.I)
SCORE = re.compile(r"(?<![\d/.-])\d{1,2}\s?[-–]\s?\d{1,2}(?![\d/.-]|\s+(?:janv|févr|mars|avr|mai|juin|juil|août|sept|oct|nov|déc))", re.I)
TACTIQUE = re.compile(r"\b\d-\d-\d(?:-\d)?\b|press(?:ing|e\b|ent)|\bbloc\b|possession|contre-attaque|contres?\b|transition|jeu (?:direct|long|court|construit|offensif|défensif)|construi|coups? de pied arrêtés|ligne (?:haute|basse)|vertical|repli|couloirs?|centres?\b", re.I)
VIDE = re.compile(r"non trouvé|aucune? (?:confrontation|rencontre|face)|première (?:confrontation|rencontre)|premier (?:match|duel|face)|jamais (?:joué|affront)", re.I)


def rubrique(texte: str, nom: str) -> str:
    """Contenu d'une rubrique (« Absents : … ») jusqu'à la rubrique suivante."""
    m = re.search(rf"^\W*{nom}[^:\n]*:(.*?)(?=^\W*(?:{RUBRIQUES})\b[^:\n]*:|\Z)", texte or "", re.S | re.M | re.I)
    return m.group(1).strip() if m else ""


def noms(texte: str, equipes: tuple = ()) -> list[str]:
    """Noms de joueurs d'un passage : éléments de liste qui commencent par une majuscule, hors noms des équipes."""
    exclus = {w.lower() for e in equipes for w in re.findall(r"\w+", e)} | {"non", "aucun", "aucune", "information", "informations", "infos", "info", "source", "sources", "selon", "blessés", "blessé",
                                                                                 "suspendus", "suspendu", "incertains", "incertain", "absents", "forfaits", "liste", "united", "city", "town", "fc", "sc", "retour", "autres", "le", "la", "les", "côté", "en", "pour", "whoscored", "forebet", "sofascore", "flashscore", "nouvel", "an", "boxing", "day"}
    R = []
    texte = re.sub(r"[^.;\n]*\baucune?\s+(?:absent|absence|joueur|blessé|information|liste)[^.;\n]*", " ", texte, flags=re.I)
    texte = re.sub(r"(?:^|(?<=[.;\n]))[^,;:.\n]*:", " ", texte)        # « Kawkab Marrakech : » est un titre, pas un joueur
    for bout in re.split(r"[,;:()\n.]|\s(?:et|dont|notamment|incluant)\s", texte):
        m = re.search(r"\b[A-ZÀ-ÖØ-Þ][\w'’-]+(?:\s+[A-ZÀ-ÖØ-Þ][\w'’-]*)*", bout)
        if m and not all(w.lower() in exclus for w in re.findall(r"\w+", m.group())):
            R.append(m.group())
    return list(dict.fromkeys(R))


def absents_sans_nom(texte: str, equipes: tuple) -> bool:
    """« Six joueurs absents » sans les six noms : le nombre annoncé dépasse les noms donnés pour cette équipe."""
    blocs = re.split("|".join(rf"(?={re.escape(e)}[^:\n;]{{0,40}}:)" for e in equipes if e) or r"(?!)", texte)
    blocs = [b for b in blocs if not re.search(r"noms? (?:des autres |des absents |complets? )?non (?:tous )?(?:trouvés?|détaillés?)", b, re.I)]      # dit clairement que les noms sont introuvables
    return any(max([NOMBRES.get(n.lower()) or int(n) for n in COMPTE.findall(b)] or [0]) > len(noms(b, equipes)) for b in blocs)


IMPACTS = ("FAVORABLE", "DÉFAVORABLE", "NEUTRE", "INDÉTERMINÉ")
ATTAQUE = re.compile(r"attaquant|avant-centre|ailier|buteur|\bpointe|milieu offensif|meneur", re.I)
DEFENSE = re.compile(r"gardien|défenseur|latéral|arrière|milieu défensif|sentinelle|libéro", re.I)


def impact_lu(t: str) -> str | None:
    m = re.match(r"\W*(DÉFAVORABLE|DEFAVORABLE|FAVORABLE|NEUTRE|INDÉTERMINÉE?|INDETERMINEE?)\b", t.strip(), re.I)
    return {"DEF": "DÉFAVORABLE", "FAV": "FAVORABLE", "NEU": "NEUTRE", "IND": "INDÉTERMINÉ"}[m.group(1).upper().replace("É", "E")[:3]] if m else None


def sens(catalogue: dict, marche: str, cote: str) -> int:
    """Effet de buts EN MOINS pour une équipe sur un pari, par simple logique : +1 il ne peut qu'aider, -1 il ne peut que gêner, 0 ni l'un ni l'autre."""
    g = catalogue.get(marche)
    if not g:
        return 0
    P_ = [(g(h, a), g(h - 1, a) if cote == "dom" else g(h, a - 1)) for h in range(9) for a in range(9) if (h if cote == "dom" else a) > 0]
    aide, gene = any(not avant and apres for avant, apres in P_), any(avant and not apres for avant, apres in P_)
    return 0 if aide == gene else 1 if aide else -1


def absences(x: dict, detail: str, final: dict | None, catalogue: dict | None) -> dict:
    """Impact mesuré des absents (Patrick, 25/12/2026). Gemini évalue ; Python refuse ce qui n'a pas de chiffre et repère les contradictions."""
    J, contradictions = [], []
    for l in re.findall(r"^\W*ABSENT\s*\|(.+)$", detail, re.M):
        c = [t.strip() for t in l.split("|")]
        k = next((k for k in (8, 7) if len(c) > k and impact_lu(c[k])), None)     # Gemini oublie parfois la case « impact sur le match »
        if k is None:
            continue
        impact = impact_lu(c[k])
        equipe, joueur, poste, stats, statut, etat, remplacant = c[:7]
        j = {"equipe": equipe, "joueur": joueur, "poste": poste, "stats": stats, "statut": statut, "confirmation": etat, "remplacant": remplacant, "impact_match": c[7] if k == 8 else None,
             "impact_pari": impact, "pourquoi": " ".join(c[k + 1:]) or None}
        if impact in ("FAVORABLE", "DÉFAVORABLE") and not re.search(r"\d", stats):
            j["impact_pari"], j["note"] = "INDÉTERMINÉ", "aucune statistique trouvée"
        mots = lambda t: {w.lower() for w in re.findall(r"\w+", t)}
        d, e = len(mots(equipe) & mots(x["domicile"])), len(mots(equipe) & mots(x["exterieur"]))
        offensif, defensif = bool(ATTAQUE.search(poste)), bool(DEFENSE.search(poste))
        if catalogue and final and d != e and offensif != defensif:
            sien = "dom" if d > e else "ext"
            v = sens(catalogue, final["marche"], sien) if offensif else -sens(catalogue, final["marche"], "ext" if sien == "dom" else "dom")
            if (v, j["impact_pari"]) in ((1, "DÉFAVORABLE"), (-1, "FAVORABLE")):
                contradictions.append(joueur)
                j["impact_pari"], j["note"] = "INDÉTERMINÉ", "l'avis de Gemini se contredisait"
        J.append(j)
    texte = rubrique(detail, "Bilan des absences")
    bilan, vus = impact_lu(texte), {j["impact_pari"] for j in J}
    if bilan in ("FAVORABLE", "DÉFAVORABLE") and bilan not in vus:      # une conclusion doit reposer sur au moins un joueur mesuré
        bilan = "INDÉTERMINÉ"
    return {"joueurs": J, "bilan": bilan, "mesure": any(j["impact_pari"] != "INDÉTERMINÉ" for j in J), "explication": re.sub(r"^\W*\w+\W*", "", texte).strip() or None, "contradictions": contradictions,
            "pari_propose": impact_lu(rubrique(detail, "Pari proposé face aux absences")), "code_final": (re.match(r"\W*(A|R\d{1,2}|AUCUN)\b", rubrique(detail, "Pari final")) or [None, None])[1],
            "aucun": bool(re.search(r"^\W*ABSENT\s*\|\s*aucun", detail, re.M | re.I))}


def lacunes(x: dict, enquete: str) -> list[str]:
    """Ce qui manque dans l'enquête d'un match, redemandé dans le dernier message (demande de Patrick, 25/12/2026)."""
    L, equipes = [], (x["domicile"], x["exterieur"])
    a, c = rubrique(enquete, "Absents"), rubrique(enquete, "Confrontations")
    if not noms(a, equipes) or absents_sans_nom(a, equipes):
        L.append("le nom de chaque absent, équipe par équipe")
    if len(SCORE.findall(c)) < 5 and not re.search(r"première (?:confrontation|rencontre)|premier (?:match|duel)", c, re.I):
        L.append("la date et le score des 5 dernières confrontations")
    s = rubrique(enquete, "Style de jeu")
    if len(TACTIQUE.findall(s)) < 2:             # au moins un trait de jeu par équipe, pas seulement des résultats
        L.append("la manière de jouer de chaque équipe (système, pressing ou bloc bas, possession ou contre-attaque)")
    return L


def decouper(reponse: str, n: int) -> dict[int, dict]:
    """Lit la réponse : le verdict de chaque match et sa partie détaillée. Un match absent ou contradictoire reste sans verdict."""
    V, conflits = {}, set()
    for num, mot, code, confiance, raison in LIGNE.findall(reponse):
        mot = " ".join(mot.upper().split())
        i, v = int(num), {"verdict": A.DECISIONS.get(mot, mot), "code": code.upper(), "raison": raison.strip(" |"), **({"decision": mot, "confiance": confiance.upper() or None} if mot in A.DECISIONS else {})}
        if i in V and (V[i]["verdict"], V[i].get("decision"), V[i]["code"]) != (v["verdict"], v.get("decision"), v["code"]):
            conflits.add(i)
        V.setdefault(i, v)
    bornes = [(int(m.group(1)), m.start(), m.end()) for m in re.finditer(r"MATCH\s+M(\d{1,2})\b", reponse, re.I)]
    D = {}
    for k, (i, _, fin) in enumerate(bornes):
        suite = bornes[k + 1][1] if k + 1 < len(bornes) else len(reponse)
        corps = re.split(r"\n\W*(?:2\)\s*)?(?:VERDICTS|DÉCISIONS)\b|\n\s*M\d{1,2}\s*\|", reponse[fin:suite])[0]      # les verdicts finaux ne font pas partie du dernier match
        D.setdefault(i, re.sub(r"\s*(content_copy|more_horiz)\b", "", corps).strip(" :–-—\n"))
    return {i: {**({} if i in conflits else V.get(i, {})), "detail": D.get(i, "")} for i in range(1, n + 1)}


def externes(urls: list[str]) -> list[str]:
    """Adresses sans doublon ; les pages de Google ne sont pas une source."""
    return list(dict.fromkeys(u.rstrip(".,;:") for u in urls if not re.match(r"https?://([\w-]+\.)*google\.[a-z.]+/", u)))


def juger(x: dict, lu: dict, liens: list[dict], enquete: str | None = None, catalogue: dict | None = None) -> dict:
    """Résultat d'un match. COMPLET = verdict lisible, choix valable, partie détaillée et au moins une source propre au match."""
    detail, manques, final = lu.get("detail") or "", [], None
    verdict, code = lu.get("verdict"), lu.get("code") or ""
    if not verdict:
        manques.append("verdict")
    elif verdict == "RETENU":
        final = x["pari"] if code in ("A", "") else None
        if final is None:
            manques.append("choix")
    elif code != "AUCUN":
        j = int(code[1:]) if re.fullmatch(r"R\d{1,2}", code) else 0
        final = x["remplacements"][j - 1] if 1 <= j <= len(x["remplacements"]) else None
        if final is None:
            manques.append("choix")
    m = re.search(r"Classement\s*:(.*?)(?:\n\s*Forme|\Z)", detail, re.I | re.S)     # un classement différent du vrai = raisonnement faussé, match à refaire
    if x.get("classement") and not all(re.search(rf"\b{c[1]}\b", m.group(1) if m else "") for c in x["classement"].values()):
        manques.append("classement non conforme")
    if len(detail) < 200:
        manques.append("analyse")
    origines = parties(detail)
    if enquete is not None:         # méthode 3 : le code et les données ne remplacent jamais la recherche Google, et inversement
        if not all(origines.get(k) for k in ("code", "donnees", "google")):
            manques.append("origines")
        if not externes(URL.findall(enquete)):
            manques.append("recherche Google")
        equipes, a = (x["domicile"], x["exterieur"]), rubrique(detail, "Absents")
        if absents_sans_nom(a, equipes) or (not noms(a, equipes) and len(noms(rubrique(enquete, "Absents"), equipes)) > 1):
            manques.append("noms des absents")          # un nombre sans noms, ou des noms de l'enquête oubliés au moment du verdict
        c = rubrique(detail, "Confrontations")
        if not (SCORE.search(c) or VIDE.search(c)):
            manques.append("confrontations")
        imp = absences(x, detail, final or (x["pari"] if code == "AUCUN" else None), catalogue)
        if not imp["bilan"] or not (imp["joueurs"] or imp["aucun"]) or (imp["aucun"] and not imp["joueurs"] and imp["bilan"] == "DÉFAVORABLE"):
            manques.append("impact des absences")
        elif imp["code_final"] and imp["code_final"] != (code or "A"):
            manques.append("pari final différent du verdict")       # les absents auraient été jugés sur un autre pari
        elif imp["contradictions"] and x["essais"] + 1 < ESSAIS_MAX:
            manques.append("absences contredites par le pari")
        decision, points = lu.get("decision"), A.lire_audit(detail)
        if not decision or not A.code_attendu(decision, code):
            manques.append("décision")
        if len(points) < len(A.POINTS):
            manques.append("audit incomplet")
        if not lu.get("confiance"):
            manques.append("confiance")
        faux = A.chiffres_faux(origines.get("donnees", ""), x.get("dossier") or "", " ".join(f"{p['passages'][k][0]}/{p['passages'][k][1]}" for p in [x["pari"], *x["remplacements"]] if p.get("passages") for k in ("dom", "ext")))
        contre = A.contradictions(decision, code, points, imp["bilan"])
        if x["essais"] + 1 < ESSAIS_MAX:
            manques += ["décision contradictoire"] * bool(contre)
        s = rubrique(detail, "Style de jeu")
        if len(s) < 40 and not VIDE.search(s):      # la liste de mots TACTIQUE sert à redemander, jamais à refuser : elle rejetait de vraies descriptions
            manques.append("style de jeu")
        if len(rubrique(detail, "Effet sur le pari")) < 40:
            manques.append("effet sur le pari")
    urls = [u.rstrip(".,;:") for u in URL.findall(detail + "\n" + (enquete or ""))]
    urls += [s["url"] for s in liens if len(s["titre"]) > 12 and s["titre"] in detail]
    urls = externes(urls)
    if not urls:
        manques.append("sources")
    if enquete is not None:
        x = {**x, "absences": imp, "decision": decision, "confiance": lu.get("confiance"), "audit": points, "erreurs": faux if x.get("dossier") else [], "contradictions": contre,
             "empreinte": A.empreinte(x.get("dossier") or ""), "estimations": rubrique(detail, "Estimations") or None, "inconnues": rubrique(detail, "Informations manquantes") or None}
    return {**{k: v for k, v in x.items() if k not in ("remplacements", "recents", "archetype")}, "statut": "INCOMPLET" if manques else "COMPLET", "manques": manques,
            "verdict": verdict, "raison": lu.get("raison"), "pronostic": final, "analyse": detail, **({"origines": {**origines, "enquete": enquete}} if enquete else {}), "sources": urls,
            "essais": x["essais"] + 1, "methode": METHODE, "analyse_le": utc().isoformat(timespec="seconds")}


def resultats(fiches: list[dict], page: dict, catalogue: dict) -> None:
    """Score et résultat du pronostic final, dès que le match est terminé dans ARCHETYPE."""
    scores = {m["match_id"]: m["resultat"] for m in page.get("matchs", []) if m.get("statut") == "termine" and m.get("resultat")}
    for f in fiches:
        r = scores.get(f["match_id"])
        if not r or f.get("score"):
            continue
        h, a = r["buts_dom"], r["buts_ext"]
        f["score"] = [h, a]
        for p in (f["pari"], f.get("pronostic")):
            if p and p["marche"] in catalogue:
                p["resultat"] = "WIN" if catalogue[p["marche"]](h, a) else "LOSS"


def controler(fiches: list[dict], page: dict, catalogue: dict, maintenant: dt.datetime) -> None:
    """Contrôle du pari final sur les vrais matchs (Patrick, 25/12/2026) : Gemini raisonne, Python compte.
    Passages à domicile et à l'extérieur, verdict déjà calculé par ARCHETYPE (aucun nouveau seuil), et comparaison avec
    le pari d'origine quand Gemini l'a remplacé. Refait à chaque session jusqu'au coup d'envoi, puis figé."""
    M = {m.get("match_id"): m for m in page.get("matchs", [])}

    for f in fiches:
        m, p = M.get(f["match_id"]), f.get("pronostic")
        if not m or not p or f["statut"] != "COMPLET" or G.date_utc(f["coup_d_envoi_utc"]) <= maintenant:
            continue
        c = passages(m, p["marche"], catalogue)
        if not c:
            f["controle"] = {"etat": "NON VÉRIFIABLE"}
            continue
        publies = [q for l in (m.get("paris") or {}).values() for q in l or []] + G.extraire_marches_categories(m)
        verdict = next((q.get("verdict") for q in publies if q.get("marche") == p["marche"]), None)
        c["etat"] = "SOLIDE" if verdict == "TIENT" else "FRAGILE"      # réserve, ou marché qu'ARCHETYPE ne publie plus
        avant = passages(m, f["pari"]["marche"], catalogue) if p["marche"] != f["pari"]["marche"] else None
        if avant:
            c["origine"] = {"dom": avant["dom"], "ext": avant["ext"], "taux": avant["taux"]}
            c["moins_bon"] = c["taux"] < avant["taux"]
        f["controle"] = c


def dossiers_joueurs(page, liste: list[dict], lu_enq: dict[int, dict]) -> dict[int, str]:
    """Un message par match qui a des absents nommés, dans des conversations à part (trois messages au plus chacune)."""
    D, k = {}, 0
    A = {i: a for i, x in enumerate(liste, 1) if noms(a := rubrique(lu_enq[i]["detail"], "Absents"), (x["domicile"], x["exterieur"]))}
    for tour in (1, 2):                  # une fiche vide est redemandée une fois, dans une conversation neuve
        k = 0
        for i in [i for i in A if i not in D]:
            etat, t = "ERREUR", ""
            try:
                if k % 3 == 0:
                    page.goto(G.GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(5000)
                k += 1
                etat, t = G.poser(page, construire_prompt_joueurs(liste[i - 1], A[i]), 300)
            except Exception as exc:     # sans fiche, l'impact reste INDÉTERMINÉ ; le match n'est pas perdu
                etat = type(exc).__name__
            if etat in REFUS:
                return D
            if t.count("|") >= 6:
                D[i] = re.sub(r"\s*(content_copy|more_horiz)\b", "", t).strip()
            else:
                print(f"[gemini] fiche des absents M{i} vide, essai {tour} ({etat}, {len(t)} caractères)", flush=True)
    return D


def conversation(page, joueurs, liste: list[dict]) -> tuple[str, dict[int, dict], dict[int, dict], list[dict], list[dict]]:
    """Une conversation neuve par liste, en trois messages : le vrai code, l'enquête Google, les verdicts."""
    page.goto(G.GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)
    etat, rep = G.poser(page, C.message())
    corrige = C.corriger(rep)
    enq = verdicts = ""
    if etat not in REFUS:
        etat, enq = G.poser(page, C.rappel(corrige) + construire_prompt_recherche(liste), 600)
    n = len(liste)
    lu_enq = decouper(enq, n)
    manquants = {i: L for i, x in enumerate(liste, 1) if (L := lacunes(x, lu_enq[i]["detail"]))}
    print(f"[gemini] à compléter après l'enquête : {manquants}", flush=True)
    dossiers = dossiers_joueurs(joueurs, liste, lu_enq) if etat not in REFUS else {}
    chiffres = sum(bool(re.search(r"\d", "|".join(l.split("|")[4:7]))) for t in dossiers.values() for l in t.splitlines() if l.count("|") >= 6)
    print(f"[gemini] fiches des absents : {len(dossiers)} matchs, {chiffres} joueurs chiffrés", flush=True)
    for i, t in dossiers.items():
        lu_enq[i]["detail"] += "\n\nFiches des absents\n" + t
    if etat not in REFUS:
        fiches = {i: re.split(r"\n\W*Sources?\s*:", t)[0].splitlines() for i, t in dossiers.items()}
        while len(q := construire_prompt_code(liste, manquants, {i: "\n".join(L) for i, L in fiches.items()})) > C.LIMITE and any(fiches.values()):
            max(fiches.values(), key=len).pop()          # message trop long : on retire d'abord les joueurs qui jouent le moins (fin de fiche)
        etat, verdicts = G.poser(page, q, 600)
        print(f"[gemini] dernier message {len(q)} caractères, réponse {len(verdicts)} ({etat})", flush=True)
    return etat, decouper(verdicts, n), lu_enq, corrige, [{"code": rep, "enquete": enq, "verdicts": verdicts}]


def interroger(listes: list[list[dict]], catalogue: dict | None = None) -> list[dict]:
    """Capture, vidéo et texte complet de chaque conversation gardés dans la session GitHub Actions."""
    G.CAPTURES.mkdir(parents=True, exist_ok=True)
    G.VIDEOS.mkdir(parents=True, exist_ok=True)
    F, version = [], C.provenance()
    with G.sync_playwright() as p:
        nav = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = nav.new_context(viewport={"width": 1440, "height": 1100}, locale="fr-FR", timezone_id="Africa/Douala",
                              record_video_dir=str(G.VIDEOS), record_video_size={"width": 1440, "height": 1100})
        page, joueurs = ctx.new_page(), ctx.new_page()      # deuxième onglet : recherche séparée sur les joueurs absents
        for k, liste in enumerate(listes, 1):
            etat, lu, enq, corrige, textes = "ERREUR", decouper("", len(liste)), decouper("", len(liste)), [], []
            for essai in (1, 2):         # une conversation coupée est refaite une fois
                try:
                    etat, lu, enq, corrige, textes = conversation(page, joueurs, liste)
                    page.screenshot(path=str(G.CAPTURES / f"liste-{k:02d}.png"), full_page=True)
                except Exception as exc:  # une liste en échec n'arrête pas les autres
                    etat = f"ERREUR {type(exc).__name__}"
                sourcee = any(externes(URL.findall(e["detail"])) for e in enq.values())
                if etat in REFUS or (sourcee and any(v.get("verdict") for v in lu.values())):
                    break
                print(f"[gemini] liste {k}, essai {essai} : enquête sans source ou aucun verdict ({etat})", flush=True)
            (G.CAPTURES / f"liste-{k:02d}.json").write_text(json.dumps(textes, ensure_ascii=False, indent=1), encoding="utf-8")
            note = [sum(c["juste"] for c in corrige), len(corrige)]
            fiches = [{**juger(x, lu[i], [], enq[i]["detail"], catalogue), "comprehension": note, "version_archetype": version["commit"]} for i, x in enumerate(liste, 1)]
            print(f"[gemini] liste {k} : code compris {note[0]}/{note[1]}, {sum(len(f['sources']) for f in fiches)} sources, "
                  f"{sum(f['statut'] == 'COMPLET' for f in fiches)}/{len(liste)} complets ; manques : {[(i, f['manques']) for i, f in enumerate(fiches, 1) if f['manques']]}", flush=True)
            F += fiches
            if etat in REFUS:   # refus de Google : on s'arrête, sans contourner
                break
        ctx.close()
        nav.close()
    return F


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--listes", type=int, default=18)
    n = ap.parse_args().listes
    page = G.charger(G.PAGE)
    if not page:
        raise SystemExit("page_verif.json absent ou illisible")
    from verif_pronostic import CATALOGUE
    maintenant, ancien = utc(), G.charger(SORTIE).get("matchs", [])
    a_faire = selection(page, ancien, maintenant, G.charger(CLASSEMENTS).get("matchs"), CATALOGUE)
    par_id = {m.get("match_id"): m for m in page["matchs"]}
    robustes = {m["match_id"]: m for m in G.charger(ROBUSTES).get("a_venir") or []}
    for x in a_faire:
        x["dossier"] = A.dossier(par_id[x["match_id"]], x["pari"], x["classement"], x["pari"]["passages"], page.get("genere_le"))
        x["archetype"] = donnees_archetype(par_id[x["match_id"]], x["pari"], robustes)
    # une liste ne mélange pas deux jours
    listes, jour = [], None
    for x in a_faire:
        if x["date"] != jour or len(listes[-1]) >= TAILLE_LISTE:
            listes.append([])
            jour = x["date"]
        listes[-1].append(x)
    print(f"[gemini] {len(a_faire)} matchs à analyser, {len(listes)} listes, {min(n, len(listes))} pour cette session", flush=True)
    nouveaux = interroger(listes[:n], CATALOGUE) if listes and n > 0 else []
    fiches = {f["match_id"]: f for f in ancien}
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with JOURNAL.open("a", encoding="utf-8") as j:
        for f in nouveaux:
            fiches[f["match_id"]] = f
            if f["statut"] == "COMPLET" and G.date_utc(f["coup_d_envoi_utc"]) > utc():
                j.write(json.dumps(f, ensure_ascii=False) + "\n")
    limite = (maintenant - dt.timedelta(days=7)).isoformat()
    F = sorted((f for f in fiches.values() if f["coup_d_envoi_utc"] >= limite[:19]), key=lambda f: (f["coup_d_envoi_utc"], f["match_id"]))
    resultats(F, page, CATALOGUE)
    controler(F, page, CATALOGUE, utc())
    bilan = A.bilan(BILAN, F, METHODE)
    SORTIE.write_text(json.dumps({"genere_le": utc().isoformat(timespec="seconds"), "restants": len(a_faire) - sum(f["statut"] == "COMPLET" for f in nouveaux),
                                  "cote_min": COTE_MIN, "archetype": C.provenance(), "bilan": bilan, "matchs": F}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
