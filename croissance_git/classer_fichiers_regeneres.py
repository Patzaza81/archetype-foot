#!/usr/bin/env python3
"""Classe chaque fichier que les workflows recommitent sur main (LECTURE SEULE).

Pour chaque fichier modifié par un commit de bot depuis --depuis :
  - quel workflow le commite, combien de fois, combien d'octets il ajoute au pack (attribution indicative) ;
  - s'il est chargé par une page du site (rapport de publication_site/construire_site.py) ;
  - s'il est lu par le code (carte des dépendances de la mission 1 : lecteur direct, hors tests, pages et études) ;
  - sa catégorie et ce qu'on peut en faire sans rien casser.

Catégories (de la plus contrainte à la plus libre) :
  SITE              chargé par une page : doit rester publié tant qu'aucune route ne le remplace ;
  SITE_VIA_GITHUB   lu par une page directement sur raw.githubusercontent.com (doit rester dans Git) ;
  JOURNAL_GELE      journal en ajout seul / historique (règle de Patrick : aucune ligne perdue) ;
  ETAT_ENTRE_PASSAGES  relu par le code au passage suivant (cache, précalcul, assemblage…) ;
  SANS_LECTEUR      aucun lecteur trouvé hors tests, études et l'écrivain : candidat à l'arrêt, APRÈS observation.

Usage : python croissance_git/classer_fichiers_regeneres.py --dependances AUDIT_DEPENDANCES_DONNEES.json \
            --site rapport_site.json [--depuis 2026-11-15] [--sortie croissance_git]
"""
import argparse
import collections
import json
import os
import re
import subprocess

WF = [("Mise à jour pipeline", "pipeline.yml"), ("Journal de rentabilité", "journal.yml"),
      ("Mise à jour moteur Europe", "europe.yml"), ("Renseignements FotMob", "renseignements_fotmob.yml"),
      ("Renseignements Gemini", "renseignements.yml"), ("ARCHETYPE Selector", "selector.yml"),
      ("Calibration P1", "calibration_parallele.yml"), ("Rattrapage", "scores_rattrapage.yml"),
      ("Collecte Football-Data", "football_data_collecte.yml"), ("Archive Football-Data", "football_data_snapshot.yml"),
      ("Diagnostic", "diagnostic_pages.yml / diagnostic_sources.yml")]
