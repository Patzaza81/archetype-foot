# -*- coding: utf-8 -*-
"""historique_pronostics.json découpé par mois (Patrick, 14/12/2026).

Pourquoi : le fichier unique faisait 57,6 Mo le 14/12/2026 (36 Mo le 14/11) et aurait atteint la limite de 100 Mo de GitHub vers
fin février ; il était en plus réécrit en entier à chaque passage.

Forme : `historique_pronostics/AAAA-MM.json`, une liste de jours {date, matchs} par mois (date du jour), même contenu et même mise
en forme qu'avant (indent=2). La lecture rend la même liste qu'avant : l'ancien fichier unique s'il existe encore, puis les mois
dans l'ordre. L'écriture range chaque jour dans le fichier de son mois, ne réécrit que les mois qui ont changé, puis retire
l'ancien fichier unique (la première écriture fait donc la conversion, sans rien perdre). Aucun fichier de mois n'est jamais
supprimé.

Tout module qui lit ou écrit l'historique passe par `lire` / `ecrire` (ou `lire_ou` quand l'absence vaut une valeur par défaut).
"""
import glob
import json
import os
import re

FICHIER = "historique_pronostics.json"
_MOIS = re.compile(r"\d{4}-\d{2}")


def dossier(fichier=FICHIER):
    """historique_pronostics.json -> historique_pronostics/ (à côté du fichier)."""
    return os.path.splitext(str(fichier))[0]


def fichiers_mois(fichier=FICHIER):
    return sorted(glob.glob(os.path.join(dossier(fichier), "*.json")))


def existe(fichier=FICHIER):
    return os.path.exists(str(fichier)) or bool(fichiers_mois(fichier))


def lire(fichier=FICHIER):
    """Liste des jours, comme l'ancien fichier unique. Absent : FileNotFoundError ; illisible : ValueError (comme json.load)."""
    fichier = str(fichier)
    if not existe(fichier):
        raise FileNotFoundError(fichier)
    jours = []
    for p in ([fichier] if os.path.exists(fichier) else []) + fichiers_mois(fichier):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, list):
            raise ValueError(f"{p} : une liste de jours est attendue")
        jours += d
    return jours


def lire_ou(fichier=FICHIER, defaut=None):
    """Comme `lire`, mais `defaut` si l'historique est absent ou illisible (comportement des anciens lecteurs)."""
    try:
        return lire(fichier)
    except (OSError, ValueError):
        return defaut


def mois_du_jour(jour):
    m = str((jour or {}).get("date") or "")[:7]
    return m if _MOIS.fullmatch(m) else "sans-date"


def _texte(jours):
    return json.dumps(jours, ensure_ascii=False, indent=2)


def ecrire(jours, fichier=FICHIER):
    """Range chaque jour dans le fichier de son mois ; seuls les mois qui changent sont réécrits ; l'ancien fichier unique est
    retiré une fois tout écrit. Retourne la liste des mois réécrits."""
    fichier = str(fichier)
    par_mois = {}
    for j in jours:
        par_mois.setdefault(mois_du_jour(j), []).append(j)
    d = dossier(fichier)
    os.makedirs(d, exist_ok=True)
    ecrits = []
    for m, js in sorted(par_mois.items()):
        p, t = os.path.join(d, f"{m}.json"), _texte(js)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                if f.read() == t:
                    continue
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(t)
        os.replace(tmp, p)
        ecrits.append(m)
    if os.path.exists(fichier):
        os.remove(fichier)
    return ecrits
