# -*- coding: utf-8 -*-
"""Confrontations directes (H2H) de chaque match, pour TOUTES les pages (demande de Patrick, 02/01/2027).
Source : l'onglet « FàF » de la page Matchendirect du match (« Confrontations entre les deux équipes »), toutes saisons et toutes compétitions.
Pourquoi plusieurs passages : Matchendirect prépare cet onglet à la première visite ; cette première réponse ne contient pas le tableau. L'ancienne lecture
(cache_h2h.py) ne passait qu'une fois et gardait ce vide 4 jours : 428 matchs sur 512 vides le 02/01/2027.
Règle : tableau absent = « pas encore lu » (repris aux passages suivants puis à l'exécution suivante), jamais enregistré comme une lecture réussie.
Affichage seulement : aucun moteur, aucune probabilité, aucune sélection ne lit ce fichier. Seules les rencontres jouées AVANT le jour du match sont gardées.
Sortie : data/confrontations.json, clé = match_id (lu par af-confrontations.js et distributeur/suivi.py) ; h = [[date, 1 si l'équipe qui reçoit aujourd'hui recevait,
ses buts, les buts de l'autre], …], de la plus récente à la plus ancienne."""
import concurrent.futures as cf
import datetime, json, os, re, sys, time

from bs4 import BeautifulSoup

RACINE = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(RACINE, "data", "confrontations.json")
NB_MAX = 10             # règle de Patrick (06/11/2026) : au plus les 10 dernières confrontations, pas de minimum
JOURS_GARDES = 14       # comme data/classements_matchs.json : les pages montrent la semaine passée et les matchs à venir
ESSAIS_MATCH_JOUE = 3   # un match déjà joué dont la page reste sans tableau n'est plus redemandé après 3 exécutions (un match à venir l'est toujours)
RELIRE_APRES_H = 72     # une lecture réussie est refaite après 3 jours si le match n'est pas commencé
PASSAGES, PAUSE, LECTEURS = 4, 45, 4
SCORE = re.compile(r"^(.+?)\s+(\d{1,2})\s*-\s*(\d{1,2})\s+(.+)$")


def _net(x): return " ".join(str(x or "").split())


def _date(t):
    m = re.fullmatch(r"(\d{2})\.(\d{2})\.(\d{2})", _net(t))
    if not m: return None
    j, mo, a = map(int, m.groups())
    try: return datetime.date((2000 if a < 70 else 1900) + a, mo, j).isoformat()
    except ValueError: return None


def lire_page(html, domicile, exterieur, jour):
    """Confrontations de la page, ou None si le tableau n'y est pas (page pas encore préparée, ou aucune rencontre connue du site)."""
    titre = next((h for h in BeautifulSoup(html, "html.parser").find_all("h3") if _net(h.get_text()) == "Confrontations entre les deux équipes"), None)
    suite = titre.find_next(["table", "h2", "h3"]) if titre else None
    if suite is None or suite.name != "table": return None
    d, e, out = _net(domicile).casefold(), _net(exterieur).casefold(), []
    for tr in suite.find_all("tr"):
        C = [_net(td.get_text(" ", strip=True)) for td in tr.find_all("td")]
        quand = _date(C[0]) if len(C) >= 2 else None
        m = SCORE.match(C[1]) if quand else None
        if not m or quand >= jour: continue
        a, ba, bb, b = m.group(1).casefold(), int(m.group(2)), int(m.group(3)), m.group(4).casefold()
        if (a, b) == (d, e): out.append([quand, 1, ba, bb])
        elif (a, b) == (e, d): out.append([quand, 0, bb, ba])
        # autre nom d'équipe : la rencontre est ignorée, jamais devinée
    return sorted(out, key=lambda x: x[0], reverse=True)[:NB_MAX]


