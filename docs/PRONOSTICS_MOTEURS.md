# Pronostics des moteurs (Patrick, 20/12/2026)

Page `pronostics_moteurs.html`, code `moteur_moteurs/`, JS `archetype_moteurs.js`, données `data/moteurs/`, workflow `moteurs.yml`.

## Principe : la procédure des tickets du 20/12/2026, en entier
Patrick, 20/12/2026 : « il faut vraiment que la création de la nouvelle page respecte intégralement la procédure » (celle qui a composé ses
tickets des 19 et 20/12). La première version du matin (meilleure source seule, 3 pronostics par marché et par jour, absents non lus) ne la
suivait pas : remplacée par la version `2026-12-20b` ; ses gels restent dans le journal mais ne comptent ni dans la page ni dans le bilan
(`bilan_depuis_version`).

1. **Sources lues** (journaux gelés, lecture seule, `sources.py`) : Sigma, Sigma Europe, Trident (par palier), Pat sélection (Buts, Buts + points,
   Robustes, Classement), Élites, Analyse Verdict (par verdict TIENT / TIENT AVEC RÉSERVE, et par onglet : Catégories, Règles, Étude, +1,5,
   règle des buts, +2,5, −3,5 ; Top 20 exclu, supprimé le 18/12), Best sélection, Selector, Tickets de la note (et coriaces).
   Pour chaque pronostic : le dernier gel avant le coup d'envoi. Codes de marché ramenés à un code commun (`marches.canon`).
2. **Spécialistes** (`regle.specialites`, `regle.specialistes`) : bilan réel de chaque couple (source, marché), matchs terminés, cote 1,26 ou
   plus ; sont spécialistes TOUTES les sources dont la réussite dépasse 70 % (`reussite_min`) et la borne de Wilson 50 %. Un même pari de
   plusieurs sources compte une fois (source affichée : la mieux classée ; le nombre de sources n'est pas un critère, Patrick 19/12/2026).
3. **Règles d'ARCHETYPE** : moins de 3,5 buts = filtre de Robustes (`pat_selection.robuste.filtre_moins35`, décision lue dans le journal de
   Robustes) ; X1, X2, X1 + plus de 1,5, X1 + moins de 4,5 = avance au classement +1,0 (`pat_selection.classement.decision`).
4. **Au même lieu** : le pari rejoué sur les matchs de la saison, avant le match, de l'équipe qui reçoit à domicile et de celle qui se déplace
   à l'extérieur (4 matchs minimum chacune) ; il doit avoir gagné dans la majorité des matchs de CHAQUE équipe.
5. **Absents** : FotMob lit les absents de chaque match de la page (`config/fotmob.json` : `onglets_suivis` = catégories + moteurs,
   `page_moteurs`) ; affichés sur la carte (même bloc qu'Analyse Verdict). FotMob ne dit pas qui est titulaire : décision de Patrick.
6. **Les plus fiables seulement** : un pari est classé par la part de l'équipe la MOINS favorable (le classement « solides / fragiles » du
   20/12). Seuil des solides APPRIS sur les vrais paris gelés de la procédure (`regle.apprendre_seuil` : plus haute borne de Wilson ; recalculé
   à chaque passage). Au 20/12/2026 : 0,75 ; au-dessus 891 sur 1207 paris (73,8 %, 1037 matchs) contre 1809 sur 2504 pour tous les paris de
   la procédure (72,2 %, 1878 matchs), du 07/11 au 19/12/2026. Seuls les solides sont proposés, un pari par match (le plus fiable, puis la
   source la mieux classée) ; deux autres solides sous « Autres ». Les fragiles sont gelés aussi (`fiche.fragiles`), pour juger le seuil en réel.

Mesure sur les vrais paris gelés (20/12/2026, apprentissage avant une date, test après) : les sources spécialistes font 67,5 à 68,1 %
contre 63,8 à 64,8 % pour tous les pronostics ; le seuil au même lieu ajoute 1 à 2 points. C'est le choix des spécialistes qui fait l'essentiel.

## Journal et bilan
- `data/moteurs/journal_AAAA-MM.jsonl` (outils de `pat_selection/suivi.py`) : ligne « pronostic » gelée avant le coup d'envoi (la dernière
  compte), ligne « resultat » une fois le score connu, jamais modifiée.
- Bilan réel de la page : paris gelés avant le coup d'envoi, matchs terminés, au total, par marché et par source.
- Autonome, hors tickets ; aucun autre moteur n'est modifié.

## Tests
`tests/test_moteur_moteurs.py` : codes de marché reconnus et inconnus, règlement, choix de la meilleure source (seuils), pronostics retenus et
écartés (majorité au même lieu, moins de 4 matchs, cote sous 1,26, autre source que la meilleure).
