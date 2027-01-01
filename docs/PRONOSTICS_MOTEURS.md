# Pronostics des moteurs (Patrick, 20/12/2026)

Page `pronostics_moteurs.html`, code `moteur_moteurs/`, JS `archetype_moteurs.js`, données `data/moteurs/`, workflow `moteurs.yml`.

## Principe : la procédure des tickets du 20/12/2026, en entier
Patrick, 20/12/2026 : « il faut vraiment que la création de la nouvelle page respecte intégralement la procédure » (celle qui a composé ses
tickets des 19 et 20/12). La première version du matin (meilleure source seule, 3 pronostics par marché et par jour, absents non lus) ne la
suivait pas : remplacée par la version `2026-12-20b`, puis `2026-12-20c` (une seule source par marché, voir l'étape 2) ; ses gels restent dans le journal mais ne comptent ni dans la page ni dans le bilan
(`bilan_depuis_version`).

1. **Sources lues** (journaux gelés, lecture seule, `sources.py`) : Sigma, Sigma Europe, Trident (par palier), Pat sélection (Buts, Buts + points,
   Robustes, Classement), Élites, Analyse Verdict (par verdict TIENT / TIENT AVEC RÉSERVE, et par onglet : Catégories, Règles, Étude, +1,5,
   règle des buts, +2,5, −3,5 ; Top 20 exclu, supprimé le 18/12), Best sélection, Selector, Tickets de la note (et coriaces).
   Pour chaque pronostic : le dernier gel avant le coup d'envoi. Codes de marché ramenés à un code commun (`marches.canon`).
2. **La source la plus sûre de chaque marché** (`regle.specialites`, `regle.specialistes`) : bilan réel de chaque couple (source, marché),
   matchs terminés, chaque source comptée à sa propre cote (1,26 ; 1,24 pour le plus de 1,5 buts, règle de l'onglet Catégories du 24/11,
   `cote_min_marche`). Pour chaque marché, UNE source : la plus haute borne de Wilson, si sa réussite dépasse 70 % (`reussite_min`) et sa
   borne 50 % (procédure du 20/12 : « quel est le meilleur moteur ou onglet pour ce marché en terme de réussite »). Version 2026-12-20c,
   Patrick 20/12/2026 : « le marché +1,5 buts est plus stable sur l'onglet Catégories » (25 sur 29, chaque semaine 71 % ou plus, contre
   223 sur 303 pour le verdict TIENT, avec une semaine à 61 %) : la version b prenait toutes les sources au-dessus de 70 % et ne comptait
   les paris de Catégories qu'à 1,26 ou plus (17 sur 20), d'où le verdict TIENT devant. Bilan de la page depuis la version 2026-12-20c.
3. **Règles d'ARCHETYPE** : moins de 3,5 buts = filtre de Robustes (`pat_selection.robuste.filtre_moins35`, décision lue dans le journal de
   Robustes) ; X1, X2, X1 + plus de 1,5, X1 + moins de 4,5 = avance au classement +1,0 (`pat_selection.classement.decision`).
4. **Au même lieu** : le pari rejoué sur les matchs de la saison, avant le match, de l'équipe qui reçoit à domicile et de celle qui se déplace
   à l'extérieur (4 matchs minimum chacune) ; il doit avoir gagné dans la majorité des matchs de CHAQUE équipe.
5. **Absents** : FotMob lit les absents de chaque match de la page (`config/fotmob.json` : `onglets_suivis` = catégories + moteurs,
   `page_moteurs`) ; affichés sur la carte (même bloc qu'Analyse Verdict). FotMob ne dit pas qui est titulaire : décision de Patrick.
6. **Les plus fiables seulement** : un pari est classé par la part de l'équipe la MOINS favorable (le classement « solides / fragiles » du
   20/12). Seuil des solides APPRIS sur les vrais paris gelés de la procédure (`regle.apprendre_seuil` : plus haute borne de Wilson ; recalculé
   à chaque passage). Au 20/12/2026 (version c) : 0,727 ; au-dessus 556 sur 735 paris (75,6 %, 692 matchs) contre 1048 sur 1435 pour tous les paris
   de la procédure (73,0 %, 1278 matchs), du 07/11 au 19/12/2026. Seuls les solides sont proposés, un pari par match (le plus fiable, puis la
   source la mieux classée) ; deux autres solides sous « Autres ». Les fragiles sont gelés aussi (`fiche.fragiles`), pour juger le seuil en réel.

Mesure sur les vrais paris gelés (20/12/2026, apprentissage avant une date, test après) : les sources spécialistes font 67,5 à 68,1 %
contre 63,8 à 64,8 % pour tous les pronostics ; le seuil au même lieu ajoute 1 à 2 points. C'est le choix des spécialistes qui fait l'essentiel.

