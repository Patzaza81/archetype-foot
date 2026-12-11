# Renseignements Gemini (10/12/2026)

Code `renseignements/` · réglages `config/renseignements.json` · registre `data/renseignements/` · workflow
`.github/workflows/renseignements.yml` · tests `tests/test_renseignements.py` · audit préalable
`docs/AUDIT_COLLECTEUR_GEMINI.md` · décision `docs/CLAUDE_DATA.md` (10/12/2026).

## Pourquoi

Les moteurs ne connaissent que les matchs passés. Ils ignorent qu'un attaquant est blessé, qu'un défenseur est
suspendu ou que la composition officielle aligne des remplaçants. Gemini, avec la recherche Google, collecte ces
**faits** avant le match. ARCHETYPE Foot reste le seul à décider : Gemini ne modifie aucune probabilité.

## Ce que Gemini collecte, et ce qu'il ne collecte jamais (Patrick, 10/12/2026)

| Collecté | Jamais |
|---|---|
| blessure, suspension, incertain, retour, composition officielle, composition probable, entraîneur, contexte | scores, buts, mi-temps, cartons, H2H, statistiques, cotes, avis, probabilités |

Les statistiques de match restent calculées sur Football-Data et Matchendirect. Le H2H et les mi-temps manquantes sont
des chantiers de collecte classique (voir l'audit), pas des tâches pour Gemini.

## Gratuit, sans aucun paiement (condition de Patrick)

- Clé créée dans Google AI Studio, sur un projet **sans facturation**, rangée dans le secret GitHub `GEMINI_API_KEY`.
  Ne jamais activer la facturation sur ce projet : il passerait au niveau payant.
- Modèle `gemini-2.5-flash` (`config/renseignements.json`). Selon les sources consultées le 10/12/2026, la recherche
  Google y est gratuite jusqu'à environ 500 requêtes par jour, et elle ne l'est pas pour Gemini 3. À confirmer dans
  AI Studio : la page officielle n'a pas pu être lue.
- **Une requête par match et par passage** (les deux équipes ensemble). Plafond `plafond_requetes_jour` = 400,
  compté dans le fuseau du Pacifique, où Google remet le quota à zéro (`data/renseignements/quota.json`).
- Plafond atteint ou refus de quota (HTTP 429) : arrêt pour la journée, matchs restants notés `quota`. Jamais de
  nouvel essai en boucle, jamais de changement de modèle.

## Matchs suivis : Analyse Verdict, Catégories, Best sélection (Patrick, 11/12/2026)

Lus dans `data/verif_pronostics/page_verif.json`, la page Analyse Verdict elle-même. Best sélection choisit ses paris
parmi ceux de l'onglet Catégories (`archetype_verif.js`, `calculerBestSelection`) : suivre Catégories couvre Best
sélection. Chaque ligne du registre porte `onglets` : `verdict` (au moins un pari sur la page) et/ou `categories`.

| Passage | Quand | Matchs |
|---|---|---|
| `veille` | chaque jour à 17 h 41 UTC | matchs à venir du lendemain qui ont au moins un pari sur Analyse Verdict ; ceux de Catégories (et Best sélection) d'abord, puis par heure de coup d'envoi |
| `avant_match` | toutes les heures (minute 23) | matchs de Catégories (et Best sélection) dont le coup d'envoi est dans 60 à 150 min, au moment où sortent les compositions officielles |

Mesuré sur la page du 10/12/2026 : 48 matchs le 11/12 (dont 23 de Catégories), 167 le samedi 12/12 (dont 82).
Un samedi chargé : environ 167 + 82 ≈ 250 requêtes, sous le plafond de 400. Si le plafond est atteint, l'ordre de la
veille garantit que Catégories et Best sélection passent en premier.
Un match déjà collecté (`ok` ou `introuvable`) dans un passage n'est pas recollecté ; un échec l'est au passage suivant.

## Vérification : la citation ne suffit pas

Gemini doit donner, pour chaque fait, l'URL de la page et un extrait copié mot pour mot. `verification.py` télécharge
la page et exige **tout** :
1. page lisible ;
2. domaine présent parmi les sources que la recherche Google a réellement rendues (ancrage) ;
3. équipe nommée sur la page ;
4. joueur nommé (fait sur un joueur), ou au moins 8 titulaires (composition donnée avec ses joueurs) ;
5. extrait retrouvé (exact, ou 85 % de ses mots), à défaut un mot du type de fait (blessé, suspendu, ...) ;
6. date de publication non postérieure à la consultation.

Sinon `non_verifie`, avec ses raisons. Champs inconnus retirés, entrées mal formées écartées et gardées pour contrôle :
rien n'est complété.

## Registre (`data/renseignements/AAAA-MM-JJ.jsonl`, date du match, en ajout seulement)

- Ligne `collecte`, une par match et par passage : `resultat` = `ok` | `introuvable` (aucun fait) | `erreur` |
  `reponse_illisible` (texte gardé) | `quota` ; requêtes Google lancées, sources de l'ancrage, entrées écartées.
- Ligne `fait`, une par fait : `nature: "information"`, équipe, joueur, `categorie`, `statut_annonce` (confirme,
  probable, incertain), détail, extrait, URL, date de publication, `verification`, `consulte_le`,
  `coup_d_envoi_utc`, `transmissible`.
- **Anti-fuite** : `transmissible` = vérifié **et** consulté avant le coup d'envoi. Rien n'est réécrit : une blessure
  annoncée le matin et un retour annoncé le soir restent deux lignes, chacune avec son heure.

Les quatre niveaux restent séparés : un fait (ce registre) ≠ une information provisoire (`statut_annonce`) ≠ une
analyse (jamais demandée à Gemini, jamais gardée) ≠ une décision statistique (moteurs seulement).

## Mode mesure

Rien ne lit ce registre en dehors du bilan : aucun moteur, aucune page, aucun ticket, aucun contrat.
`python -m renseignements.bilan` → `data/renseignements/bilan.json` : matchs couverts, faits par catégorie, taux de
vérification, raisons de refus, usage du quota.

Étapes suivantes, chacune sur décision de Patrick :
1. Mesurer la **justesse** des faits : confronter les absences annoncées aux compositions réelles du match.
2. Si la mesure est bonne : `contrat_moteur.py` (nouvelle `VERSION_CONTRAT`), archive de test (nouveau
   `SCHEMA_VERSION`, figé au coup d'envoi), puis étude de l'effet sur un moteur avant tout branchement.

## Commandes

```bash
python -m renseignements.collecte --passage veille --essai              # sélection + consigne, aucun appel
python -m renseignements.collecte --passage veille [--date AAAA-MM-JJ] [--max N]
python -m renseignements.collecte --passage avant_match
python -m renseignements.bilan [--jours 14]
```
Sans `GEMINI_API_KEY`, la collecte n'appelle rien et n'écrit rien.
