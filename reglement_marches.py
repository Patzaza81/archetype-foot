"""Règlement d'un marché (WIN / LOSS / None) avec le même règlement que le reste du pipeline.

Repris tel quel de l'ancien `suivi_tickets.evaluateur_defaut` (supprimé le 15/12/2026 avec l'ancien générateur de tickets, décision de
Patrick) : il sert encore à `archive_indices.py` et à `selection_adaptative.py`.
Ordre : nom tel quel -> clé moteur convertie -> libellé d'affichage connu. Rien de reconnu -> None (jamais compté perdu par défaut)."""
from __future__ import annotations

import re
from typing import Callable

RE_HANDICAP3 = re.compile(r"^handicap3_domicile_(-?\d+(?:\.\d+)?)_(1|X|2)$")
LIBELLE_SUR = re.compile(r"^(1x2 - [1x2]|double chance - (1x|x2|12)|btts - (oui|non)|(plus|moins) de \d+(\.\d+)? buts)$")


def evaluateur_defaut() -> Callable[[str, int, int], str | None]:
    try:
        from archetype_model.learning.reglement import evaluer_marche
    except Exception:
        return lambda marche, h, a: None
    try:
        from branchement_moteur import nom_canonique
    except Exception:
        nom_canonique = lambda x: None  # noqa: E731
    try:
        from journal.journal_memoire import evaluer_marche as evaluer_libelle
    except Exception:
        evaluer_libelle = None
    try:
        from moteur_v3.markets import gagne as gagne_v3
    except Exception:
        gagne_v3 = None
    from selection_adaptative import norm

    def ev(marche: str, h: int, a: int) -> str | None:
        # « handicap3_domicile_{t}_{issue} » (handicap à 3 choix) = clé V3 « handicap_{-t}_{issue} », réglée par la V3 elle-même.
        m3 = RE_HANDICAP3.match(marche or "")
        if m3 and gagne_v3:
            r = gagne_v3(f"handicap_{-float(m3.group(1)):g}_{m3.group(2)}", h, a)
            return None if r is None else ("WIN" if r else "LOSS")
        for nom in (marche, nom_canonique(marche)):
            if not nom:
                continue
            try:
                statut = evaluer_marche(nom, h, a).statut
            except Exception:
                continue
            if statut in ("WIN", "LOSS"):
                return statut
        # Liste blanche : le règlement par libellé du Journal est trop permissif ; seuls les libellés d'affichage connus.
        if evaluer_libelle and LIBELLE_SUR.match(norm(marche).lower()):
            try:
                ok = evaluer_libelle(marche, h, a)
            except Exception:
                ok = None
            if ok is not None:
                return "WIN" if ok else "LOSS"
        return None
    return ev
