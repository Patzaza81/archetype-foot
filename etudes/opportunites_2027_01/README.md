# Étude du 01/01/2027 : scénarios de cotes BetPawa (moteur Opportunités)

Scripts bruts de l'étude, gardés pour mémoire (chemins de travail `/tmp/w`, non branchés au pipeline). Données : `Matches.csv`
(Football-Data, 2000-2026, 45 Mo, non versé au dépôt) et l'archive BetPawa `data/archive_test`.

| Script | Rôle |
|---|---|
| `ft.py`, `b1.py`, `b2.py` | variables de chaque match, calculées sur les matchs d'avant seulement |
| `mk.py` | marchés, cotes BetPawa, chance tirée des cotes, prix BetPawa moyen |
| `ml.py` | modèle à 109 variables contre la cote, années jamais vues |
| `ex2.py` | énumération des croisements de 2 à 8 critères, avec témoin au hasard |
| `op.py`, `exp.py` | recherche des scénarios par niveau de cote ; `exp.py` : bibliothèque large essayée (non retenue) et `chances.json` |
| `rkx.py` | comparaison des façons de classer les paris d'un jour |
| `bo.py` | coût moyen de chaque marché et effet du bonus combiné |
| `h2.py` | apport des moyennes de buts à cote égale, 20 saisons |
| `dump.py`, `marche.py` | note minimum du filtre léger : unique ou par marché |
| `large.py`, `large2.py` | filtre léger : deux conditions sur trois |
| `note.py`, `note_bilan.py` | choix de la note affichée sur la page |
| `sais5.py`, `comb.py` | test saison par saison et test honnête (2013-2026) ; combinés double chance |

Résultats et limites : `docs/MOTEUR_OPPORTUNITES.md`.
