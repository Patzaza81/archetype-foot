# Moteur Scénarios (Patrick, 21/12/2026)

Code `moteur_scenarios/`, données `data/scenarios/`, affiché sur sa PROPRE page `pronostics_scenarios.html`
(onglet « Moteur Scénarios » de la barre, juste à côté de « Pronostics des moteurs » ; Patrick, 21/12/2026 : chacun son onglet, rien
de mélangé ; même JS `archetype_moteurs.js`, `<body data-pm-mode="scenarios">` ; la page Pronostics des moteurs ne lit plus rien des
Scénarios), passage dans le workflow `moteurs.yml`.

Patrick : « il y a forcément des pronostics qui en amènent d'autres […] tu as des échantillons de plusieurs saisons ». Le moteur repère les
**profils de match qui amènent un pari**.

## Profil d'un match
Six mesures au même lieu, sur les 10 derniers matchs de la saison à ce lieu (5 minimum, comme Pat sélection) : buts marqués (hM) et
encaissés (hE) et points par match (hP) de l'équipe qui reçoit à domicile ; les mêmes (aM, aE, aP) pour l'équipe qui se déplace à
l'extérieur (`regle.profil`).

## Choix des scénarios (`python -m moteur_scenarios.etude` -> `moteur_scenarios/scenarios.json`, FIGÉ : le refaire = décision de Patrick)
- Base : Football-Data figée de Pat sélection (`data/pat_selection/base_historique.csv.gz`), 118 634 matchs 2005-2026 avec les deux profils.
- Essais : chaque mesure seule ou deux mesures ensemble, seuils de buts 0,6 à 2,4 et de points 0,8 à 2,4, « ou moins » et « ou plus »
  (4 608 profils), sur 39 marchés BetPawa (sans les marchés écartés par Patrick le 20/12 : plus de 2,5, les deux équipes marquent, pas de
  match nul, handicaps).
- Gardés si : 80 % ou plus sur la découverte (saisons 2005-2017) ET sur le contrôle (2018-2026, jamais vu), 300 matchs au moins chacun,
  8 points ou plus au-dessus de la fréquence normale du marché sur le contrôle (1 065 scénarios) ; puis, saison en cours (archive ARCHETYPE,
  vraies cotes BetPawa 1,26 ou plus), 20 matchs au moins et 80 % ou plus : **38 scénarios** (21/12/2026), sur 5 marchés : l'équipe qui
  reçoit moins de 2,5 buts (13), l'équipe qui se déplace marque (11), l'équipe qui reçoit marque (6), plus de 1,5 buts (5), X1 (3).

## Pronostics
Pour un match à venir : tous les scénarios remplis dont le pari est coté 1,26 ou plus sur BetPawa (1,23 ou plus pour le plus de 1,5
buts, l'équipe qui reçoit marque et l'équipe qui se déplace marque : Patrick, 21/12/2026, `cote_min_marche` de `scenarios.json` ; la
vérification des scénarios sur la saison reste faite à 1,26) ; un pari par match, celui du scénario à
la plus haute borne de Wilson sur le contrôle ; deux autres affichés (« Autres scénarios remplis »). La carte montre la condition, le
résultat sur 2018-2026 et sur la saison, le profil du match, et la carte d'Analyse Verdict (absents FotMob compris quand le match est lu).

## Journal et bilan
`data/scenarios/journal_AAAA-MM.jsonl` (outils de `pat_selection/suivi.py`) : pronostic gelé avant le coup d'envoi (la dernière ligne compte),
résultat ensuite ; bilan réel = paris gelés avant le coup d'envoi, matchs terminés. Autonome, hors tickets ; il ne modifie aucun moteur.

## Tests
`tests/test_moteur_scenarios.py` : profil (10 derniers, 5 minimum), conditions (3 cas qui passent, 3 qui ne passent pas), cotes BetPawa,
choix du scénario le plus sûr, cote trop basse ou absente.
