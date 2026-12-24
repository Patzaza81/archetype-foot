# Écart de division en coupe (23/12/2026)
Question de Patrick : intégrer l'écart de division entre les deux équipes.
Données publiques : `jalapic/engsoccerdata` (clone `eng`), `openfootball/deutschland` (`de`), `openfootball/england` (`en`), à cloner dans le dossier de travail, puis `base.py`, `fit.py`, `test_marches.py`.
4 990 matchs de coupe (Angleterre 1992-2024, 5 divisions ; Allemagne 2018-2025, 3 divisions), au moins 4 matchs de championnat au même lieu avant le match ; 3 150 entre divisions différentes.
Résultat : une division d'écart multiplie les buts par 1,221 pour l'équipe du dessus (intervalle 1,205-1,237) et les divise d'autant pour l'autre. Stable : 1,233 avant 2005, 1,208 de 2005 à 2018, 1,214 depuis 2019, 1,284 en Allemagne.
Contrôle sur 1 784 matchs depuis 2005 avec le facteur appris avant 2005, 18 marchés, règle « passé dans plus de la moitié des matchs des deux côtés » : 65,3 % (11 142 pronostics) sans correction, 69,0 % (11 021) avec ; retirés par la correction 51,1 %, ajoutés 65,7 %.
Limite : mesuré en Angleterre et en Allemagne seulement, à revoir avec les matchs de coupe réels du système.
