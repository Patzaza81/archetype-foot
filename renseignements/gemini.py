"""Appel à l'API Gemini avec la recherche Google (« grounding »), par HTTP simple (`requests`, déjà utilisé partout).

Aucune bibliothèque Google, aucune facturation : la clé vient du secret GEMINI_API_KEY d'un projet SANS facturation
(décision de Patrick du 10/12/2026). Un refus de quota (HTTP 429) lève `QuotaEpuise`, qui dit si c'est le quota de la
MINUTE (on attend le délai donné par Google, une seule fois) ou celui du JOUR (on s'arrête). Jamais d'essais en boucle,
jamais de changement de modèle.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

import requests

URL_API = "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"
URL_MODELES = "https://generativelanguage.googleapis.com/v1beta/models"
VARIABLE_CLE = "GEMINI_API_KEY"


class ErreurGemini(Exception):
    """Réponse inutilisable (erreur HTTP autre que le quota, réponse vide ou bloquée)."""


class ErreurConfiguration(ErreurGemini):
    """HTTP 400, 401, 403 ou 404 : modèle retiré, clé refusée, requête refusée. Toutes les requêtes suivantes
    échoueraient de la même façon : on arrête le passage (constat du 11/12/2026 : « gemini-2.5-flash is no longer
    available to new users »)."""


class QuotaEpuise(ErreurGemini):
    """HTTP 429. `par_minute` : refus du quota par minute (on peut attendre `attente` secondes) ; sinon quota du jour
    ou cause inconnue (on s'arrête). `limite` : la valeur du quota annoncée par Google (pour régler le plafond)."""

    def __init__(self, message: str, par_minute: bool = False, attente: float | None = None, limite: str | None = None):
        super().__init__(message)
        self.par_minute, self.attente, self.limite = par_minute, attente, limite


def lire_refus_quota(texte: str) -> QuotaEpuise:
    """Lit le corps d'un HTTP 429 de Google (détails QuotaFailure et RetryInfo). Dans le doute : quota du jour."""
    try:
        erreur = json.loads(texte).get("error") or {}
        details, message = erreur.get("details") or [], str(erreur.get("message") or "")
    except (ValueError, AttributeError):
        details, message = [], str(texte or "")
    ids, limite, attente = [], None, None
    for d in details:
        if not isinstance(d, dict):
            continue
        for v in d.get("violations") or []:
            ids.append(str(v.get("quotaId") or ""))
            limite = limite or (str(v["quotaValue"]) if v.get("quotaValue") is not None else None)
        m = re.match(r"^\s*([\d.]+)s\s*$", str(d.get("retryDelay") or ""))
        if m:
            attente = float(m.group(1))
    par_jour = any("PerDay" in i for i in ids)
    par_minute = not par_jour and any("PerMinute" in i for i in ids)
    nature = "par jour" if par_jour else "par minute" if par_minute else "inconnu"
    texte_refus = f"HTTP 429 : quota {nature}" + (f" (limite Google : {limite})" if limite else "")
    if message:
        texte_refus += " ; Google : " + " ".join(message.split())[:400]       # le message exact, jamais la clé
    return QuotaEpuise(texte_refus, par_minute=par_minute, attente=attente, limite=limite)


@dataclass
class Reponse:
    texte: str
    sources: list[dict[str, str]] = field(default_factory=list)     # [{"uri": ..., "titre": ...}] (ancrage Google)
    recherches: list[str] = field(default_factory=list)            # requêtes Google lancées par Gemini
    brut: dict[str, Any] = field(default_factory=dict)


def cle_api() -> str | None:
    cle = (os.environ.get(VARIABLE_CLE) or "").strip()
    return cle or None


def corps_requete(prompt: str, recherche: bool = True) -> dict[str, Any]:
    corps = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}}
    if recherche:
        corps["tools"] = [{"google_search": {}}]
    return corps


def lire_reponse(donnees: dict[str, Any]) -> Reponse:
    """Extrait le texte et l'ancrage d'une réponse generateContent. Les parties « pensée » sont ignorées."""
    candidats = donnees.get("candidates") or []
    if not candidats:
        raison = (donnees.get("promptFeedback") or {}).get("blockReason") or "aucun candidat"
        raise ErreurGemini(f"réponse vide : {raison}")
    c = candidats[0]
    parties = ((c.get("content") or {}).get("parts")) or []
    texte = "".join(p.get("text", "") for p in parties if isinstance(p, dict) and not p.get("thought"))
    if not texte.strip():
        raise ErreurGemini(f"réponse sans texte (finishReason={c.get('finishReason')})")
    meta = c.get("groundingMetadata") or {}
    sources = []
    for ch in meta.get("groundingChunks") or []:
        web = (ch or {}).get("web") or {}
        if web.get("uri"):
            sources.append({"uri": web["uri"], "titre": web.get("title") or ""})
    return Reponse(texte=texte, sources=sources, recherches=list(meta.get("webSearchQueries") or []), brut=donnees)


def appeler(prompt: str, cle: str, modele: str, delai: float = 120, session: Any = None,
            recherche: bool = True) -> Reponse:
    """Un appel = une requête comptée dans le quota du jour (le compteur est tenu par l'appelant, AVANT l'appel)."""
    if not cle:
        raise ErreurGemini("clé API absente")
    http = session or requests
    try:
        r = http.post(URL_API.format(modele=modele), json=corps_requete(prompt, recherche),
                      headers={"x-goog-api-key": cle, "Content-Type": "application/json"}, timeout=delai)
    except requests.RequestException as e:
        raise ErreurGemini(f"réseau : {type(e).__name__}") from e
    if r.status_code == 429:
        raise lire_refus_quota(r.text)
    if r.status_code != 200:
        # Le message d'erreur de Google ne contient pas la clé ; on n'en garde que le début.
        classe = ErreurConfiguration if r.status_code in (400, 401, 403, 404) else ErreurGemini
        raise classe(f"HTTP {r.status_code} : {r.text[:300]}")
    try:
        donnees = r.json()
    except ValueError as e:
        raise ErreurGemini("réponse non JSON") from e
    return lire_reponse(donnees)


def lister_modeles(cle: str, delai: float = 30, session: Any = None) -> list[str]:
    """Modèles accessibles à la clé qui savent générer du texte (sans le préfixe « models/»). Cette liste ne consomme
    aucune requête de génération."""
    http = session or requests
    noms, jeton = [], None
    for _ in range(20):
        params = {"pageSize": 1000, **({"pageToken": jeton} if jeton else {})}
        try:
            r = http.get(URL_MODELES, params=params, headers={"x-goog-api-key": cle}, timeout=delai)
        except requests.RequestException as e:
            raise ErreurGemini(f"réseau : {type(e).__name__}") from e
        if r.status_code != 200:
            raise ErreurGemini(f"HTTP {r.status_code} : {r.text[:300]}")
        d = r.json()
        for m in d.get("models") or []:
            if "generateContent" in (m.get("supportedGenerationMethods") or []):
                noms.append(str(m.get("name", "")).removeprefix("models/"))
        jeton = d.get("nextPageToken")
        if not jeton:
            break
    return sorted(set(n for n in noms if n))
