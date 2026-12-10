"""Consigne donnée à Gemini et lecture stricte de sa réponse.

Gemini ne rend que des FAITS rapportés par une source ; aucune analyse, aucune prédiction. Tout champ inconnu est
retiré, toute entrée mal formée est écartée avec sa raison : on ne complète jamais une donnée.
"""
from __future__ import annotations

import json
import re
from typing import Any

VERSION_CONSIGNE = 1

CATEGORIES = ("blessure", "suspension", "incertain", "retour", "composition_officielle", "composition_probable",
              "entraineur", "contexte")
STATUTS = ("confirme", "probable", "incertain")   # « introuvable » = collecte sans aucun fait (registre)
COTES = ("domicile", "exterieur")
CHAMPS = ("equipe", "joueur", "categorie", "statut", "detail", "extrait", "source_url", "date_publication", "joueurs")
CATEGORIES_SANS_JOUEUR = ("composition_officielle", "composition_probable", "entraineur", "contexte")

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def consigne(match: dict[str, Any], passage: str, maintenant_iso: str) -> str:
    """Texte envoyé à Gemini pour UN match (les deux équipes en une seule requête : une requête par match)."""
    dom, ext = match["domicile"], match["exterieur"]
    compet = " ".join(str(match.get("competition") or "").split())
    cible = ("Priorité : la COMPOSITION OFFICIELLE si elle est publiée, puis toute absence de dernière minute."
             if passage == "avant_match" else
             "Priorité : blessés, suspendus, joueurs incertains, retours de blessure, changement d'entraîneur.")
    return f"""Tu es un collecteur de faits pour un match de football. Tu ne fais AUCUNE analyse et AUCUNE prédiction.

Match : {dom} (domicile) contre {ext} (extérieur)
Compétition : {compet}
Coup d'envoi : {match.get('coup_d_envoi_utc')} (UTC)
Maintenant : {maintenant_iso} (UTC)

Cherche sur le Web, dans toutes les langues utiles (presse locale des deux clubs, sites officiels des clubs et de la
ligue), les informations publiées AVANT maintenant sur l'effectif de chaque équipe pour CE match.
{cible}

Règles absolues :
- Ne rapporte que ce qu'une page Web dit explicitement. N'invente rien, ne déduis rien, ne complète rien.
- Chaque fait cite l'adresse exacte (URL) de la page qui le dit, et un extrait copié mot pour mot de cette page
  (200 caractères au plus, dans la langue de la page).
- Pas de statistiques (scores, buts, mi-temps, cartons, confrontations), pas de cotes, pas d'avis sur l'effet d'une
  absence.
- Si tu ne trouves rien de fiable, rends une liste vide.

Réponds UNIQUEMENT par un bloc JSON de cette forme :
```json
{{"faits": [
  {{"equipe": "domicile" ou "exterieur",
    "joueur": "nom du joueur" ou null,
    "categorie": une valeur parmi {list(CATEGORIES)},
    "statut": une valeur parmi {list(STATUTS)},
    "detail": "ce que dit la source, en une phrase",
    "extrait": "copie exacte d'un passage de la page",
    "source_url": "https://...",
    "date_publication": "AAAA-MM-JJ" ou null,
    "joueurs": ["noms des titulaires"] (seulement pour une composition) }}
]}}
```"""


def _bloc_json(texte: str) -> str | None:
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", texte, re.S)
    if m:
        return m.group(1)
    debut, fin = texte.find("{"), texte.rfind("}")
    return texte[debut:fin + 1] if 0 <= debut < fin else None


def lire_faits(texte: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None]:
    """(faits valides, entrées écartées avec raison, erreur globale). Erreur globale = réponse illisible."""
    bloc = _bloc_json(texte or "")
    if bloc is None:
        return [], [], "aucun JSON dans la réponse"
    try:
        doc = json.loads(bloc)
    except json.JSONDecodeError:
        return [], [], "JSON invalide"
    brut = doc.get("faits") if isinstance(doc, dict) else None
    if not isinstance(brut, list):
        return [], [], "champ « faits » absent"
    valides, ecartes = [], []
    for e in brut:
        raison = _raison_rejet(e)
        if raison:
            ecartes.append({"entree": e, "raison": raison})
            continue
        f = {k: e.get(k) for k in CHAMPS if k in e}
        f["joueur"] = (str(f.get("joueur")).strip() or None) if f.get("joueur") else None
        if f.get("categorie") not in ("composition_officielle", "composition_probable"):
            f.pop("joueurs", None)
        valides.append(f)
    return valides, ecartes, None


def _raison_rejet(e: Any) -> str | None:
    if not isinstance(e, dict):
        return "entrée non structurée"
    if e.get("equipe") not in COTES:
        return "équipe non précisée (domicile/exterieur)"
    if e.get("categorie") not in CATEGORIES:
        return "catégorie inconnue"
    if e.get("statut") not in STATUTS:
        return "statut inconnu"
    url = str(e.get("source_url") or "")
    if not url.startswith(("http://", "https://")):
        return "source sans URL"
    if e.get("categorie") not in CATEGORIES_SANS_JOUEUR and not e.get("joueur"):
        return "joueur non nommé"
    d = e.get("date_publication")
    if d is not None and not (isinstance(d, str) and _DATE.match(d)):
        return "date de publication illisible"
    j = e.get("joueurs")
    if j is not None and not (isinstance(j, list) and all(isinstance(x, str) for x in j)):
        return "liste de joueurs illisible"
    return None
