# Moteur Écart de force (Patrick, 29/12/2026)

Idée de Patrick : note d'une équipe = buts marqués par match − buts encaissés par match. L'écart des deux notes dit les forces en présence.
Le moteur analyse TOUS les matchs, produit SES PROPRES pronostics (aucun pari d'un autre moteur n'est lu), les explique et les suit au journal.

## Règle (Patrick, 29/12/2026)
1. Notes sur toute la saison avant le match, 5 matchs minimum par équipe, 4 au lieu du match ; championnat : 30 matchs joués minimum.
2. Écart + moyenne de buts du championnat → une chance par marché (`parametres.json`, courbes figées, 10 598 matchs de 2025-26). Classement non utilisé.
3. TROIS MARCHÉS SEULEMENT : extérieur ou nul (N2), domicile ou nul (1N), domicile ou nul + moins de 4,5 buts. Chance 0,70 ou plus ET cote BetPawa de
   1,26 à 1,30. Un pari par match : la plus forte chance. « Aucun pronostic » est valide.
4. Match sans pari : gardé au journal avec la raison.
5. L'explication montre SEULEMENT le vrai calcul (notes, écart, buts du championnat, chance, cote, bilan du marché), rien qui ne serve pas au choix.
6. ÉTOILE (Patrick, 29/12/2026) : écart en faveur de l'équipe du pari ≥ 1,60 ou chance ≥ 0,80 (les 10 % les plus hauts sur 4 saisons), avec le vrai
   bilan de ces paris : 144/202 (71 %) et 184/238 (77 %), contre 77,7 % pour tous. L'étoile signale un chiffre élevé, elle ne rend PAS le pari plus sûr.

## Choix des marchés (reconstitution, jamais bilan réel)
`etude_saisons.py`, Football-Data 2021-22 à 2024-25, 24 397 matchs jamais vus, cotes BetPawa estimées :
- la règle : 1773/2283 (77,7 %), par saison 77,4 / 78,5 / 77,6 / 77,0 % ; 2025-26 : 437/564 (77,5 %) ;
- archive ARCHETYPE, vraies cotes BetPawa, 29/09 → 28/12/2026 : 350/445 (78,7 %), cote moyenne 1,28 (équilibre : 78,1 %) ;
- N2 298/373 (79,9 %), 1N 1133/1466 (77,3 %), 1N −4,5 342/444 (77,0 %). Toutes cotes de 1,26 et plus : 5895/8378 (70,4 %).
Les trois marchés et la borne 1,30 ont été choisis en regardant ces 4 saisons ; l'archive de fin 2026 sert de contrôle.
Essayé et rejeté : monter la chance demandée (vers 70 % à tous les niveaux), réglage par marché sur 3 mois (83 % sur ces 3 mois, 67 % sur 4 saisons),
force des adversaires, même lieu, forme, tirs cadrés (aucun gain sur 2024-26).

## Fichiers
`moteur_ecart/regle.py`, `etude.py` (`ecrire` refait `parametres.json` : décision de Patrick), `etude_saisons.py`, `suivi.py`, `pronostics_ecart.html`,
`archetype_moteurs.js` (mode « ecart »), `moteurs.yml`, `tests/test_moteur_ecart.py`. Journal : `data/ecart/propre/`. L'ancien
`data/ecart/journal_2026-12.jsonl` (version du 29/12 qui reprenait les paris d'autres moteurs, refusée par Patrick) n'est plus lu.
