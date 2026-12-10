"""Appel à l'API Gemini avec la recherche Google (« grounding »), par HTTP simple (`requests`, déjà utilisé partout).

Aucune bibliothèque Google, aucune facturation : la clé vient du secret GEMINI_API_KEY d'un projet SANS facturation
(décision de Patrick du 10/12/2026). Un refus de quota (HTTP 429) lève `QuotaEpuise` : l'appelant s'arrête, il ne
réessaie jamais en boucle et ne change jamais de modèle.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import requests

URL_API = "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"
VARIABLE_CLE = "GEMINI_API_KEY"


class ErreurGemini(Exception):
    """Réponse inutilisable (erreur HTTP autre que le quota, réponse vide ou bloquée)."""


class QuotaEpuise(ErreurGemini):
    """HTTP 429 : quota gratuit atteint. On s'arrête pour la journée."""


@dataclass
class Reponse:
    texte: str
    sources: list[dict[str, str]] = field(default_factory=list)     # [{"uri": ..., "titre": ...}] (ancrage Google)
    recherches: list[str] = field(default_factory=list)            # requêtes Google lancées par Gemini
    brut: dict[str, Any] = field(default_factory=dict)


def cle_api() -> str | None:
    cle = (os.environ.get(VARIABLE_CLE) or "").strip()
    return cle or None


def corps_requete(prompt: str) -> dict[str, Any]:
    return {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0},
    }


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


def appeler(prompt: str, cle: str, modele: str, delai: float = 120, session: Any = None) -> Reponse:
    """Un appel = une requête comptée dans le quota du jour (le compteur est tenu par l'appelant, AVANT l'appel)."""
    if not cle:
        raise ErreurGemini("clé API absente")
    http = session or requests
    try:
        r = http.post(URL_API.format(modele=modele), json=corps_requete(prompt),
                      headers={"x-goog-api-key": cle, "Content-Type": "application/json"}, timeout=delai)
    except requests.RequestException as e:
        raise ErreurGemini(f"réseau : {type(e).__name__}") from e
    if r.status_code == 429:
        raise QuotaEpuise("HTTP 429 : quota gratuit atteint")
    if r.status_code != 200:
        # Le message d'erreur de Google ne contient pas la clé ; on n'en garde que le début.
        raise ErreurGemini(f"HTTP {r.status_code} : {r.text[:300]}")
    try:
        donnees = r.json()
    except ValueError as e:
        raise ErreurGemini("réponse non JSON") from e
    return lire_reponse(donnees)