## Version 2026-12-20d (Patrick, 20/12/2026)
- Marchés écartés (`marches_exclus`, seuls ou dans un combiné, `regle.exclu`) : plus de 2,5 buts, les deux équipes marquent, pas de match nul
  (« n'importe quelle équipe gagne »).
- Plus de 1,5 buts : l'onglet Catégories TEL QUEL (`tels_quels`, `regle.choisir_sources`), sans les étapes 3 à 6 (sa règle vérifie déjà les deux
  équipes à leur lieu), prioritaire sur son match ; comme l'étoile en or de Robustes du 13/12/2026. Raison (Patrick : « tu as utilisé des
  chiffres non cohérents à l'onglet Catégories ») : dans l'étude de la version c, le plus de 1,5 venait surtout du verdict TIENT (39/56) et de
  l'onglet +1,5 (4/5), la meilleure source changeant de jour en jour ; sur les 29 plus de 1,5 de Catégories, l'étude n'en gardait que 10
  (7/10), et 18 des 19 qu’elle écartait avaient gagné. Maintenant : exactement les 25 sur 29 de l'onglet.
- Version 2026-12-20e (Patrick, 20/12/2026 : « les marchés handicap +1,5 buts n'existent pas ») : handicaps écartés (`prefixes_exclus` = « hcp_ »).
  Ils venaient de Sigma et du Selector (clés BetPawa `handicap_-1.5|exterieur` et `handicap_1.5|domicile`, lues sous le titre « 2-Way
  Handicap | Full Time » de betpawa.cm, `parse_betpawa_playwright.py`) ; Patrick ne les trouve pas sur sa page BetPawa.
- Bilan de la page depuis la version 2026-12-20e.

## Étude sur les matchs déjà joués (Patrick, 20/12/2026)
`python -m moteur_moteurs.etude` -> `docs/moteurs_etude.json`. RECONSTITUTION jour par jour, jamais comptée comme bilan réel : pour chaque
jour J, la source la plus sûre de chaque marché et le seuil sont appris sur les seuls matchs joués avant J, puis la procédure choisit parmi
les pronostics gelés pour J (match reporté : son dernier coup d'envoi seulement). Version e, 20/12/2026 : 386 sur 547 paris gagnés
(70,6 %, 547 matchs, du 08/11 au 19/12/2026), semaines de 61,1 % à 84,7 % (la première, 4/12, sans recul), cote moyenne 1,35,
rendement −5,5 %. Plus de 1,5 buts 25/29, X1 + moins de 4,5 27/32, X2 + moins de 4,5 11/13, moins de 3,5 7/7 ; points faibles :
l'équipe qui se déplace marque (33/53), l'équipe qui reçoit marque (60/90), l'équipe qui reçoit moins de 2,5 buts (56/84).

## Journal et bilan
- `data/moteurs/journal_AAAA-MM.jsonl` (outils de `pat_selection/suivi.py`) : ligne « pronostic » gelée avant le coup d'envoi (la dernière
  compte), ligne « resultat » une fois le score connu, jamais modifiée.
- Bilan réel de la page : paris gelés avant le coup d'envoi, matchs terminés, au total, par marché et par source.
- Autonome ; aucun autre moteur n'est modifié. Depuis le 01/01/2027, les pronostics des marchés confirmés alimentent des tickets (voir plus bas).

## Marchés confirmés (Patrick, 01/01/2027)
Patrick : « un marché peut avoir 70 % sur un moteur et avoir un taux de réussite supérieur à un marché qui a 74 % ». Onglet « Marchés
confirmés » (`#confirmes`), code `filtre.py`, réglages `parametres.json` (`filtre`). La liste « Tout » et son bilan ne changent pas.
- **Retenu** : 10 paris réglés ou plus sur la page et plus de 70 % de réussite sur tout son bilan. **En observation** : moins de 10 paris.
  **Écarté** : les autres. Statuts refaits à chaque passage : un marché écarté reste suivi dans « Tout » et revient si son bilan remonte.
- **Plus de 1,5 buts de Catégories** : toujours retenu, quel que soit son nombre de matchs (Patrick).
- Bilan d'un marché = `historique_filtre.jsonl` (reconstitution jour par jour du 08/11 au 31/12/2026, 460/652, figée) puis les paris du
  journal gelé à partir du 01/01/2027. Le statut est gelé avec le pari (`fiche.filtre`) ; bilan réel de l'onglet à part (`page_filtre`).

Étude (reconstitution, résultats connus avant chaque jour seulement, 08/11 -> 31/12/2026) : liste actuelle 460/652 (70,5 %) ; filtre
119/150 (79,3 %), 70/89 avant le 14/12 et 49/61 depuis. Minimum de 5 / 10 / 15 paris : 76,8 / 79,3 / 79,3 %. Bilan sur les 20 derniers
paris au lieu de tout : 74,1 % (non retenu). Plus de 70 % sur deux périodes dans chaque moteur : 71,4 % (non retenu).
LIMITE : la règle a été choisie en regardant ces mêmes résultats ; seul le bilan réel à partir du 01/01/2027 la confirmera.

## Tests
`tests/test_filtre_marches.py` : statuts, retour d'un marché écarté, statut gelé, tickets.
`tests/test_moteur_moteurs.py` : codes de marché reconnus et inconnus, règlement, choix de la meilleure source (seuils), pronostics retenus et
écartés (majorité au même lieu, moins de 4 matchs, cote sous 1,26, autre source que la meilleure).

## Affichage (01/01/2027)

En haut de la page : une carte avec icône par source (`pmMoteurs`), chiffres lus dans `data/moteurs/pronostics.json` ; « Trop peu de paris pour juger » sous 10 paris. La procédure s'affiche en étapes avec icônes. Aucun calcul ni moteur modifié.
