"""Liste lisible, classée, de tous les fichiers de l'arbre de référence → LISTE_CLASSEE_FICHIERS.md.

Ordre : ne jamais toucher, conserver, externaliser (lot 1 à 7) ; dans chaque groupe, du plus lourd au plus léger
(poids dans l'historique Git, puis taille dans l'arbre). Source unique : AUDIT_CLASSEMENT.json.

Usage : python audit_stockage/liste_classee.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

TITRES = {"ne_jamais_toucher": "Ne jamais toucher", "conserver": "Conserver dans Git", "externaliser": "Externaliser"}
RISQUES = {"eleve": "élevé", "moyen": "moyen", "faible": "faible", None: ""}


def mio(o):
    return f"{o / 1048576:.2f}"


def main():
    K = json.loads((c.DOSSIER / "AUDIT_CLASSEMENT.json").read_text(encoding="utf-8"))
    ref = K["reference"]
    fichiers = [f for f in K["fichiers"] if f["present_dans_main"]]
    lignes = [
        "# Liste classée des fichiers — Mission 1",
        "",
        f"Arbre de `main` au SHA `{ref['sha_reference']}` ({len(fichiers)} fichiers). Proposition, aucune décision appliquée.",
        "Colonnes : taille dans l'arbre (brute) et poids de toutes ses versions dans l'historique Git (compressé dans le pack, deltas compris,",
        "donc parfois plus petit que la taille brute) en Mio, commits de main en 30 jours,",
        "risque d'un déplacement, raison principale. Le détail (tous les motifs, lecteurs, pages) est dans `AUDIT_CLASSEMENT.json`",
        "et `AUDIT_DEPENDANCES_DONNEES.json`.",
        "",
    ]
    groupes = [("ne_jamais_toucher", None), ("conserver", None)] + [("externaliser", lot) for lot in range(1, 8)]
    for decision, lot in groupes:
        sel = [f for f in fichiers if f["decision"] == decision and (lot is None or f["lot"] == lot)]
        sel.sort(key=lambda f: (-f["historique_disque_octets"], -f["taille_octets"], f["chemin"]))
        titre = TITRES[decision] + (f" — lot {lot} : {K['lots'][str(lot)]}" if lot else "")
        lignes += [f"## {titre}", "",
                   f"{len(sel)} fichiers, {mio(sum(f['taille_octets'] for f in sel))} Mio dans l'arbre, "
                   f"{mio(sum(f['historique_disque_octets'] for f in sel))} Mio dans l'historique (toutes versions).", "",
                   "| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |", "|---|---:|---:|---:|---|---|"]
        for f in sel:
            raison = (f["motifs"][0] if f["motifs"] else "").replace("|", "/")
            lignes.append(f"| `{f['chemin']}` | {mio(f['taille_octets'])} | {mio(f['historique_disque_octets'])} | "
                          f"{f['commits_main_30j']} | {RISQUES[f['risque']]} | {raison} |")
        lignes.append("")
    (c.DOSSIER / "LISTE_CLASSEE_FICHIERS.md").write_text("\n".join(lignes), encoding="utf-8")
    print(f"{len(fichiers)} fichiers listés")


if __name__ == "__main__":
    main()
