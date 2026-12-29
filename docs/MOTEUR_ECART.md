# Moteur Écart de force (Patrick, 29/12/2026)

Idée de Patrick : note d'une équipe = buts marqués par match − buts encaissés par match. L'écart des deux notes dit les forces en présence.
Le moteur analyse TOUS les matchs, produit SES PROPRES pronostics (aucun pari d'un autre moteur n'est lu), les explique et les suit au journal.

## Règle
1. Notes sur toute la saison avant le match, 5 matchs minimum par équipe, 4 au lieu du match ; championnat : 30 matchs joués minimum.
2. Écart + moyenne de buts du championnat → une chance par marché (`parametres.json`, courbes figées, 10 598 matchs de 2025-26). Classement non utilisé.
3. Réglage PAR MARCHÉ (Patrick, 29/12/2026) : la chance annoncée est corrigée marché par marché sur les matchs réels cotés 1,26 ou plus (`reglage`,
   `regle.reelle`). Il faut 0,70 RÉGLÉ partout, donc un seuil annoncé différent selon le marché (`regle.seuil`) : 72,8 % pour le plus de 1,5 buts, 80,9 % pour
   le moins de 4,5. Un pari par match : la plus forte chance réglée, cote BetPawa ≥ 1,26. Marchés écartés par Patrick le 20/12 exclus.
4. Match sans pari : gardé au journal avec la raison.
5. L'explication d'un pari montre SEULEMENT le vrai calcul (Patrick, 29/12/2026) : notes, écart, buts du championnat, chance, choix du plus fort. Aucune
   donnée qui ne sert pas au choix (réussite au même lieu, buts attendus). La chance vient de tous les matchs 2025-26 ; à cote 1,26 ou plus, la réussite
   réelle est plus basse (voir Mesures).

## Mesures (reconstitution, jamais bilan réel)
Semaine par semaine, réglage appris seulement sur les matchs d'avant, 09/11 → 28/12/2026 : 961/1358 (70,8 %), annoncé 72,6 %, cote moyenne 1,36 ;
décembre 576/822 (70,1 %). Sans réglage, même période : 1673/2373 (70,5 %). Le réglage rend le pourcentage affiché plus vrai et enlève près de la
moitié des paris ; il n'augmente presque pas la réussite. Essais sans gain : seuils par marché choisis à 72, 74 ou 76 % de réussite passée (dernières
semaines : 57 à 67 %), avance sur la fréquence normale du marché, réussite au même lieu, 3 à 10 meilleurs du jour.

## Fichiers
`moteur_ecart/regle.py`, `etude.py` (`ecrire` refait `parametres.json` : décision de Patrick), `suivi.py`, `pronostics_ecart.html`,
`archetype_moteurs.js` (mode « ecart »), `moteurs.yml`, `tests/test_moteur_ecart.py`. Journal : `data/ecart/propre/`. L'ancien
`data/ecart/journal_2026-12.jsonl` (version du 29/12 qui reprenait les paris d'autres moteurs, refusée par Patrick) n'est plus lu.
