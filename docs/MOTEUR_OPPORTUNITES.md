# Moteur Opportunités (Patrick, 01/01/2027)

Demande de Patrick : « détecter les meilleures opportunités avec un taux de réussite élevé et une cote conséquente », puis « implémente d'abord la
méthodologie complète », à tester sur les futurs matchs. Page `pronostics_opportunites.html`, code `moteur_opportunites/`, données `data/opportunites/`.

## Règle
1. Variables du match : cotes BetPawa sans marge (victoire, nul, plus de 2,5 buts), buts, points, séries et forme des deux équipes (au même lieu, sur la
   saison, sur 5 matchs), buts et nuls du championnat. Minimum : 4 matchs au même lieu, 6 sur la saison, 30 dans le championnat.
2. 95 scénarios figés (`scenarios.json`) : 2 ou 3 conditions, un marché, une bande de cote (1,26 à 1,35 ou 1,36 à 1,49), 3 au plus par marché et par bande.
   Trouvés sur 2005-2018, gardés s'ils font au moins 3 points de mieux que le marché sur 2005-2018 ET sur 2019-2026, et s'ils ne se recouvrent pas.
   Marchés exclus : plus de 2,5 buts, les deux marquent, handicaps. « Pas de match nul » est présent ici (il reste écarté de Pronostics des moteurs).
3. Chance affichée = cotes du match sans marge (`chances.json`, appris sur 121 847 matchs), jamais le taux passé du scénario.
4. Un pari par match : la plus forte chance. Le plus de 1,5 buts de l'onglet Catégories (gelé par Pronostics des moteurs) est pris tel quel, en priorité ;
   sa chance vient aussi de ses cotes, et son vrai bilan est affiché à côté.
5. Tickets du jour : les 3 et les 5 paris aux plus fortes chances, 2 du même championnat au plus. Gelés ; un ticket commencé ne change plus.
6. Juge des scénarios (`regle.juger`) : vrais gagnés contre attendus (somme des chances). Plus de 1,645 écart-type au-dessus : « confirmé » ; au-dessous :
   « écarté », plus proposé mais toujours suivi, il peut revenir. Lu seulement si 5 gains et 5 pertes sont attendus.

## Ce que l'étude a montré (à lire avant toute promesse)
- Contrôle sur BetPawa, matchs jamais utilisés (reconstitution, 28/09 → 31/12/2026) : 938/1344 (69,8 %), 949 attendus d'après les cotes. Cote 1,26 à 1,35 :
  538/744 (72,3 %) ; 1,36 à 1,49 : 400/600 (66,7 %). Tickets de 3 : 26/73, 30 attendus, retour 0,76 ; tickets de 5 : 10/54, 12,5 attendus, retour 0,69.
- La chance calculée est donc juste, mais le taux passé d'un scénario est trop beau : une fois la cote connue, il n'ajoute rien de mesurable
  (coefficient −0,006, non significatif). Un modèle à 109 variables et environ 40 millions de croisements donnent la même réponse.
- Le moteur sert à trouver les paris à fort taux, à suivre chaque scénario en réel et à garder ceux qui font vraiment mieux que la cote. Aucun gain n'est prouvé.

## Fichiers
`regle.py` (mesures, chance, choix, juge, tickets), `suivi.py` (gel, résultats, page), `controle.py` (reconstitution ; `ecrire` range le résultat dans
`scenarios.json`), `archetype_moteurs.js` (mode « opportunites »), `moteurs.yml`, `tests/test_moteur_opportunites.py`, étude `etudes/opportunites_2027_01/`.
Changer les scénarios = décision de Patrick et nouvelle `version`.