def _instant(x):
    try: t = datetime.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except ValueError: return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def a_lire(x, ancien, maintenant):
    if not x.get("match_id") or not x.get("url_match"): return False
    v = ancien.get(str(x["match_id"]))
    ko = _instant(x.get("coup_d_envoi_utc"))
    if not v or not v.get("h"): return not v or v.get("essais", 0) < ESSAIS_MATCH_JOUE or bool(ko and ko > maintenant)
    lu = _instant(v.get("lu"))
    return bool(ko and lu and ko > maintenant and maintenant - lu > datetime.timedelta(hours=RELIRE_APRES_H))


def construire(matchs, ancien=None, maintenant=None, telecharger=None, passages=PASSAGES, pause=PAUSE):
    """-> (document, bilan). telecharger(url) renvoie le HTML ; une erreur laisse le match « pas encore lu »."""
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc)
    if telecharger is None:
        import scraper_details
        telecharger = scraper_details.fetch_html
    limite = (maintenant.date() - datetime.timedelta(days=JOURS_GARDES)).isoformat()
    avant = {k: v for k, v in ((ancien or {}).get("matchs") or {}).items() if v["ko"][:10] >= limite}
    M = {str(x["match_id"]): x for x in matchs if x.get("match_id") and str(x.get("coup_d_envoi_utc") or "")[:10] >= limite}
    out, reste, erreurs = dict(avant), [k for k, x in M.items() if a_lire(x, avant, maintenant)], {}
    demandes = len(reste)

    def un(k):
        x = M[k]
        try: return k, lire_page(telecharger(x["url_match"] + "?p=face-a-face"), x["domicile"], x["exterieur"], x["date"]), None
        except Exception as err: return k, None, f"{type(err).__name__}: {err}"      # noté au bilan, repris au passage suivant

    for p in range(passages):
        if not reste: break
        if p and pause: time.sleep(pause)
        encore = []
        with cf.ThreadPoolExecutor(LECTEURS) as ex:
            for k, h, err in ex.map(un, reste):
                if err: erreurs[k] = err
                else: erreurs.pop(k, None)
                if h is None: encore.append(k); continue
                x = M[k]
                out[k] = {"d": _net(x["domicile"]), "e": _net(x["exterieur"]), "c": _net(x["competition"]), "ko": x["coup_d_envoi_utc"], "h": h, "lu": maintenant.isoformat(timespec="minutes")}
        print(f"passage {p + 1} : {len(reste) - len(encore)} lus, {len(encore)} sans tableau", flush=True)
        reste = encore
    for k in reste:                 # aucun tableau : le match est connu, sans confrontation ; il sera redemandé à la prochaine exécution
        if k not in erreurs and not (out.get(k) or {}).get("h"):
            x = M[k]; out[k] = {"essais": (avant.get(k) or {}).get("essais", 0) + 1, "d": _net(x["domicile"]), "e": _net(x["exterieur"]), "c": _net(x["competition"]), "ko": x["coup_d_envoi_utc"], "h": []}
    doc = {"genere_le": maintenant.isoformat(timespec="seconds"), "matchs": dict(sorted(out.items()))}
    return doc, {"demandes": demandes, "avec_confrontations": sum(bool(v["h"]) for v in out.values()), "sans_tableau": len(reste) - len(erreurs), "erreurs": len(erreurs), "total": len(out),
                 "exemples_erreurs": list(erreurs.values())[:3]}


def main():
    from pat_selection.suivi import charger_archive
    try:
        with open(SORTIE, encoding="utf-8") as f: ancien = json.load(f)
    except FileNotFoundError: ancien = {}
    doc, bilan = construire(charger_archive().values(), ancien)
    with open(SORTIE, "w", encoding="utf-8") as f: json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(bilan, ensure_ascii=False), os.path.getsize(SORTIE), "octets")
    if bilan["demandes"] and bilan["erreurs"] * 2 > bilan["demandes"]: sys.exit("plus de la moitié des pages n'ont pas pu être lues")


if __name__ == "__main__": main()
