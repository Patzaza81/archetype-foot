"""Table « compétition d'ARCHETYPE → championnat FotMob » (`config/fotmob.json`, clé `ligues`).

Construite une fois, puis à refaire quand de nouvelles compétitions apparaissent :
1. catalogue des championnats FotMob (identifiants du plan du site `sitemap/en/leagues/*.xml` et de la table
   `TournamentPrefixes` de la page d'accueil) : nom, pays, équipes de la saison, une page par championnat ;
2. pour chaque compétition de `page_verif.json`, le championnat FotMob DU MÊME PAYS (`PAYS`) qui contient le plus
   de ses équipes.
   Note = équipes reconnues / racine(nos équipes × équipes du championnat), pour écarter coupes et amicaux. Retenu
   seulement si au moins 60 % de ses équipes (et au moins 3, ou toutes s'il y en a moins) y sont, et si le second
   championnat est noté nettement plus bas (`MARGE`) : sinon la compétition reste sans correspondance.

    python -m renseignements.fotmob_ligues --catalogue chemin/catalogue.json   # réutilise un catalogue déjà lu
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from renseignements import fotmob as FM

SEUIL_NOMS = 0.85
MARGE = 0.05
# Pays d'ARCHETYPE (avant « : ») -> code pays de FotMob. Un championnat d'un autre pays n'est jamais retenu ; un pays
# absent de cette table : aucune correspondance automatique.
PAYS = {"Albanie": "ALB", "Algérie": "ALG", "Allemagne": "GER", "Andorre": "AND", "Angleterre": "ENG",
        "Arabie Saoudite": "KSA", "Argentine": "ARG", "Arménie": "ARM", "Autriche": "AUT", "Azerbaïdjan": "AZE",
        "Bahreïn": "BHR", "Belgique": "BEL", "Bolivie": "BOL", "Bosnie-Herzégovine": "BIH", "Botswana": "BOT",
        "Brésil": "BRA", "Bulgarie": "BUL", "Cambodge": "CAM", "Chili": "CHI", "Chypre": "CYP", "Colombie": "COL",
        "Corée du Sud": "KOR", "Croatie": "CRO", "Danemark": "DEN", "Espagne": "ESP", "Etats-Unis": "USA",
        "Europe": "INT", "France": "FRA", "Grèce": "GRE", "Hongrie": "HUN", "Inde": "IND", "Indonésie": "IDN",
        "Iraq": "IRQ", "Irlande du Nord": "NIR", "Israël": "ISR", "Italie": "ITA", "Jamaïque": "JAM", "Japon": "JPN",
        "Jordanie": "JOR", "Kenya": "KEN", "Kosovo": "KVX", "Koweït": "KUW", "Liban": "LBN", "Luxembourg": "LUX",
        "Monténégro": "MNE", "Nicaragua": "NCA", "Nigeria": "NGA", "Norvège": "NOR", "Oman": "OMA", "Ouganda": "UGA",
        "Ouzbékistan": "UZB", "Panama": "PAN", "Paraguay": "PAR", "Pays de Galles": "WAL", "Pays-Bas": "NED",
        "Philippines": "PHI", "Pologne": "POL", "Portugal": "POR", "Pérou": "PER", "Qatar": "QAT", "Roumanie": "ROU",
        "Russie": "RUS", "République Tchèque": "CZE", "Serbie": "SRB", "Slovaquie": "SVK", "Slovénie": "SVN",
        "Suisse": "SUI", "Thaïlande": "THA", "Turquie": "TUR", "Ukraine": "UKR", "Uruguay": "URU", "Venezuela": "VEN",
        "Viêt-Nam": "VIE", "ÉAU": "UAE", "Écosse": "SCO", "Égypte": "EGY", "Équateur": "ECU", "Suède": "SWE",
        "Finlande": "FIN", "Irlande": "IRL", "Mexique": "MEX", "Australie": "AUS", "Chine": "CHN", "Maroc": "MAR",
        "Tunisie": "TUN", "Afrique du Sud": "RSA", "Géorgie": "GEO", "Kazakhstan": "KAZ", "Islande": "ISL",
        "Estonie": "EST", "Lettonie": "LVA", "Lituanie": "LTU", "Biélorussie": "BLR", "Moldavie": "MDA",
        "Macédoine du Nord": "MKD", "Costa Rica": "CRC", "Honduras": "HON", "Guatemala": "GUA", "Salvador": "SLV",
        "Canada": "CAN", "Iran": "IRN", "Malaisie": "MAS", "Singapour": "SIN", "Ghana": "GHA", "Tanzanie": "TAN",
        "Îles Féroé": "FRO", "Nouvelle-Zélande": "NZL", "Bangladesh": "BAN"}


def equipes_par_competition(page_verif: dict) -> dict[str, set[str]]:
    sortie: dict[str, set[str]] = {}
    for m in page_verif.get("matchs") or []:
        c = " ".join(str(m.get("competition") or "").split())
        if c and m.get("domicile") and m.get("exterieur"):
            sortie.setdefault(c, set()).update((m["domicile"], m["exterieur"]))
    return sortie


def _present(nom: str, equipes: list[str]) -> bool:
    return any(FM.ressemblance(nom, e) >= SEUIL_NOMS for e in equipes)


def associer(nos_equipes: set[str], catalogue: dict[str, dict], pays: str | None = None) -> tuple[int | None, dict[str, Any]]:
    """Note = équipes reconnues / racine(nos équipes × équipes du championnat) : une coupe ou les matchs amicaux
    contiennent les mêmes clubs que le championnat, mais noyés dans beaucoup d'autres, et sont donc notés plus bas."""
    if not pays:
        return None, {"raison": "pays inconnu"}
    notes = []
    for i, v in catalogue.items():
        eq = v.get("equipes") or []
        if eq and v.get("pays") == pays:
            n = sum(_present(x, eq) for x in nos_equipes)
            notes.append((n / (len(nos_equipes) * len(eq)) ** 0.5, n, int(i)))
    if not notes:
        return None, {"raison": "catalogue vide"}
    notes.sort(reverse=True)
    (q1, n1, l1), q2 = notes[0], (notes[1][0] if len(notes) > 1 else 0.0)
    besoin = max(min(3, len(nos_equipes)), -(-len(nos_equipes) * 6 // 10))
    detail = {"equipes": len(nos_equipes), "trouvees": n1, "note": round(q1, 3), "second": round(q2, 3),
              "nom": catalogue[str(l1)].get("nom"), "pays": catalogue[str(l1)].get("pays")}
    if n1 < besoin:
        return None, dict(detail, raison="trop peu d'équipes reconnues")
    if q1 - q2 < MARGE:
        return None, dict(detail, raison="deux championnats possibles")
    return l1, detail


def identifiants_catalogue(session=None) -> set[str]:
    import requests
    s = session or requests
    ids: set[str] = set()
    accueil, _ = FM.lire_page("/", session=session)
    trad = ((accueil or {}).get("appFallback") or {}).get("/api/translationmapping?locale=en") or {}
    ids |= set(trad.get("TournamentPrefixes") or {})
    index = s.get(FM.BASE + "/sitemap/en/leagues.xml", headers=FM.ENTETE, timeout=20).text
    for loc in re.findall(r"<loc>([^<]+)</loc>", index):
        ids |= set(re.findall(r"/leagues/(\d+)/", s.get(loc, headers=FM.ENTETE, timeout=20).text))
    return ids


def construire_catalogue(ids: set[str], pause: float = 0.5) -> dict[str, dict]:
    cat: dict[str, dict] = {}
    for i in sorted(ids, key=int):
        d, err = FM.lire_page(f"/leagues/{i}/fixtures/x")
        if d:
            det = d.get("details") or {}
            cat[i] = {"nom": det.get("name"), "pays": det.get("country"), "saison": det.get("selectedSeason"),
                      "equipes": sorted({x for r in FM.rencontres(d) for x in (r["domicile"], r["exterieur"]) if x})}
        else:
            cat[i] = {"erreur": err}
        time.sleep(pause)
    return cat


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--catalogue", help="catalogue déjà construit (JSON) ; sinon il est lu sur FotMob")
    ap.add_argument("--page", default="data/verif_pronostics/page_verif.json")
    ap.add_argument("--config", default="config/fotmob.json")
    a = ap.parse_args(argv)
    if a.catalogue and Path(a.catalogue).exists():
        cat = json.loads(Path(a.catalogue).read_text(encoding="utf-8"))
    else:
        cat = construire_catalogue(identifiants_catalogue())
        if a.catalogue:
            Path(a.catalogue).write_text(json.dumps(cat, ensure_ascii=False), encoding="utf-8")
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    ligues = dict(cfg.get("ligues") or {})
    for comp, eq in sorted(equipes_par_competition(json.loads(Path(a.page).read_text(encoding="utf-8"))).items()):
        lid, det = associer(eq, cat, PAYS.get(comp.split(" : ")[0].strip()))
        print(f"{comp} -> {lid} {det}")
        if lid and comp not in ligues:          # une correspondance déjà écrite n'est jamais remplacée en silence
            ligues[comp] = lid
    cfg["ligues"] = dict(sorted(ligues.items()))
    Path(a.config).write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
