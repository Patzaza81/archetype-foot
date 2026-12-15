"""Classement de chaque fichier (arbre courant ET chemins présents seulement dans l'historique) → AUDIT_CLASSEMENT.json.

Croise les trois inventaires (AUDIT_STOCKAGE_INITIAL, AUDIT_OBJETS_GIT, AUDIT_DEPENDANCES_DONNEES) avec des règles
écrites ci-dessous, appliquées dans l'ordre (la première qui s'applique décide). Chaque fichier reçoit :
- `decision` : ne_jamais_toucher | conserver | externaliser | historique_seulement ;
- `lot` (1 à 7, ordre de la feuille de route) pour les fichiers à externaliser et l'historique ;
- `nature` : logiciel, configuration, archive_figee, archive_vivante, journal_ajout_seul, artefact_regenere,
  donnee_vivante, recherche, diagnostic ;
- `risque` : eleve (lu par une page du site, un fichier du contrat moteur ou un moteur atteint par un workflow
  planifié), moyen (lu par du code atteint par un workflow), faible (tests, études ou aucun lecteur détecté) ;
- `motifs` : les règles et faits qui ont décidé.

Aucune décision n'est appliquée : c'est une proposition, à valider avant la Phase 4.

Usage : python audit_stockage/classement.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

LOTS = {
    1: "Études, recherches, aperçus et diagnostics terminés",
    2: "Archives européennes et internationales",
    3: "Snapshots bruts et inventaire Football-Data",
    4: "Blocs de saisons, bases historiques et calibrations",
    5: "Archive de test (pré-match), indices et versions retirées",
    6: "Journaux gelés, historiques de pronostics et sorties des moteurs",
    7: "Données consommées par le site et artefacts du pipeline à la racine",
}

# Composants protégés par la feuille de route (section 4), vérifiés dans l'arbre.
PROTEGES = {
    "calculs.py": "pas de modification fonctionnelle",
    "run_pipeline.py": "pas de modification des calculs",
    "scraper_details.py": "pas de modification de la collecte métier",
    "contrat_moteur.py": "passerelle unique des données moteur",
}
PAQUETS_MOTEURS = ("moteur_dc/", "moteur_omega/", "moteur_omega_v3/", "alpha_serie/", "moteur_europe_gamma/", "moteur_elites/",
                   "moteur_sigma/", "moteur_sigma_europe/", "megapower/", "pat_selection/", "moteur_v3/", "moteur_v2_6_10/",
                   "moteur_v/", "moteur_v2r/", "moteur_europe/", "moteur_selections/", "archetype_model/", "archetype_selector/",
                   "meilleures_selections/", "matrice_scenarios/")
VERDICT = re.compile(r"^verif_[a-z_]+\.py$")
FICHIERS_CONTRAT = {"data/assemblage/equipes.json", "data/correspondances/equipes.json"}
MOTEURS_RETIRES = {  # docs/MENAGE_2026_12_07.md : pages retirées, journaux gelés conservés comme historique
    "data/alpha_serie/": "alpha", "data/omega/": "Omega", "data/gamma/": "Gamma / Omega V3 / mixte",
    "data/megapower/": "Megapower", "data/dc/": "DC", "data/v/": "V", "data/v2r/": "V2R",
}
WORKFLOWS_ACTIFS = {  # déclenchés par une planification ou en chaîne après le pipeline
    ".github/workflows/pipeline.yml", ".github/workflows/journal.yml", ".github/workflows/calibration_parallele.yml",
    ".github/workflows/europe.yml", ".github/workflows/selector.yml", ".github/workflows/renseignements.yml",
    ".github/workflows/renseignements_fotmob.yml", ".github/workflows/football_data_snapshot.yml",
}
SEUIL_PETIT = 100 * 1024          # 100 Kio
SEUIL_HISTOIRE_FAIBLE = 1024 ** 2  # 1 Mio dans les packs, toutes versions confondues
SEUIL_REGENERE = 10                # commits de main en 30 jours


def lot_par_famille(chemin: str, fam: str) -> tuple[int | None, str]:
    if fam.startswith(("recherche/etudes", "recherche/evaluation", "recherche/artefacts-binaires", "documentation/apercus",
                       "documentation/resultats-etudes", "diagnostic/")):
        return 1, f"famille {fam}"
    if fam == "recherche/historique-europe" or chemin.startswith("data/europe/livescore/"):
        return 2, "historique des matchs européens et internationaux"
    if fam in ("football-data/snapshots", "football-data/inventaire"):
        return 3, f"famille {fam}"
    if fam in ("modeles/bloc-saisons", "pat-selection/historique", "modeles/calibrations"):
        return 4, f"famille {fam}"
    if fam.startswith("archives/") and fam not in ("archives/historique-pronostics", "archives/archetype-model"):
        return 5, f"famille {fam}"
    if fam.startswith("journaux/") or fam in ("archives/historique-pronostics", "archives/archetype-model"):
        return 6, f"famille {fam}"
    if fam in ("donnees/racine", "caches/racine"):
        return 7, "artefact du pipeline à la racine (réécrit à chaque passage)"
    return None, ""


def classer(chemin, arbre, git, dep):
    """→ dict de classement pour un chemin (arbre = entrée de l'inventaire ou None si absent de main)."""
    fam = c.famille(chemin)
    motifs = []
    present = arbre is not None
    taille = arbre["taille_octets"] if present else 0
    hist = git["disque_toutes_versions"] if git else 0
    n30 = arbre["commits_main_30j"] if present else 0
    jmod = arbre["jours_depuis_modification"] if present else None
    lecteurs = [x for x in (dep or {}).get("lecteurs", []) if not x.startswith("tests/")]
    lecteurs_tests = [x for x in (dep or {}).get("lecteurs", []) if x.startswith("tests/")]
    pages = (dep or {}).get("pages_du_site", [])
    wf_code = set((dep or {}).get("workflows_qui_l_atteignent_par_le_code", []))
    moteurs = (dep or {}).get("moteurs_et_modules_cles", [])
    retire = next((v for k, v in MOTEURS_RETIRES.items() if chemin.startswith(k)), None)

    # ---- risque ---------------------------------------------------------------------------------------
    if pages or chemin in FICHIERS_CONTRAT or (lecteurs and wf_code & WORKFLOWS_ACTIFS and moteurs):
        risque = "eleve"
    elif lecteurs and wf_code:
        risque = "moyen"
    else:
        risque = "faible"
    if risque == "faible" and lecteurs_tests:
        motifs.append("lu par des tests : à adapter avant tout déplacement")

    # ---- nature ---------------------------------------------------------------------------------------
    ext = c.extension(chemin)
    est_code = (fam.startswith(("logiciel/", "tests/code", "site/", "configuration/", "documentation/textes", "audit/"))
                or ext in (".py", ".js", ".mjs", ".css", ".md", ".yml", ".yaml", ".toml", ".jsonc", ".sh"))
    if est_code:
        nature = "configuration" if fam.startswith("configuration/") else "logiciel"
    elif fam.startswith("journaux/") and (ext in (".jsonl", ".jsonl.gz") or re.search(r"/(journal|historique)/", chemin)):
        nature = "journal_ajout_seul"
    elif fam.startswith(("archives/", "football-data/snapshots", "modeles/bloc", "pat-selection/historique")):
        nature = "archive_figee" if (jmod is not None and jmod > 30) or not present else "archive_vivante"
    elif fam.startswith(("recherche/", "documentation/")):
        nature = "recherche"
    elif fam.startswith("diagnostic/"):
        nature = "diagnostic"
    elif n30 >= SEUIL_REGENERE:
        nature = "artefact_regenere"
    else:
        nature = "donnee_vivante"

    def sortie(decision, lot=None):
        return {"chemin": chemin, "present_dans_main": present, "famille": fam, "nature": nature, "decision": decision,
                "lot": lot, "lot_libelle": LOTS.get(lot), "risque": risque if decision in ("externaliser", "historique_seulement") else None,
                "taille_octets": taille, "historique_disque_octets": hist, "versions": git["versions"] if git else 0,
                "commits_main_30j": n30, "jours_depuis_modification": jmod, "lecteurs_hors_tests": len(lecteurs),
                "pages_du_site": pages, "moteur_retire": retire, "motifs": motifs}

    # ---- règles ---------------------------------------------------------------------------------------
    if not present:
        lot, m = lot_par_famille(chemin, fam)
        if lot is None and not est_code:
            lot, m = 6 if fam.startswith("donnees/") else 1, f"famille {fam}"
        motifs.append("absent de main : seul l'historique Git le contient" + (f" ({m})" if m else ""))
        return sortie("historique_seulement", lot if not est_code else None)

    if chemin in PROTEGES:
        motifs.append(f"composant protégé (feuille de route §4) : {PROTEGES[chemin]}")
        return sortie("ne_jamais_toucher")
    if chemin.startswith(PAQUETS_MOTEURS) and est_code:
        motifs.append("code d'un moteur : aucun changement de logique")
        return sortie("ne_jamais_toucher")
    if VERDICT.match(chemin):
        motifs.append("code d'Analyse Verdict : aucun changement de logique")
        return sortie("ne_jamais_toucher")
    if fam == "logiciel/workflows":
        motifs.append("workflow : aucune rupture de programmation")
        return sortie("ne_jamais_toucher")
    if fam.startswith("tests/"):
        motifs.append("tests et fixtures : référence de non-régression")
        return sortie("ne_jamais_toucher")
    if fam == "configuration/parametres-modules" or (fam == "configuration/projet" and chemin.startswith("config/")):
        motifs.append("seuils, paramètres et calibrations : aucun ajustement pendant la migration")
        return sortie("ne_jamais_toucher")
    if est_code:
        motifs.append(f"logiciel ou configuration ({fam})")
        return sortie("ne_jamais_toucher")

    if chemin in FICHIERS_CONTRAT:
        motifs.append("fichier du contrat moteur v1 (docs/CONTRAT_MOTEUR.md) : emplacement imposé, lu par contrat_moteur.py")
        return sortie("conserver")
    if chemin.startswith("data/football_data/normalized/") or chemin.startswith("data/football_data/raw/"):
        motifs.append("Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage")
        return sortie("conserver")

    lot, m = lot_par_famille(chemin, fam)
    if lot == 7 and not pages and n30 < SEUIL_REGENERE and taille >= SEUIL_PETIT:
        lot, m = 1, "fichier à la racine non réécrit (moins de 10 commits en 30 jours) : artefact d'étude ou de rejeu"
    if lot == 7 and taille < SEUIL_PETIT and hist < SEUIL_HISTOIRE_FAIBLE:
        lot = None  # petit et historique léger : décidé plus bas (conserver)
    if retire:
        motifs.append(f"moteur retiré du site le 07/12/2026 ({retire}) : données gelées conservées comme historique")
        if lot is None:
            lot = 6
    if pages:
        motifs.append("servi au navigateur par " + ", ".join(pages) + " : l'adresse publique doit rester identique")
        if lot is None or lot in (6,):
            lot = 7 if (taille >= SEUIL_PETIT or hist >= SEUIL_HISTOIRE_FAIBLE) else None
    if (dep or {}).get("lecture_directe_raw_github"):
        motifs.append("lu directement sur raw.githubusercontent.com/…/main par le navigateur")
    if lot is None:
        if taille < SEUIL_PETIT and hist < SEUIL_HISTOIRE_FAIBLE:
            motifs.append(f"petit ({taille} o) et historique léger ({hist} o) : aucun gain à le déplacer")
            return sortie("conserver")
        if nature == "artefact_regenere":
            lot = 7 if chemin.count("/") == 0 else 6
            motifs.append(f"réécrit {n30} fois en 30 jours : chaque version s'ajoute à l'historique Git")
        else:
            lot = 6
            motifs.append(f"sortie de moteur ou donnée générée ({fam}) ; {taille} o dans l'arbre, {hist} o dans l'historique")
    else:
        motifs.append(m)
        if n30 >= SEUIL_REGENERE:
            motifs.append(f"réécrit {n30} fois en 30 jours")
    return sortie("externaliser", lot)


def main():
    A = json.loads((c.DOSSIER / "AUDIT_STOCKAGE_INITIAL.json").read_text(encoding="utf-8"))
    G = json.loads((c.DOSSIER / "AUDIT_OBJETS_GIT.json").read_text(encoding="utf-8"))
    D = json.loads((c.DOSSIER / "AUDIT_DEPENDANCES_DONNEES.json").read_text(encoding="utf-8"))
    arbre = {f["chemin"]: f for f in A["fichiers"]}
    git = {e["chemin"]: e for e in G["chemins"]}
    dep = D["fichiers"]
    tous = sorted(set(arbre) | set(git))
    res = [classer(ch, arbre.get(ch), git.get(ch), dep.get(ch)) for ch in tous]

    absents = [p for p in PROTEGES if p not in arbre]
    agg = defaultdict(lambda: {"fichiers": 0, "octets_arbre": 0, "historique_disque_attribue": 0, "historique_disque_toutes_versions": 0})
    attribue = {e["chemin"]: e["disque_attribue"] for e in G["chemins"]}
    for r in res:
        cle = r["decision"] + (f"/lot{r['lot']}" if r["lot"] else "")
        a = agg[cle]
        a["fichiers"] += 1
        a["octets_arbre"] += r["taille_octets"]
        a["historique_disque_attribue"] += attribue.get(r["chemin"], 0)
        a["historique_disque_toutes_versions"] += r["historique_disque_octets"]
    par_lot = defaultdict(lambda: {"fichiers_arbre": 0, "octets_arbre": 0, "chemins_historique_seul": 0, "historique_disque_attribue": 0,
                                   "risques": defaultdict(int), "natures": defaultdict(int)})
    for r in res:
        if r["lot"] and r["decision"] in ("externaliser", "historique_seulement"):
            p = par_lot[r["lot"]]
            if r["present_dans_main"]:
                p["fichiers_arbre"] += 1
                p["octets_arbre"] += r["taille_octets"]
                p["risques"][r["risque"]] += 1
                p["natures"][r["nature"]] += 1
            else:
                p["chemins_historique_seul"] += 1
            p["historique_disque_attribue"] += attribue.get(r["chemin"], 0)
    resultat = {
        "mission": "Mission 1 — classement proposé (aucune décision appliquée)",
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reference": c.reference(),
        "methode": __doc__.strip(),
        "seuils": {"petit_octets": SEUIL_PETIT, "historique_faible_octets": SEUIL_HISTOIRE_FAIBLE, "regenere_commits_30j": SEUIL_REGENERE},
        "lots": LOTS,
        "composants_proteges_absents_de_l_arbre": absents,
        "par_decision": dict(sorted(agg.items())),
        "par_lot": {k: {**v, "libelle": LOTS[k], "risques": dict(v["risques"]), "natures": dict(v["natures"])} for k, v in sorted(par_lot.items())},
        "fichiers": res,
    }
    c.ecrire_json(c.DOSSIER / "AUDIT_CLASSEMENT.json", resultat)
    for k, v in sorted(agg.items()):
        print(f"{k:32s} {v['fichiers']:5d} f  arbre {v['octets_arbre']/1048576:8.2f} Mio  hist(attribué) {v['historique_disque_attribue']/1048576:8.2f} Mio")
    if absents:
        print("composants protégés absents :", absents)


if __name__ == "__main__":
    main()
