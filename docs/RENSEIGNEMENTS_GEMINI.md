# Renseignements Gemini (10/12/2026)

Code `renseignements/` · réglages `config/renseignements.json` · registre `data/renseignements/` · workflow
`.github/workflows/renseignements.yml` · tests `tests/test_renseignements.py` · audit préalable
`docs/AUDIT_COLLECTEUR_GEMINI.md` · décision `docs/CLAUDE_DATA.md` (10/12/2026).

> **État au 11/12/2026 : EN PAUSE** (workflow `renseignements.yml` désactivé sur GitHub). Premiers essais réels : sur le
> compte gratuit, la recherche Google de l'API est refusée sur tous les modèles essayés (`gemini-3.5-flash-lite`,
> `gemini-3.1-flash-lite`, `gemini-flash-latest`, `gemini-4-hydrogen` : HTTP 429 « check your plan and billing
> details ») ; `gemini-2.5-flash` est fermé aux nouveaux utilisateurs (HTTP 404). Sans recherche, Gemini est gratuit
> mais invente (il a donné le « 21 mai 2024 » et le « 11 avril 2025 » comme date du jour). Piste suivante, décidée
> par Patrick le 11/12/2026 : lire directement les pages « blessures et suspensions » de Transfermarkt
> (`renseignements/sonde_transfermarkt.py`, essai en lecture seule, voir `docs/CLAUDE_DATA.md`) : refusée (HTTP 202,
> page vide). **Remplacé le 11/12/2026 par la lecture des pages FotMob : `docs/RENSEIGNEMENTS_FOTMOB.md`.**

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
- Modèle `gemini-3.5-flash-lite` (`config/renseignements.json`), celui que Google recommande. Constat du
  11/12/2026, premier essai réel : `gemini-2.5-flash` figure dans la liste des modèles mais répond « no longer
  available to new users » (HTTP 404). La gratuité de la recherche Google sur ce modèle se vérifie au premier essai :
  un refus de facturation ou de quota arrête le passage, rien n'est payé.
- Erreur de configuration (HTTP 400, 401, 403, 404 : modèle retiré, clé refusée) : le passage s'arrête dès la
  première requête, matchs restants notés `arrete` (réessayés au passage suivant), annotation « error » dans Actions.
- **Une requête par match et par passage** (les deux équipes ensemble). Plafond `plafond_requetes_jour` = 400,
  compté dans le fuseau du Pacifique, où Google remet le quota à zéro (`data/renseignements/quota.json`).
- Le facteur limitant est le **nombre de requêtes** (par jour et par minute), pas les tokens : une requête du
  collecteur reste petite. Pause de 13 s entre deux requêtes (moins de 5 par minute).
- Refus du quota de la **minute** (HTTP 429 « PerMinute ») : attente du délai donné par Google (120 s au plus), puis
  un seul nouvel essai du même match.
- Refus du quota du **jour**, second refus ou refus de nature inconnue : arrêt pour la journée, matchs restants
  notés `quota`. Jamais d'essais en boucle, jamais de changement de modèle.
- La limite réelle annoncée par Google dans son refus est gardée dans `quota.json` (`limite_google`) : régler
  `plafond_requetes_jour` un peu en dessous dès qu'elle est connue.

## Matchs suivis : onglet Catégories seul, donc aussi Best sélection (Patrick, 11/12/2026)

Lus dans `data/verif_pronostics/page_verif.json`, la page Analyse Verdict elle-même. Best sélection choisit ses paris
parmi ceux de l'onglet Catégories (`archetype_verif.js`, `calculerBestSelection`) : suivre Catégories couvre Best
sélection. Raison du choix : le vrai quota gratuit n'est pas connu (il peut être bien plus bas que 400 par jour), et
c'est dans Catégories et Best sélection que se décident les paris. Pour mesurer la fiabilité des faits, un échantillon
bien suivi suffit.

Réglage `onglets_suivis` dans `config/renseignements.json` : `["categories"]`. Pour suivre aussi tous les matchs
d'Analyse Verdict qui ont un pari : `["verdict", "categories"]` (Catégories restent alors en premier). Chaque ligne
du registre porte `onglets`.

| Passage | Quand | Matchs |
|---|---|---|
| `veille` | chaque jour à 17 h 41 UTC | matchs à venir du lendemain présents dans l'onglet Catégories, par heure de coup d'envoi |
| `avant_match` | toutes les heures (minute 23) | les mêmes matchs, quand le coup d'envoi est dans 60 à 150 min, au moment où sortent les compositions officielles |

Mesuré sur la page du 10/12/2026 : 23 matchs le 11/12, 82 le samedi 12/12. Un samedi chargé : environ 82 + 82 ≈ 165
requêtes par jour, contre environ 250 avec tout Analyse Verdict.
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

## Premier lancement (après fusion dans `main`)

1. GitHub, onglet **Actions**, workflow « Renseignements Gemini (mode mesure) », **Run workflow**, passage
   `modeles` : le journal du run liste les modèles accessibles à la clé (aucun quota consommé) et dit si le modèle
   réglé dans `config/renseignements.json` en fait partie. Sinon, changer `modele`.
2. **Run workflow**, passage `veille`, max `3` : premier vrai essai sur 3 matchs de Catégories ; lire
   `data/renseignements/` et `quota.json` (limite réelle de Google si un refus est survenu).
3. Ensuite, les passages programmés tournent seuls. Un modèle inaccessible n'arrête rien en échec : annotation
   « error » dans Actions, aucune collecte.

## Commandes

```bash
python -m renseignements.collecte --passage veille --essai              # sélection + consigne, aucun appel
python -m renseignements.collecte --passage veille [--date AAAA-MM-JJ] [--max N]
python -m renseignements.collecte --passage avant_match
python -m renseignements.collecte --passage modeles            # modèles accessibles, aucun quota
python -m renseignements.bilan [--jours 14]
```
Sans `GEMINI_API_KEY`, la collecte n'appelle rien et n'écrit rien.
