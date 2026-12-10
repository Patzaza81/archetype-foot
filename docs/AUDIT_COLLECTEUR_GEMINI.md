# Audit préalable : collecteur de renseignements Gemini (10/12/2026)

Audit en lecture seule. Aucun code, aucune donnée, aucun moteur modifié.
Mesures faites sur `main` (clone du 10/12/2026, assemblage généré le 10/12/2026 21:02 UTC).

## 0. Point bloquant : la règle « aucune API externe »

`docs/CLAUDE_DATA.md`, décisions du 24/09/2026 : « Aucune comparaison de cotes entre bookmakers, **aucune API externe** ».
Gemini est une API externe. Comme pour la levée du 19/10/2026 (cotes Football-Data pour l'évaluation), il faut une
**décision explicite de Patrick**, écrite dans `docs/CLAUDE_DATA.md`, qui en fixe le périmètre. Proposition :
« Gemini est autorisé à collecter des renseignements factuels sur les matchs à venir (absences, compositions, contexte),
en mode mesure d'abord ; jamais de statistiques de matchs, jamais de cote, jamais de calcul. »

## 1. État réel des données

| Donnée | Situation mesurée | Conséquence pour Gemini |
|---|---|---|
| Équipes des matchs à venir | 944 équipes dans `data/assemblage/equipes.json`, dont 349 couvertes par Football-Data | — |
| Matchs d'équipe | 13 199 : 5 537 Football-Data, 7 662 Matchendirect | — |
| Score à la mi-temps | 4 391 matchs (79 % des matchs Football-Data, 0 % des matchs Matchendirect) | Buts par période déjà **calculables** pour les équipes couvertes ; manquants seulement pour les championnats hors Football-Data |
| Cartons | 4 391 matchs, **par équipe** seulement | Les suspensions de joueurs ne sont pas calculables : rien par joueur |
| xG | 4 182 matchs | — |
| H2H (`cache_h2h.json`) | 941 entrées, **746 vides (79 %)** ; champs gardés : noms, score final, url. Pas de date, pas de mi-temps, pas de compétition | À expliquer avant tout ajout : vraie absence de confrontation ou page mal lue ? |
| Blessures, suspensions, incertains, compositions | Aucune collecte (seul `moteur_v2_6_9.py` note qu'il ne les prend pas en compte) | **Le vrai manque, c'est là que Gemini a sa place** |
| Matchs de demain | 265 dans `matchs_demain.json`, 139 après le filtre d'affichage (`precalcul.est_match_a_masquer`) | Voir le périmètre au §5 |

## 2. Ce que Gemini ne doit pas collecter

Les buts par mi-temps, le BTTS, les plus/moins par période et les scores ne doivent **pas** venir d'un modèle de langage :
- pour les équipes couvertes, ils se calculent déjà sur les données Football-Data, plus sûres ;
- pour les autres, c'est des milliers de nombres (7 662 matchs Matchendirect) : le risque d'invention est maximal et la
  vérification impossible à la main. Il faut d'abord voir si les pages de match Matchendirect donnent la mi-temps (à vérifier
  sur de vraies pages capturées, règle de `CLAUDE_DATA.md`) ;
- le contrat interdit d'estimer ou de remplacer une donnée manquante (`null` = marché écarté, décision du 24/09/2026).

Il en va de même pour le H2H : le chantier est de réparer la lecture (79 % de vides) et d'y garder la date, pas de le faire
écrire par Gemini.

## 3. Où le brancher sans rien casser

1. **Fichier séparé**, pas dans `equipes.json` (qui décrit des matchs passés, par équipe). Proposition :
   `data/renseignements/AAAA-MM-JJ.jsonl`, une ligne par fait : match_id, équipe, joueur, type (blessure, suspension,
   incertain, retour, composition, contexte), statut (confirmé, probable, incertain, introuvable), extrait cité, URL,
   date de publication, horodatage de consultation, modèle et version du prompt.
2. **Contrat** : lecture par `contrat_moteur.py` seulement, nouvelle `VERSION_CONTRAT`, mise à jour de
   `docs/CONTRAT_MOTEUR.md` et de `tests/test_contrat_moteur.py`.
3. **Anti-fuite** (`docs/CLAUDE_ARCHIVE.md`) : un fait n'est valable pour un match que si sa consultation précède le coup
   d'envoi ; figé au coup d'envoi ; ajouté à l'archive de test avec un nouveau `SCHEMA_VERSION`. Sans cela, aucun moteur
   ne pourra jamais être évalué avec ces données.
4. **Mode mesure d'abord**, comme `sources_calendrier/` : rien n'alimente les moteurs tant que le taux d'erreur n'est pas
   mesuré (faits annoncés comparés aux compositions officielles et feuilles de match).
5. **Pipeline** : étape séparée en `continue-on-error`, clé `GEMINI_API_KEY` en secret GitHub Actions ; un échec de Gemini
   ne doit jamais bloquer `precalcul.py`.

## 4. Vérification : la citation ne suffit pas

L'ancrage Google Search renvoie des références, mais une référence n'est pas une preuve : le vérificateur doit
télécharger lui-même la page citée et retrouver dans son texte le joueur, l'équipe et le statut annoncés. Sinon le fait
est « non vérifié » et n'est pas transmis. Contrôles en plus : nom d'équipe relié par `data/correspondances/`, date de
l'article antérieure au match et postérieure au match précédent de l'équipe, contradiction entre deux sources = statut
« incertain ».

## 5. Périmètre recommandé

Pas tous les matchs dans un premier temps : les **matchs filtrés** (139 demain), qui sont ceux que les moteurs peuvent
retenir. Un match n'est jamais écarté faute de renseignements sur les blessures, mais faute d'historique, et Gemini ne
doit pas fabriquer d'historique : passer sur les 126 autres ne ferait découvrir aucun match. Deux passages :
la veille au soir pour tous les matchs filtrés, puis environ 1 h 30 avant le coup d'envoi pour les matchs retenus par un
moteur, au moment où les compositions officielles sont publiées. On élargira si la mesure le justifie.

## 6. Ordre de travail proposé

1. Décision de Patrick sur la règle « aucune API externe » (§0) et sur le périmètre (§5).
2. Enquête sur les 79 % de H2H vides, indépendante de Gemini.
3. Branche `collecteur-renseignements` : collecteur + vérificateur + registre, mode mesure, tests, aucun moteur touché.
4. Deux à trois semaines de mesure, avec bilan du taux d'erreur.
5. Seulement ensuite : contrat v2, archive de test, puis étude de l'effet sur un moteur avant tout branchement.
