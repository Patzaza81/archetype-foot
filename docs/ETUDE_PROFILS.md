# Étude des profils gagnants et filtre quotidien (Patrick, 18/12/2026)

Branche `etude-profils` (rien sur main, aucun moteur ni page modifiés). Code `etude_profils/`, données `data/etude_profils/`.

## Demande
Vérifier tous les matchs de la saison dans ARCHETYPE Foot, trouver les profils gagnants qui reviennent sur tous les paramètres vérifiables
(championnat, buts marqués, buts encaissés, écart de points, croisements), puis les équipes qui sortent du lot ; passer chaque jour tous les
matchs disponibles dans ce filtre.

## Données
- Archive de test (`archive_donnees_test.lire_archive`) : 4 592 matchs terminés du 28/09 au 16/12/2026, 172 championnats.
- Chaque équipe : 4 matchs minimum au même lieu ; toutes les mesures avec les seuls matchs joués AVANT le match (anti-fuite de l'archive).
- Paris jugés seulement si la cote BetPawa figée avant le match est ≥ 1,26.
- Mesures (`etude/construit.py`) : à son lieu (buts marqués / encaissés, victoires, nuls, défaites, cage inviolée, matchs sans marquer,
  2 buts marqués ou encaissés, plus de 2,5, moins de 3,5, les deux marquent, points par match, différence), toute la saison (points par match,
  différence), 5 derniers matchs, écart de points et de points par match, croisements (attaque à son lieu + défense adverse à son lieu),
  total et écart croisés, moyennes du championnat (matchs déjà joués), xG Football-Data quand il existe.

## Méthode (sans seuil posé à la main)
- Seuils = déciles des données ; conditions simples et paires de conditions (`etude/cherche2.py`).
- Trois périodes : P1 28/09-07/11, P2 08/11-28/11, P3 29/11-16/12. Recherche sur P1 + P2 (le profil doit tenir sur les DEUX), jugement sur P3 jamais vue.
- Premier essai sur deux périodes (`etude/cherche.py`) : la plupart des profils à 75-97 % retombent près de la moyenne ensuite ; d'où les trois périodes.

## Évidences
1. L'écart de points par match est le paramètre le plus régulier (domicile ou nul : 47 % → 85 % du plus faible au plus fort écart, même chose
   sur les trois périodes), mais la cote le reflète déjà (`etude/courbes.py`).
2. Profils validés sur P3 (réussite saison / P1 / P2 / P3) : voir `PROFILS` dans `etude_profils/filtre.py` (11 profils, 70 à 87 %).
3. Championnats réguliers sur les trois périodes (`etude/ligues.py`) : `LIGUES` dans `filtre.py`.
4. Équipes (`etude/equipes.py`, `eval_eq.py`, `double.py`, `fiables.py`) : la régularité d'une seule équipe à son lieu prédit à peine mieux
   que la moyenne du marché ; les deux équipes d'accord : +3 à +5 points seulement ; équipe dont le signal (80 % ou plus sur 5 matchs ou plus à
   son lieu) s'est déjà confirmé 4 fois ou plus : 77 % sur P3 contre 63 % ; mais dans le filtre (cote ≥ 1,26) elle seule fait 65 % :
   elle n'est JAMAIS proposée seule, elle sert de confirmation.
5. Ne tiennent pas : victoires sèches, gros écarts, handicaps −1,5, « les deux marquent », nul (sauf Série C Girone A).

## Filtre quotidien (`etude_profils/lancer.sh`)
- `donnees.py` : mêmes mesures pour les matchs terminés et à venir. `filtre.py` : chaque match à venir passe dans les 11 profils, les 7 championnats
  et les équipes fiables ; un pari par match, le plus précis ; paliers selon la précision mesurée en rejeu sans fuite sur P3 (`REJEU=2026-11-29`) :
  Accord de sources (2 sources ou plus sur le même marché) 85 % (47 paris), Fort (source à 80 % ou plus) 81,6 % (207), Bon (75-79 %) 77,2 % (171).
  Faible (moins de 75 %) jamais proposé.
- Gel AVANT le coup d'envoi dans `data/etude_profils/journal.jsonl` (ajout seulement, nouvelle ligne seulement si le pari change) ; résumé du jour
  `data/etude_profils/selection_AAAA-MM-JJ.md`.
- Bilan réel : `python -I etude_profils/bilan.py [depuis]` (dernier gel avant le coup d'envoi, matchs terminés seulement).

## Limites
P3 ne couvre que trois semaines ; les précisions des paliers ont été mesurées sur cette même période : seul le bilan réel du journal les confirmera.
