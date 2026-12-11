# Audit préalable : collecteur de renseignements Gemini (10/12/2026)

Audit en lecture seule. Aucun code, aucune donnée, aucun moteur modifié.
Mesures faites sur `main` (clone du 10/12/2026, assemblage généré le 10/12/2026 21:02 UTC).

## 0. Décision de Patrick (10/12/2026) : règle levée, sans aucun paiement

La règle « aucune API externe » (`docs/CLAUDE_DATA.md`, 24/09/2026) est levée pour Gemini seulement, à condition de
**ne rien payer** pour l'API. Le texte de la décision est dans `docs/CLAUDE_DATA.md`.

Ce que la gratuité impose (chiffres à confirmer dans Google AI Studio : les sources consultées le 10/12/2026 se
contredisent, et la page officielle des tarifs n'était pas lisible depuis la session) :
- d'après la page de tarifs de Google, la recherche Google n'est **pas** offerte au niveau gratuit pour Gemini 3 ;
  pour Gemini 2.5 Flash et Flash-Lite, elle le serait jusqu'à environ **500 requêtes ancrées par jour**, partagées
  avec les autres requêtes du même modèle ;
- le projet Google ne doit **pas** avoir de facturation activée : sinon il passe au niveau payant ;
- le collecteur fixe son propre plafond quotidien sous le quota, et un refus de quota = « non collecté ».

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

> **Remplacé par la décision de Patrick du 11/12/2026** : matchs d'Analyse Verdict, de Catégories et de Best
> sélection (voir `docs/RENSEIGNEMENTS_GEMINI.md`). Le texte ci-dessous est la proposition initiale.

Le quota gratuit tranche : **une requête par match et par passage** (les deux équipes dans la même requête).
- Passage de la veille au soir sur les **matchs filtrés** (139 le 11/12/2026) ;
- passage environ 1 h 30 avant le coup d'envoi, au moment des compositions officielles, pour les seuls matchs
  retenus par un moteur.

Ordre de grandeur : 139 + quelques dizaines ≈ 200 requêtes par jour, sous les ~500 gratuites, avec une marge pour les
relances et les journées chargées du week-end. Tous les matchs (265) sur deux passages dépasseraient le quota.
Un match n'est jamais écarté faute de renseignements sur les blessures, mais faute d'historique : passer sur les
matchs non filtrés ne ferait découvrir aucun match.

## 6. Ordre de travail proposé

1. ~~Décision de Patrick sur la règle « aucune API externe »~~ : levée le 10/12/2026, sans paiement (§0). Patrick crée
   une clé API gratuite dans Google AI Studio (projet sans facturation) et l'ajoute en secret GitHub `GEMINI_API_KEY`.
2. Enquête sur les 79 % de H2H vides, indépendante de Gemini.
3. Branche `collecteur-renseignements` : collecteur + vérificateur + registre, mode mesure, tests, aucun moteur touché.
4. Deux à trois semaines de mesure, avec bilan du taux d'erreur.
5. Seulement ensuite : contrat v2, archive de test, puis étude de l'effet sur un moteur avant tout branchement.
