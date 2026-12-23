# -*- coding: utf-8 -*-
"""Classement et écart de points de chaque match, pour TOUTES les pages (demande de Patrick, 23/12/2026) : rang, points et matchs joués des deux équipes.
Source unique : le tableau de classement Matchendirect de la compétition (`cache_classement.json`, écrit par precalcul.py). Rien n'est recalculé : le rang est la ligne du tableau.
Affichage seulement : n'entre dans aucun moteur, aucune probabilité, aucune sélection.
Anti-fuite : un classement n'est écrit que s'il a été relevé AVANT le coup d'envoi ; ensuite la dernière version d'avant-match reste gelée.
Équipe absente du tableau (nom exact), coupe sans tableau, points illisibles : aucune entrée, jamais une valeur inventée.
Sortie : data/classements_matchs.json, clé = match_id (lu par af-classement.js)."""
import datetime, json, os

RACINE = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(RACINE, "data", "classements_matchs.json")
CACHE = os.path.join(RACINE, "cache_classement.json")
JOURS_GARDES = 14       # poids du fichier pour le téléphone seulement : les pages montrent les matchs de la semaine passée et à venir


def _net(x): return " ".join(str(x or "").split())


def _instant(x):
    try: t = datetime.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except ValueError: return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _lire(chemin):
    try:
        with open(chemin, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def ligne(tableau, equipe):
    """[rang, points, matchs joués] de l'équipe dans le tableau (nom exact, une seule ligne), sinon None."""
    nom = _net(equipe).casefold()
    L = [(i, t) for i, t in enumerate(tableau, 1) if isinstance(t, dict) and nom and _net(t.get("equipe")).casefold() == nom]
    if len(L) != 1: return None
    i, t = L[0]
    return [i, t["pts"], t["j"]] if type(t.get("pts")) is int and type(t.get("j")) is int else None


def entree(match, cache):
    """Entrée d'un match, ou None. Le classement doit avoir été relevé avant le coup d'envoi."""
    c = cache.get(_net(match.get("competition")).lower()) or {}
    releve, ko = _instant(c.get("horodatage")), _instant(match.get("coup_d_envoi_utc"))
    if not releve or not ko or releve >= ko or not isinstance(c.get("resultat"), list): return None
    dom, ext = ligne(c["resultat"], match.get("domicile")), ligne(c["resultat"], match.get("exterieur"))
    if not dom or not ext: return None
    return {"d": _net(match["domicile"]), "e": _net(match["exterieur"]), "c": _net(match["competition"]), "ko": match["coup_d_envoi_utc"],
            "dom": dom, "ext": ext, "n": len(c["resultat"]), "au": c["horodatage"][:10]}


def coupe(match):
    """Match de coupe : pas de classement commun, mais la division des deux équipes (Patrick, 23/12/2026 ; ecart_division.py). None sinon."""
    q = match.get("ecart_division")
    if not q or not q.get("dom") or not q.get("ext"): return None
    return {"d": _net(match["domicile"]), "e": _net(match["exterieur"]), "c": _net(match["competition"]), "ko": match["coup_d_envoi_utc"],
            "div": [q["dom"], q["ext"]], "ch": q["championnats"]}


def construire(matchs, cache, ancien=None, aujourdhui=None):
    jour = aujourdhui or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    limite = (datetime.date.fromisoformat(jour) - datetime.timedelta(days=JOURS_GARDES)).isoformat()
    out = {k: v for k, v in ((ancien or {}).get("matchs") or {}).items() if v["ko"][:10] >= limite}
    for x in matchs:
        if not x.get("match_id") or str(x.get("coup_d_envoi_utc") or "")[:10] < limite: continue
        e = entree(x, cache) or coupe(x)
        if e: out[str(x["match_id"])] = e
    return {"genere_le": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "matchs": dict(sorted(out.items()))}


def main():
    from pat_selection.suivi import charger_archive
    d = construire(charger_archive().values(), _lire(CACHE), _lire(SORTIE))
    with open(SORTIE, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({"matchs_avec_classement": len(d["matchs"])}), os.path.getsize(SORTIE), "octets")


if __name__ == "__main__": main()