# Vérifications à la main (la recherche par chemin ne voit pas les chemins construits dans le code).
CORRECTIONS = {
    "data/football_data/manifest.json": ("ETAT_ENTRE_PASSAGES",
        "collecte_football_data.collect relit root / 'manifest.json' (validateurs ETag et Last-Modified, sha256) au passage suivant"),
    "data/calibration_p1/page_p1.json": ("SANS_LECTEUR",
        "page P1 retirée du site le 07/12 (docs/MENAGE_2026_12_07.md) ; p1_page_donnees.py l'ÉCRIT seulement (json.dump) ; "
        "seul lecteur : tests/test_page_p1.py::test_journal_reel_intact_et_page_coherente_avec_le_journal (lancé par "
        "calibration_parallele.yml) : à adapter avant d'arrêter le commit"),
    "data/sources_calendrier/mesure.json": ("SANS_LECTEUR",
        "rapport de mesure du dernier passage, lu par un humain (docs/SOURCES_CALENDRIER.md) ; aucun code ne le relit"),
    "data/calibration_p1/parallele/dernier_rapport.json": ("SANS_LECTEUR",
        "rapport du dernier passage d'integration_calibration.py ; aucun code ne le relit"),
}
LECTEURS_RAW_GITHUB = {"data/renseignements/fotmob/page.json": "archetype_verif.js lit d'abord raw.githubusercontent.com/…/main/"}


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dependances", required=True)
    ap.add_argument("--site", required=True)
    ap.add_argument("--depuis", default="2026-11-15")
    ap.add_argument("--recent", default="2026-12-08", help="début de la fenêtre « croît encore » (après le ménage du 07/12)")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--sortie", default="croissance_git")
    a = ap.parse_args()
    deps = json.load(open(a.dependances, encoding="utf-8"))
    site = json.load(open(a.site, encoding="utf-8"))
    publies = set(site["fichiers"])
    arbre = set(git("ls-tree", "-r", "--name-only", a.ref).splitlines())
    # fichier -> groupe de dépendances : inventaire de la mission 1, posé à côté de la carte des dépendances
    groupe_de = {}
    inv = os.path.join(os.path.dirname(a.dependances), "AUDIT_STOCKAGE_INITIAL.json")
    for f in json.load(open(inv, encoding="utf-8"))["fichiers"]:
        if f.get("groupe"):
            groupe_de[f["chemin"]] = f["groupe"]

    tailles = {}
    for l in git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objectsize:disk)").splitlines():
        s, d = l.split()
        tailles[s] = int(d)
    log = git("log", a.ref, f"--since={a.depuis}T00:00:00Z", "--no-merges", "--raw", "--no-abbrev", "--no-renames",
              "--format=@@%H|%an|%ae|%cI|%s")
    par = collections.defaultdict(lambda: {"commits": collections.Counter(), "octets_pack": 0, "dernier": "",
                                         "commits_recents": 0, "octets_recents": 0})
    vus = set()
    for bloc in log.split("@@")[1:]:
        lignes = bloc.strip().split("\n")
        h, an, ae, date, sujet = lignes[0].split("|", 4)
        recent = date[:10] >= a.recent
        if not ("bot" in an or "github-actions" in an or "bot" in ae):
            continue
        wf = next((w for k, w in WF if sujet.startswith(k)), "autre bot : " + sujet[:40])
        for l in lignes[1:]:
            if not l.startswith(":"):
                continue
            meta, f = l.split("\t", 1)
            p = par[f]
            p["commits"][wf] += 1
            p["dernier"] = max(p["dernier"], date[:10])
            p["commits_recents"] += recent
            nb = meta.split()[3]
            if nb in tailles and nb not in vus:
                vus.add(nb)
                p["octets_pack"] += tailles[nb]
                if recent:
                    p["octets_recents"] += tailles[nb]

    TYPES_CODE = {"moteur", "pipeline_ou_outil", "protege", "workflow"}
    res = []
    for f, info in par.items():
        if f not in arbre:
            continue  # supprimé depuis (ex. ancien système de tickets du 15/12)
        g = groupe_de.get(f)
        dep = deps["groupes"].get(g, {}) if g else {}
        lecteurs = [x for x in dep.get("lecteurs_directs", []) if x["type"] in TYPES_CODE
                    and (set(x["modes"]) & {"lecture", "reference", "lecture_ecriture"})]
        pages = dep.get("pages_application", [])
        if f in publies:
            cat = "SITE"
        elif f in LECTEURS_RAW_GITHUB:
            cat = "SITE_VIA_GITHUB"
        elif f.endswith((".jsonl", ".jsonl.gz")) or f.startswith(("historique_pronostics/", "data/archive_test/",
                                                                   "data/indices/", "archive/")):
            cat = "JOURNAL_GELE"
        elif lecteurs:
            cat = "ETAT_ENTRE_PASSAGES"
        else:
            cat = "SANS_LECTEUR"
        note = LECTEURS_RAW_GITHUB.get(f, "")
        if f in CORRECTIONS:
            cat, note = CORRECTIONS[f]
        res.append({
            "chemin": f, "categorie": cat,
            "workflows": dict(info["commits"]), "commits": sum(info["commits"].values()),
            "octets_pack_ajoutes": info["octets_pack"],
            "dernier_commit_bot": info["dernier"],
            "commits_depuis_recent": info["commits_recents"],
            "octets_pack_depuis_recent": info["octets_recents"],
            "croit_encore": info["commits_recents"] > 0,
            "taille_actuelle": os.path.getsize(f) if os.path.exists(f) else None,
            "pages": sorted(set(pages) | ({"(fetch littéral)"} if f in publies and not pages else set())),
            "lecteurs_code": sorted({x["fichier"] for x in lecteurs})[:12],
            "lecteurs_code_total": len({x["fichier"] for x in lecteurs}),
            "note": note,
        })
    res.sort(key=lambda r: -r["octets_pack_ajoutes"])
    tot = sum(r["octets_pack_ajoutes"] for r in res) or 1
    resume = collections.defaultdict(lambda: {"fichiers": 0, "commits": 0, "octets_pack_ajoutes": 0,
                                              "fichiers_qui_croissent_encore": 0, "octets_pack_depuis_recent": 0})
    for r in res:
        s = resume[r["categorie"]]
        s["fichiers"] += 1
        s["commits"] += r["commits"]
        s["octets_pack_ajoutes"] += r["octets_pack_ajoutes"]
        s["fichiers_qui_croissent_encore"] += r["croit_encore"]
        s["octets_pack_depuis_recent"] += r["octets_pack_depuis_recent"]
    tot_r = sum(r["octets_pack_depuis_recent"] for r in res) or 1
    for s in resume.values():
        s["part"] = round(s["octets_pack_ajoutes"] / tot, 3)
        s["part_depuis_recent"] = round(s["octets_pack_depuis_recent"] / tot_r, 3)
    os.makedirs(a.sortie, exist_ok=True)
    sortie = {"ref": git("rev-parse", a.ref).strip(), "depuis": a.depuis, "recent": a.recent,
              "note": ("octets_pack_ajoutes : taille dans le pack local des nouvelles versions (attribution indicative : "
                       "la version la plus récente est stockée entière). Mesure globale fiable : bundles incrémentaux."),
              "resume": dict(resume), "fichiers": res}
    with open(os.path.join(a.sortie, "CLASSEMENT_FICHIERS_REGENERES.json"), "w", encoding="utf-8") as fh:
        json.dump(sortie, fh, ensure_ascii=False, indent=1)
    for k, v in sorted(resume.items(), key=lambda kv: -kv[1]["octets_pack_ajoutes"]):
        print(f"{k:22} {v['fichiers']:4} fichiers ({v['fichiers_qui_croissent_encore']:3} actifs) {v['commits']:6} commits "
              f"{v['octets_pack_ajoutes']/2**20:8.1f} Mio ({100*v['part']:.1f} %) | depuis {a.recent} : "
              f"{v['octets_pack_depuis_recent']/2**20:7.1f} Mio ({100*v['part_depuis_recent']:.1f} %)")


if __name__ == "__main__":
    main()
