"""Audit des objets Git de toutes les références récupérées → AUDIT_OBJETS_GIT.json.

Références couvertes : celles relevées au début de l'audit dans `REFERENCES_RELEVEES.tsv` (SHA figés) :
les 276 branches (refs/heads/*), les 230 têtes de PR (refs/pull/*/head) et les 17 commits de fusion de PR calculés
par GitHub (refs/pull/*/merge). main y vaut le SHA de référence, même si main a avancé depuis.

Base d'objets : un clone miroir (`git clone --mirror`, UN seul pack, tel que GitHub le sert), désigné par la
variable d'environnement AUDIT_GIT_DIR. Sans elle, le dépôt courant est utilisé (déconseillé : un clone
d'abord superficiel puis approfondi a deux packs et certains objets y sont en double).

Deux tailles par objet :
- `brut` = taille non compressée (`%(objectsize)`) ;
- `disque` = place dans le pack (`%(objectsize:disk)`), après compression zlib et deltas. Les deltas sont ceux
  choisis par le serveur de GitHub lors du clonage : c'est la meilleure approximation locale du poids réel.

Chaque blob est attribué à UN chemin (celui où il apparaît la première fois dans l'historique) pour que la
somme par chemin retombe exactement sur le total ; le nombre de chemins qui partagent un blob est donné à part.

Usage : python audit_stockage/audit_git.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

BOTS = ("archetype-foot-bot", "github-actions[bot]", "github-actions", "archetype-base-bot", "inventaire-bot", "ci-migration")


def refs_distantes() -> dict[str, str]:
    """Références figées au relevé (SHA<TAB>nom), jamais celles du moment."""
    refs = {}
    for ligne in (c.DOSSIER / "REFERENCES_RELEVEES.tsv").read_text(encoding="utf-8").splitlines():
        if ligne.strip():
            sha, nom = ligne.split("\t")
            refs[nom] = sha
    return refs


def objets_atteignables(arguments: list[str]) -> set[str]:
    sortie = subprocess.run(["git", "rev-list", "--objects", "--no-object-names", *arguments],
                            cwd=str(c.RACINE), stdout=subprocess.PIPE, check=True).stdout
    return set(sortie.decode().split())


def infos_objets() -> dict[str, tuple[str, int, int]]:
    sortie = c.git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize) %(objectsize:disk)").decode()
    infos = {}
    for ligne in sortie.splitlines():
        sha, typ, brut, disque = ligne.split()
        infos[sha] = (typ, int(brut), int(disque))
    return infos


def evenements_historique(refs: list[str]):
    """(commit, ts, auteur, sujet, statut, chemin, ancien_blob, nouveau_blob) pour chaque changement de fichier,
    fusions comprises (-m : diff contre chaque parent) et commits racine (--root)."""
    proc = subprocess.Popen(
        ["git", "-c", "core.quotepath=off", "log", *refs, "--raw", "-m", "--root", "--no-renames", "--no-abbrev",
         "--format=@@%H\t%ct\t%an\t%s"],
        cwd=str(c.RACINE), stdout=subprocess.PIPE)
    commit = ts = auteur = sujet = None
    for brut in proc.stdout:
        ligne = brut.decode("utf-8", errors="replace").rstrip("\n")
        if ligne.startswith("@@"):
            commit, ts, auteur, sujet = (ligne[2:].split("\t", 3) + ["", "", "", ""])[:4]
            ts = int(ts)
        elif ligne.startswith(":"):
            meta, chemin = ligne.split("\t", 1)
            _, _, ancien, nouveau, statut = meta[1:].split()
            yield commit, ts, auteur, sujet, statut[0], chemin, ancien, nouveau
    proc.wait()


def iso(ts: int | None) -> str | None:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None


def main() -> None:
    t0 = time.time()
    if os.environ.get("AUDIT_GIT_DIR"):
        os.environ["GIT_DIR"] = os.environ["AUDIT_GIT_DIR"]  # hérité par tous les appels git
    ref = c.reference()
    sha_ref = ref["sha_reference"]
    refs = refs_distantes()
    noms_refs = sorted(refs)
    print(f"{len(refs)} références distantes")

    shas_refs = sorted(set(refs.values()))
    atteignables = objets_atteignables(shas_refs)
    infos = infos_objets()
    manquants = [o for o in atteignables if o not in infos]
    if manquants:
        raise RuntimeError(f"{len(manquants)} objets atteignables absents de la base locale")
    par_type = defaultdict(lambda: {"nombre": 0, "brut": 0, "disque": 0})
    for o in atteignables:
        typ, brut, disque = infos[o]
        par_type[typ]["nombre"] += 1
        par_type[typ]["brut"] += brut
        par_type[typ]["disque"] += disque
    blobs_atteignables = {o for o in atteignables if infos[o][0] == "blob"}

    # --- historique fichier par fichier ---------------------------------------------------------------
    premiere = {}  # blob -> (ts, chemin, commit, auteur, sujet)
    chemins_du_blob = defaultdict(set)
    par_chemin = defaultdict(lambda: {"blobs": set(), "premier_ts": None, "dernier_ts": None, "suppressions": 0,
                                      "commits": set(), "commits_bots": set()})
    commits_vus = {}
    for commit, ts, auteur, sujet, statut, chemin, ancien, nouveau in evenements_historique(shas_refs):
        commits_vus[commit] = (ts, auteur, sujet)
        p = par_chemin[chemin]
        p["commits"].add(commit)
        if auteur in BOTS:
            p["commits_bots"].add(commit)
        p["premier_ts"] = ts if p["premier_ts"] is None else min(p["premier_ts"], ts)
        p["dernier_ts"] = ts if p["dernier_ts"] is None else max(p["dernier_ts"], ts)
        if statut == "D":
            p["suppressions"] += 1
            continue
        if set(nouveau) == {"0"}:
            continue
        p["blobs"].add(nouveau)
        chemins_du_blob[nouveau].add(chemin)
        if nouveau not in premiere or ts < premiere[nouveau][0]:
            premiere[nouveau] = (ts, chemin, commit, auteur, sujet)

    # Blobs que le parcours des diffs n'a pas vus (ne devrait pas arriver) : nommés par rev-list.
    non_vus = blobs_atteignables - set(premiere)
    if non_vus:
        noms = subprocess.run(["git", "rev-list", "--objects", *shas_refs], cwd=str(c.RACINE),
                              stdout=subprocess.PIPE, check=True).stdout.decode().splitlines()
        for l in noms:
            sha, _, nom = l.partition(" ")
            if sha in non_vus and sha not in premiere:
                premiere[sha] = (0, nom or "(sans nom)", None, None, None)
                chemins_du_blob[sha].add(nom or "(sans nom)")
                par_chemin[nom or "(sans nom)"]["blobs"].add(sha)

    # --- états actuels : arbre de référence et pointes des branches -------------------------------------
    arbre_ref = {f["chemin"]: f["blob"] for f in c.ls_tree(sha_ref)}
    chemins_pointes = defaultdict(int)  # chemin -> nombre de branches (origin/*) dont la pointe le contient
    for nom in noms_refs:
        if not nom.startswith("refs/heads/"):
            continue
        for l in c.git("ls-tree", "-r", "-z", "--name-only", refs[nom]).split(b"\0"):
            if l:
                chemins_pointes[l.decode()] += 1

    # --- agrégats par chemin --------------------------------------------------------------------------
    chemins_sortie = []
    attribue = defaultdict(lambda: [0, 0])  # chemin -> [brut, disque] des blobs dont c'est le chemin principal
    for b in blobs_atteignables:
        ch = premiere[b][1]
        attribue[ch][0] += infos[b][1]
        attribue[ch][1] += infos[b][2]
    for ch, p in par_chemin.items():
        blobs = [b for b in p["blobs"] if b in blobs_atteignables]
        if ch in arbre_ref:
            etat = "present_dans_main"
        elif chemins_pointes.get(ch):
            etat = "absent_de_main_present_sur_une_branche"
        else:
            etat = "supprime_partout_historique_seul"
        chemins_sortie.append({
            "chemin": ch,
            "famille": c.famille(ch),
            "etat": etat,
            "branches_qui_le_contiennent": chemins_pointes.get(ch, 0),
            "versions": len(blobs),
            "brut_toutes_versions": sum(infos[b][1] for b in blobs),
            "disque_toutes_versions": sum(infos[b][2] for b in blobs),
            "brut_attribue": attribue[ch][0],
            "disque_attribue": attribue[ch][1],
            "plus_grande_version": max((infos[b][1] for b in blobs), default=0),
            "taille_dans_main": infos[arbre_ref[ch]][1] if ch in arbre_ref else None,
            "commits": len(p["commits"]),
            "commits_par_bot": len(p["commits_bots"]),
            "suppressions": p["suppressions"],
            "premiere_apparition": iso(p["premier_ts"]),
            "derniere_modification": iso(p["dernier_ts"]),
        })
    chemins_sortie.sort(key=lambda x: -x["disque_attribue"])

    def agreger(cle):
        agr = defaultdict(lambda: {"chemins": 0, "versions": 0, "brut": 0, "disque": 0})
        for e in chemins_sortie:
            a = agr[cle(e)]
            a["chemins"] += 1
            a["versions"] += e["versions"]
            a["brut"] += e["brut_attribue"]
            a["disque"] += e["disque_attribue"]
        return dict(sorted(agr.items(), key=lambda kv: -kv[1]["disque"]))

    par_famille = agreger(lambda e: e["famille"])
    par_etat = agreger(lambda e: e["etat"])
    par_dossier = agreger(lambda e: "/".join(e["chemin"].split("/")[:2]) if e["chemin"].count("/") >= 2 else (e["chemin"].split("/")[0] if "/" in e["chemin"] else "(racine)"))

    # --- plus gros blobs -------------------------------------------------------------------------------
    def decrire(b):
        ts, ch, commit, auteur, sujet = premiere[b]
        return {"blob": b, "brut": infos[b][1], "disque": infos[b][2], "chemin": ch,
                "autres_chemins": sorted(chemins_du_blob[b] - {ch})[:10], "introduit_le": iso(ts),
                "commit": commit, "auteur": auteur, "message": (sujet or "")[:100],
                "dans_main": arbre_ref.get(ch) == b}
    top_brut = [decrire(b) for b in sorted(blobs_atteignables, key=lambda b: -infos[b][1])[:150]]
    top_disque = [decrire(b) for b in sorted(blobs_atteignables, key=lambda b: -infos[b][2])[:150]]

    # --- croissance mensuelle (date de première apparition du blob) et part des workflows --------------
    par_mois = defaultdict(lambda: {"blobs": 0, "brut": 0, "disque": 0, "disque_bots": 0})
    par_mois_famille = defaultdict(lambda: defaultdict(int))
    bots = {"disque": 0, "brut": 0, "blobs": 0}
    humains = {"disque": 0, "brut": 0, "blobs": 0}
    par_message = defaultdict(lambda: {"blobs": 0, "disque": 0})
    for b in blobs_atteignables:
        ts, ch, commit, auteur, sujet = premiere[b]
        mois = datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m") if ts else "inconnu"
        m = par_mois[mois]
        m["blobs"] += 1
        m["brut"] += infos[b][1]
        m["disque"] += infos[b][2]
        par_mois_famille[mois][c.famille(ch).split("/")[0]] += infos[b][2]
        cible = bots if auteur in BOTS else humains
        if auteur in BOTS:
            m["disque_bots"] += infos[b][2]
        cible["disque"] += infos[b][2]
        cible["brut"] += infos[b][1]
        cible["blobs"] += 1
        cle_msg = (sujet or "").split(" (")[0][:60] if auteur in BOTS else "(commits humains ou agents)"
        par_message[cle_msg]["blobs"] += 1
        par_message[cle_msg]["disque"] += infos[b][2]
    ts_ref = int(c.git("show", "-s", "--format=%ct", sha_ref).decode())
    recents = defaultdict(lambda: {"disque": 0, "brut": 0, "versions": 0})
    for b in blobs_atteignables:
        ts, ch = premiere[b][0], premiere[b][1]
        if ts and ts_ref - ts <= 30 * 86400:
            r = recents[ch]
            r["disque"] += infos[b][2]
            r["brut"] += infos[b][1]
            r["versions"] += 1
    recents_tri = sorted(({"chemin": k, **v} for k, v in recents.items()), key=lambda x: -x["disque"])

    # --- commits ----------------------------------------------------------------------------------------
    auteurs = Counter(a for _, a, _ in commits_vus.values())
    messages_bots = Counter((s or "").split(" (")[0][:60] for _, a, s in commits_vus.values() if a in BOTS)

    # --- poids propre de chaque branche (objets absents de l'historique de main@référence) ---------------
    objets_main = objets_atteignables([sha_ref])
    poids_main = {"objets": len(objets_main), "disque": sum(infos[o][2] for o in objets_main),
                  "brut_blobs": sum(infos[o][1] for o in objets_main if infos[o][0] == "blob")}
    par_branche = []
    for nom in noms_refs:
        propres = objets_atteignables([refs[nom], "--not", sha_ref])
        compte_commits = int(c.git("rev-list", "--count", refs[nom], "--not", sha_ref).decode())
        par_branche.append({"ref": nom, "sha": refs[nom],
                            "commits_hors_main": compte_commits, "objets_hors_main": len(propres),
                            "disque_hors_main": sum(infos[o][2] for o in propres),
                            "date_pointe": iso(int(c.git("show", "-s", "--format=%ct", refs[nom]).decode()))})
    par_branche.sort(key=lambda x: -x["disque_hors_main"])
    hors_main = atteignables - objets_main
    union_branches_hors_main = {"objets": len(hors_main), "disque": sum(infos[o][2] for o in hors_main)}

    total_disque = sum(v["disque"] for v in par_type.values())
    resultat = {
        "mission": "Mission 1 — audit des objets Git (lecture seule)",
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reference": ref,
        "methode": __doc__.strip(),
        "references": {"nombre": len(refs),
                       "branches": sum(1 for r in refs if r.startswith("refs/heads/")),
                       "tetes_pr": sum(1 for r in refs if r.endswith("/head") and r.startswith("refs/pull/")),
                       "fusions_pr": sum(1 for r in refs if r.endswith("/merge") and r.startswith("refs/pull/")),
                       "base_objets": os.environ.get("AUDIT_GIT_DIR", "depot courant"),
                       "packs_base_objets": sorted(p.name for p in Path(os.environ.get("AUDIT_GIT_DIR", str(c.RACINE / ".git")), "objects", "pack").glob("*.pack"))},
        "totaux": {
            "objets": len(atteignables),
            "commits": par_type["commit"]["nombre"],
            "disque_tous_objets": total_disque,
            "disque_tous_objets_mio": round(total_disque / 1048576, 2),
            "brut_blobs": par_type["blob"]["brut"],
            "brut_blobs_gio": round(par_type["blob"]["brut"] / 1024 ** 3, 2),
            "disque_blobs": par_type["blob"]["disque"],
            "chemins_distincts_historique": len(chemins_sortie),
            "chemins_dans_main": sum(1 for e in chemins_sortie if e["etat"] == "present_dans_main"),
            "blobs_partages_par_plusieurs_chemins": sum(1 for b in blobs_atteignables if len(chemins_du_blob[b]) > 1),
            "blobs_nommes_par_rev_list_seulement": len(non_vus),
        },
        "par_type": dict(par_type),
        "historique_de_main_reference": poids_main,
        "objets_hors_main_toutes_references": union_branches_hors_main,
        "par_etat": par_etat,
        "par_famille": par_famille,
        "par_dossier_niveau2": par_dossier,
        "croissance_par_mois": dict(sorted(par_mois.items())),
        "croissance_par_mois_et_famille": {k: dict(sorted(v.items(), key=lambda kv: -kv[1])) for k, v in sorted(par_mois_famille.items())},
        "part_des_workflows": {"auteurs_bots": list(BOTS), "bots": bots, "humains_et_agents": humains,
                               "par_message_de_commit": dict(sorted(par_message.items(), key=lambda kv: -kv[1]["disque"])[:30])},
        "commits_par_auteur": dict(auteurs.most_common()),
        "commits_bots_par_message": dict(messages_bots.most_common(30)),
        "ajouts_30_derniers_jours_par_chemin": recents_tri[:150],
        "ajouts_30_derniers_jours_total": {"disque": sum(r["disque"] for r in recents_tri), "versions": sum(r["versions"] for r in recents_tri)},
        "plus_gros_blobs_brut": top_brut,
        "plus_gros_blobs_disque": top_disque,
        "fichiers_supprimes_les_plus_lourds": [e for e in chemins_sortie if e["etat"] != "present_dans_main"][:150],
        "branches": par_branche,
        "chemins": chemins_sortie,
        "duree_secondes": round(time.time() - t0, 1),
    }
    c.ecrire_json(c.DOSSIER / "AUDIT_OBJETS_GIT.json", resultat)
    print(f"{len(atteignables)} objets, {total_disque/1048576:.1f} Mio dans les packs, "
          f"{par_type['blob']['brut']/1024**3:.2f} Gio de blobs bruts ; {len(chemins_sortie)} chemins ; "
          f"durée {resultat['duree_secondes']} s")


if __name__ == "__main__":
    main()
