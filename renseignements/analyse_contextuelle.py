"""Rapport factuel indépendant par match et par marché.

Ne calcule aucune probabilité et ne modifie aucun moteur. Les verdicts statistiques sont
repris tels quels de page_verif.json. Les faits externes ne sont utilisés que s'ils ont
été vérifiés et collectés avant le coup d'envoi.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

PAGE_VERDICT = Path("data/verif_pronostics/page_verif.json")
PAGE_FOTMOB = Path("data/renseignements/fotmob/page.json")
DOSSIER_FAITS = Path("data/renseignements")
SORTIE = Path("data/renseignements/analyse_contextuelle.json")
COTE_MIN_ALTERNATIVE = 1.23


def _json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _date_iso(value: str | None) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def faits_verifies(match_id: str, date_match: str, coup: str, dossier: Path = DOSSIER_FAITS) -> list[dict]:
    """Faits explicitement vérifiés, reliés au match et consultés avant son coup d'envoi."""
    sortie = []
    debut = dt.date.fromisoformat(date_match) - dt.timedelta(days=2)
    fin = dt.date.fromisoformat(date_match) + dt.timedelta(days=1)
    for fichier in sorted(Path(dossier).glob("????-??-??.jsonl")):
        try:
            jour = dt.date.fromisoformat(fichier.stem)
        except ValueError:
            continue
        if not debut <= jour <= fin:
            continue
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            try:
                fait = json.loads(ligne)
            except ValueError:
                continue
            if fait.get("type") != "fait" or str(fait.get("match_id")) != str(match_id):
                continue
            if not fait.get("transmissible") or (fait.get("verification") or {}).get("resultat") != "verifie":
                continue
            consulte = _date_iso(fait.get("consulte_le"))
            coup_dt = _date_iso(coup)
            if not consulte or not coup_dt or consulte >= coup_dt:
                continue
            sortie.append({k: fait.get(k) for k in (
                "equipe", "equipe_cote", "joueur", "categorie", "statut_annonce",
                "detail", "extrait", "source_url", "date_publication", "consulte_le"
            )})
    sortie.sort(key=lambda x: (x.get("equipe") or "", x.get("categorie") or "", x.get("joueur") or ""))
    return sortie


def _marches(obj: Any) -> list[dict]:
    """Extrait sans transformation les marchés présents dans la page officielle de vérification."""
    trouves: list[dict] = []
    vus: set[tuple] = set()

    def parcourir(x: Any) -> None:
        if isinstance(x, dict):
            if x.get("marche") and x.get("libelle"):
                cle = (str(x.get("marche")), str(x.get("libelle")), str(x.get("cote")))
                if cle not in vus:
                    vus.add(cle)
                    trouves.append(x)
            for v in x.values():
                parcourir(v)
        elif isinstance(x, list):
            for v in x:
                parcourir(v)

    parcourir(obj)
    return trouves


def _statut_marche(p: dict) -> str:
    verdict = str(p.get("verdict") or "").upper()
    if verdict == "TIENT":
        return "RETENU_STATISTIQUEMENT"
    if verdict == "TIENT AVEC RÉSERVE":
        return "A_SURVEILLER"
    if verdict == "NE TIENT PAS":
        return "NON_RETENU"
    return "SANS_VERDICT"


def construire(page_verdict: dict, page_fotmob: dict | None = None, dossier_faits: Path = DOSSIER_FAITS,
               maintenant: dt.datetime | None = None) -> dict:
    page_fotmob = page_fotmob or {}
    fotmob = page_fotmob.get("matchs") or {}
    maintenant = maintenant or dt.datetime.now(dt.timezone.utc)
    rapports = []
    for match in page_verdict.get("matchs") or []:
        if match.get("statut") != "a_venir":
            continue
        mid = str(match.get("match_id") or "")
        if not mid:
            continue
        coup = match.get("coup_d_envoi_utc") or ""
        faits = faits_verifies(mid, match.get("date") or maintenant.date().isoformat(), coup, dossier_faits)
        fm = fotmob.get(mid) or {}
        categories = match.get("categories") or []
        if isinstance(categories, dict):
            categories = categories.get("paris") or []
        marches_categories = _marches(categories)
        cles_categories = {(str(p.get("marche")), str(p.get("libelle")), str(p.get("cote"))) for p in marches_categories}
        marches = _marches([match.get("paris") or {}, categories])
        detail_marches = []
        for p in marches:
            cle = (str(p.get("marche")), str(p.get("libelle")), str(p.get("cote")))
            cote = p.get("cote")
            try:
                cote_num = float(cote)
            except (TypeError, ValueError):
                cote_num = None
            detail_marches.append({
                "marche": p.get("marche"), "libelle": p.get("libelle"), "cote": cote,
                "taux_observe": p.get("taux"), "verdict_statistique": p.get("verdict"),
                "statut": _statut_marche(p),
                "xg": p.get("lecture_xg"),
                "cote_admissible_alternative": cote_num is not None and cote_num >= COTE_MIN_ALTERNATIVE,
                "source_categories": cle in cles_categories,
            })
        alternatives = [p for p in detail_marches if p["source_categories"]
                        and p["statut"] == "RETENU_STATISTIQUEMENT" and p["cote_admissible_alternative"]]
        alternatives.sort(key=lambda p: (float(p.get("taux_observe") or 0), float(p.get("cote") or 0)), reverse=True)
        rapports.append({
            "match_id": mid, "date": match.get("date"), "coup_d_envoi_utc": coup,
            "competition": match.get("competition"), "domicile": match.get("domicile"),
            "exterieur": match.get("exterieur"), "statut_match": match.get("statut"),
            "faits_verifies": faits,
            "fotmob": {k: fm.get(k) for k in ("consulte_le", "type_composition", "fournisseur", "lien", "equipes")},
            "couverture_contextuelle": "FAITS_VERIFIES" if faits else "AUCUN_FAIT_VERIFIE",
            "marches": detail_marches,
            "alternatives_disponibles": alternatives,
            "limite": "Le statut statistique ne tient pas encore compte d'un effet tactique quantifié des absences. Aucune donnée manquante n'est supposée."
        })
    return {
        "genere_le": maintenant.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_statistique": "data/verif_pronostics/page_verif.json",
        "source_absences_compositions": "FotMob (page publique) et registre des faits vérifiés",
        "cote_min_alternative": COTE_MIN_ALTERNATIVE,
        "moteurs_modifies": False,
        "matchs": rapports,
    }


def main() -> int:
    page = _json(PAGE_VERDICT)
    if not page:
        raise SystemExit("page_verif.json absent ou illisible : rapport non produit")
    rapport = construire(page, _json(PAGE_FOTMOB))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SORTIE.with_suffix(".tmp")
    tmp.write_text(json.dumps(rapport, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(SORTIE)
    print(f"[analyse-contextuelle] {len(rapport['matchs'])} matchs, "
          f"{sum(len(m['faits_verifies']) for m in rapport['matchs'])} faits vérifiés, "
          f"{sum(len(m['marches']) for m in rapport['matchs'])} marchés examinés.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
