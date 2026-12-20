# Pronostics des moteurs (Patrick, 20/12/2026)

Page `pronostics_moteurs.html`, code `moteur_moteurs/`, JS `archetype_moteurs.js`, données `data/moteurs/`, workflow `moteurs.yml`.

## Principe
Chaque moteur et chaque onglet d'ARCHETYPE a un marché où il réussit le mieux. La page prend, sur chaque marché, la source au meilleur
bilan RÉEL et ne garde que ses pronostics.

1. **Sources lues** (journaux gelés, lecture seule, `sources.py`) : Sigma, Sigma Europe, Trident (par palier), Pat sélection (Buts, Buts + points,
   Robustes, Classement), Élites, Analyse Verdict (par verdict TIENT / TIENT AVEC RÉSERVE, et par onglet : Catégories, Règles, Étude, +1,5,
   règle des buts, +2,5, −3,5 ; Top 20 exclu, supprimé le 18/12), Best sélection, Selector, Tickets de la note (et coriaces).
   Pour chaque pronostic : le dernier gel avant le coup d'envoi. Codes de marché ramenés à un code commun (`marches.canon`).
2. **Spécialités** (`regle.specialites`) : bilan réel de chaque couple (source, marché), matchs terminés, cote 1,26 ou plus.
3. **Meilleure source d'un marché** (`regle.meilleures`) : la plus haute borne basse de Wilson à 95 % (à égalité : plus de paris), parmi les
   sources qui proposent encore ce marché sur un match à venir, et seulement si sa réussite réelle DÉPASSE 70 % (`reussite_min`, seuil de
   Pat sélection et de l'onglet Étude) et si sa borne dépasse 50 % (majorité sûre : 1 sur 1 ne prouve rien).
4. **Vérifications de chaque pronostic** (`regle.evaluer`) :
   - cote BetPawa 1,26 ou plus ;
   - règles d'ARCHETYPE du marché : moins de 3,5 buts = filtre de Robustes (`pat_selection.robuste.filtre_moins35`, décision lue dans le
     journal de Robustes) ; X1, X2, X1 + plus de 1,5, X1 + moins de 4,5 = avance au classement +1,0 (`pat_selection.classement.decision`) ;
     les autres règles (−3,5 de Catégories, filtre du championnat) sont déjà appliquées par la source ;
   - au même lieu : le pari rejoué sur les matchs de la saison, avant le match, de l'équipe qui reçoit à domicile et de celle qui se déplace
     à l'extérieur (4 matchs minimum chacune, règle de Patrick) ; il doit avoir gagné dans la majorité des matchs de CHAQUE équipe.
5. **Un pari par match** : le pari retenu de la source à la plus haute borne (puis meilleur accord au même lieu). Deux autres pronostics
   qui passent sont affichés sous « Autres ».
6. **Les meilleurs seulement** (Patrick, 20/12/2026 : « c'était censé être les meilleurs ») : par jour et par marché, les 3 meilleurs
   (`par_marche_jour`, méthode du 20/12 : « les 3 meilleurs de chaque marché »), classés par l'accord au même lieu de l'équipe la moins
   favorable, puis des deux équipes ensemble, puis le bilan de la source (`suivi.garder_meilleurs`). Les matchs déjà commencés comptent
   dans les 3 ; les autres pronostics sont gelés « ecarte » avec la raison.

Chaque carte montre la justification : bilan réel de la source, résultats au même lieu, buts marqués et encaissés des deux équipes, règles
passées, puis la carte d'Analyse Verdict du match (tableau des deux équipes, derniers matchs).

## Journal et bilan
- `data/moteurs/journal_AAAA-MM.jsonl` (outils de `pat_selection/suivi.py`) : ligne « pronostic » gelée avant le coup d'envoi (la dernière
  compte), ligne « resultat » une fois le score connu, jamais modifiée.
- Bilan réel de la page : paris gelés avant le coup d'envoi, matchs terminés, au total, par marché et par source.
- Autonome, hors tickets ; aucun autre moteur n'est modifié.

## Tests
`tests/test_moteur_moteurs.py` : codes de marché reconnus et inconnus, règlement, choix de la meilleure source (seuils), pronostics retenus et
écartés (majorité au même lieu, moins de 4 matchs, cote sous 1,26, autre source que la meilleure).
