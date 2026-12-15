"""Contrôles de cohérence de l'audit → AUDIT_VERIFICATIONS.json (et code de sortie 1 au premier échec).

Chaque contrôle recalcule une valeur par un AUTRE chemin que celui du script qui l'a produite :
- empreintes SHA-256 recalculées depuis les fichiers du disque (l'inventaire les a calculées depuis `git cat-file`) ;
- identifiant de blob recalculé par `git hash-object` sur le disque ;
- totaux recalculés par somme des fichiers, des familles et des dossiers ;
- poids de l'historique comparé au pack réellement mesuré par la simulation (copie miroir repackée) ;
- références de code : le fichier source existe au SHA de référence et la ligne citée existe ;
- classement : chaque fichier de l'arbre classé une et une seule fois ;
- périmètre : aucun fichier hors de `audit_stockage/` ne diffère du SHA de référence.

Usage : python audit_stockage/verifier_audit.py
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

resultats = []


def controle(nom, ok, detail=""):
    resultats.append({"controle": nom, "resultat": "OK" if ok else "ECHEC", "detail": detail})
    print(("OK     " if ok else "ECHEC  ") + nom + (f" — {detail}" if detail else ""))


def charger(nom):
    return json.loads((c.DOSSIER / nom).read_text(encoding="utf-8"))


def main():
    ref = c.reference()
    sha = ref["sha_reference"]
    A, G, D, K = (charger(n) for n in ("AUDIT_STOCKAGE_INITIAL.json", "AUDIT_OBJETS_GIT.json",
                                        "AUDIT_DEPENDANCES_DONNEES.json", "AUDIT_CLASSEMENT.json"))
    arbre = c.ls_tree(sha)
    par_chemin = {f["chemin"]: f for f in arbre}

    # ---- 1. inventaire de l'arbre ---------------------------------------------------------------------
    F = A["fichiers"]
    controle("inventaire : même liste de fichiers que git ls-tree au SHA de référence",
             sorted(f["chemin"] for f in F) == sorted(par_chemin), f"{len(F)} fichiers")
    controle("inventaire : chaque fichier a un chemin, une taille, un SHA-256 (64 hex) et un blob",
             all(f["chemin"] and isinstance(f["taille_octets"], int) and re.fullmatch(r"[0-9a-f]{64}", f["sha256"])
                 and re.fullmatch(r"[0-9a-f]{40}", f["blob_git"]) for f in F))
    controle("inventaire : tailles identiques à git ls-tree",
             all(par_chemin[f["chemin"]]["taille"] == f["taille_octets"] and par_chemin[f["chemin"]]["blob"] == f["blob_git"] for f in F))
    total = sum(f["taille_octets"] for f in F)
    controle("inventaire : total = somme des fichiers", total == A["totaux"]["octets"], f"{total} octets")
    for cle in ("par_famille", "par_dossier_niveau1", "par_dossier_niveau2"):
        controle(f"inventaire : total = somme {cle}", sum(v["octets"] for v in A[cle].values()) == total
                 and sum(v["fichiers"] for v in A[cle].values()) == len(F))
    # Empreintes recalculées depuis le disque (copie de travail au SHA de référence pour ces fichiers).
    differents, absents = [], []
    for f in F:
        p = c.RACINE / f["chemin"]
        if not p.exists():
            absents.append(f["chemin"])
            continue
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for bloc in iter(lambda: fh.read(1 << 20), b""):
                h.update(bloc)
        if h.hexdigest() != f["sha256"]:
            differents.append(f["chemin"])
    controle("inventaire : SHA-256 recalculés depuis le disque identiques (1 887 fichiers)", not differents and not absents,
             f"différents={differents[:5]} absents={absents[:5]}")
    hashes = subprocess.run(["git", "hash-object", "--stdin-paths"], cwd=str(c.RACINE), input="\n".join(f["chemin"] for f in F).encode(),
                            stdout=subprocess.PIPE, check=True).stdout.decode().split()
    controle("inventaire : identifiants de blob recalculés par git hash-object identiques",
             hashes == [f["blob_git"] for f in F])
    controle("inventaire : publication Cloudflare, deux calculs indépendants d'accord (git check-ignore / pathspec)",
             not A["totaux"]["desaccords_pathspec_git_check_ignore"])

    # ---- 2. objets Git ---------------------------------------------------------------------------------
    T = G["totaux"]
    controle("historique : somme des poids attribués par chemin = poids total des blobs",
             sum(e["disque_attribue"] for e in G["chemins"]) == T["disque_blobs"], f"{T['disque_blobs']} octets")
    controle("historique : somme par famille = poids total des blobs", sum(v["disque"] for v in G["par_famille"].values()) == T["disque_blobs"])
    controle("historique : chemins présents dans main = fichiers de l'inventaire", T["chemins_dans_main"] == len(F))
    controle("historique : somme des types d'objets = total", sum(v["disque"] for v in G["par_type"].values()) == T["disque_tous_objets"]
             and sum(v["nombre"] for v in G["par_type"].values()) == T["objets"])
    controle("historique : aucun blob sans chemin (tous retrouvés dans les diffs)", T["blobs_nommes_par_rev_list_seulement"] == 0)
    sim = c.DOSSIER / "AUDIT_SIMULATION_ALLEGEMENT.json"
    if sim.exists():
        S = json.loads(sim.read_text(encoding="utf-8"))["scenarios"]
        base = S.get("base")
        if base:
            ecart = abs(base["pack_octets"] - T["disque_tous_objets"])
            controle("historique : pack mesuré par la simulation ≈ somme des objets (écart < 0,01 %)",
                     ecart < 0.0001 * T["disque_tous_objets"] and base["objets"] == T["objets"],
                     f"pack {base['pack_octets']} / objets {T['disque_tous_objets']} (écart {ecart} o : en-tête du pack et repack de la copie)")
            controle("simulation : arbre de main de la base = total de l'inventaire", base["arbre_main_octets"] == total)
            controle("simulation : chaque scénario réduit (ou garde) le pack", all(s["pack_octets"] <= base["pack_octets"] for s in S.values()))

    # ---- 3. dépendances ---------------------------------------------------------------------------------
    lignes_source = {}
    mauvais = []
    nb = 0
    for cible, e in D["fichiers"].items():
        if cible not in par_chemin:
            mauvais.append(f"cible absente : {cible}")
        for r in e["references"]:
            if r["langage"] in ("python", "javascript", "html"):
                nb += 1
                src = r["source"]
                if src not in par_chemin:
                    mauvais.append(f"source absente : {src}")
                    continue
                if src not in lignes_source:
                    lignes_source[src] = (c.RACINE / src).read_text(encoding="utf-8", errors="replace").count("\n") + 1
                if not isinstance(r["ligne"], int) or not (1 <= r["ligne"] <= lignes_source[src]):
                    mauvais.append(f"ligne invalide : {src}:{r['ligne']}")
                if r["langage"] != "python" and r["methode"] == "exact":
                    texte = (c.RACINE / src).read_text(encoding="utf-8", errors="replace").splitlines()[r["ligne"] - 1]
                    if Path(r["motif"]).name.split("*")[0][:8] not in texte:
                        mauvais.append(f"motif absent de la ligne : {src}:{r['ligne']} {r['motif']}")
    controle("dépendances : chaque référence de code cite un fichier existant et une ligne existante", not mauvais,
             f"{nb} références vérifiées ; anomalies={mauvais[:5]}")
    controle("dépendances : chaque lecteur cité dans les listes a une référence détaillée",
             all(set(e["lecteurs"]) <= {r["source"] for r in e["references"]} for e in D["fichiers"].values()))

    # ---- 4. classement -----------------------------------------------------------------------------------
    present = [r for r in K["fichiers"] if r["present_dans_main"]]
    controle("classement : chaque fichier de l'arbre classé une et une seule fois",
             sorted(r["chemin"] for r in present) == sorted(par_chemin))
    controle("classement : décisions valides et lot renseigné pour chaque fichier à externaliser",
             all(r["decision"] in ("ne_jamais_toucher", "conserver", "externaliser", "historique_seulement") for r in K["fichiers"])
             and all(r["lot"] for r in K["fichiers"] if r["decision"] == "externaliser"))
    controle("classement : somme des octets par décision = total de l'arbre",
             sum(v["octets_arbre"] for v in K["par_decision"].values()) == total)
    controle("classement : composants protégés présents dans l'arbre", not K["composants_proteges_absents_de_l_arbre"])

    # ---- 5. périmètre : rien n'a changé hors du dossier d'audit ----------------------------------------
    modifies = subprocess.run(["git", "diff", "--name-only", sha], cwd=str(c.RACINE), stdout=subprocess.PIPE, check=True).stdout.decode().split()
    non_suivis = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=str(c.RACINE), stdout=subprocess.PIPE, check=True).stdout.decode().split()
    hors = [p for p in modifies + non_suivis if not p.startswith("audit_stockage/")]
    controle("périmètre : aucun fichier hors de audit_stockage/ ne diffère du SHA de référence", not hors, f"hors périmètre={hors[:10]}")

    echecs = [r for r in resultats if r["resultat"] != "OK"]
    c.ecrire_json(c.DOSSIER / "AUDIT_VERIFICATIONS.json", {
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reference": ref,
        "methode": __doc__.strip(), "controles": resultats, "echecs": len(echecs)})
    print(f"{len(resultats)} contrôles, {len(echecs)} échec(s)")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
