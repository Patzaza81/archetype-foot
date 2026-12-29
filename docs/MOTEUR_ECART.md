# Moteur Écart de force (Patrick, 29/12/2026)

Idée de Patrick : note d'une équipe = buts marqués par match − buts encaissés par match. L'écart des deux notes dit les forces en présence.
Le moteur analyse TOUS les matchs, produit SES PROPRES pronostics (aucun pari d'un autre moteur n'est lu), les explique et les suit au journal.

## Règle
1. Notes sur toute la saison avant le match, 5 matchs minimum par équipe, 4 au lieu du match ; championnat : 30 matchs joués minimum.
2. Écart + moyenne de buts du championnat → une chance par marché (`parametres.json`, courbes figées, 10 598 matchs de 2025-26). Classement non utilisé.
3. Un pari par match : la plus forte chance, 0,70 au moins, cote BetPawa ≥ 1,26. Marchés écartés par Patrick le 20/12 exclus.
4. Match sans pari : gardé au journal avec la raison.
5. L'explication d'un pari montre SEULEMENT le vrai calcul (Patrick, 29/12/2026) : notes, écart, buts du championnat, chance, choix du plus fort. Aucune
   donnée qui ne sert pas au choix (réussite au même lieu, buts attendus). La chance vient de tous les matchs 2025-26 ; à cote 1,26 ou plus, la réussite
   réelle est plus basse (voir Mesures).

## Mesures (reconstitution, jamais bilan réel), 28/09 → 28/12/2026
2988/4290 (69,7 %), décembre 994/1421 (70,0 %), cote moyenne 1,37. Essais sans gain : exiger le pari dans 60, 70 ou 80 % des matchs au même lieu,
choisir les marchés sur leur réussite passée, ne garder que les 3, 5 ou 10 meilleurs du jour.

## Fichiers
`moteur_ecart/regle.py`, `etude.py` (`ecrire` refait `parametres.json` : décision de Patrick), `suivi.py`, `pronostics_ecart.html`,
`archetype_moteurs.js` (mode « ecart »), `moteurs.yml`, `tests/test_moteur_ecart.py`. Journal : `data/ecart/propre/`. L'ancien
`data/ecart/journal_2026-12.jsonl` (version du 29/12 qui reprenait les paris d'autres moteurs, refusée par Patrick) n'est plus lu.
