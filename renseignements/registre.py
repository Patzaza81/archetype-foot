"""Registre des renseignements : `data/renseignements/AAAA-MM-JJ.jsonl` (date du match), en AJOUT seulement.

Une ligne « collecte » par requête Gemini (même sans résultat), une ligne « fait » par fait rapporté. Rien n'est
jamais réécrit ni supprimé : une information du matin et son démenti du soir restent tous les deux, chacun avec son
heure de consultation. Le compteur du quota gratuit est dans `data/renseignements/quota.json`.
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
from typing import Any, Iterator
from zoneinfo import ZoneInfo

DOSSIER = Path("data/renseignements")


def fichier_du_jour(date_match: str, dossier: Path = DOSSIER) -> Path:
    return Path(dossier) / f"{date_match}.jsonl"


def ajouter(lignes: list[dict[str, Any]], date_match: str, dossier: Path = DOSSIER) -> None:
    if not lignes:
        return
    f = fichier_du_jour(date_match, dossier)
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as sortie:
        for l in lignes:
            sortie.write(json.dumps(l, ensure_ascii=False, sort_keys=True) + "\n")


def lire(date_match: str, dossier: Path = DOSSIER) -> Iterator[dict[str, Any]]:
    f = fichier_du_jour(date_match, dossier)
    if not f.exists():
        return
    with open(f, encoding="utf-8") as entree:
        for l in entree:
            l = l.strip()
            if l:
                yield json.loads(l)


def deja_collecte(match_id: str, passage: str, date_match: str, dossier: Path = DOSSIER) -> bool:
    """Une collecte réussie ou sans résultat compte ; un échec (quota, erreur) n'empêche pas de réessayer plus tard."""
    return any(l.get("type") == "collecte" and l.get("match_id") == match_id and l.get("passage") == passage
               and l.get("resultat") in ("ok", "introuvable") for l in lire(date_match, dossier))


class Quota:
    """Compteur de requêtes du jour, dans le fuseau où Google remet le quota à zéro (Pacifique)."""

    def __init__(self, plafond: int, fuseau: str, dossier: Path = DOSSIER):
        self.plafond, self.fuseau, self.fichier = int(plafond), fuseau, Path(dossier) / "quota.json"

    def _jour(self, maintenant: datetime.datetime) -> str:
        return maintenant.astimezone(ZoneInfo(self.fuseau)).date().isoformat()

    def _etat(self, maintenant: datetime.datetime) -> dict[str, Any]:
        jour = self._jour(maintenant)
        try:
            etat = json.loads(self.fichier.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            etat = {}
        if etat.get("jour") != jour:
            etat = {"jour": jour, "requetes": 0, "quota_atteint": False}
        return etat

    def restantes(self, maintenant: datetime.datetime) -> int:
        e = self._etat(maintenant)
        return 0 if e.get("quota_atteint") else max(0, self.plafond - e["requetes"])

    def compter(self, maintenant: datetime.datetime, quota_atteint: bool = False, limite_google: str | None = None) -> None:
        e = self._etat(maintenant)
        if limite_google:
            e["limite_google"] = limite_google      # valeur réelle du quota, lue dans le refus de Google
        if quota_atteint:
            e["quota_atteint"] = True
        else:
            e["requetes"] += 1
        e["plafond"] = self.plafond
        self.fichier.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.fichier.with_suffix(".tmp")
        tmp.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.fichier)
