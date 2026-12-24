# Instructions — données, saison et sources

## Données de saison

- Une saison d'équipe n'est lue que dans la section dont le **TITRE de compétition** correspond (`scraper_details._section_competition`). Interdit : ancrer sur un texte quelconque de la page (JavaScript compris) ou lire un tableau situé après le titre d'une autre compétition. En cas de doute : aucune donnée (NO DATA → NO GO), jamais une autre compétition.
- Toute saison lue est confrontée aux scores connus par les pages de match (`stats_saison_en_cours.controle_coherence`) ; une contradiction fait refuser l'équipe. Le contrôle nocturne `controle_saisons.py` publie le taux d'erreur (page Système).
- Toute modification de la lecture des pages se vérifie d'abord sur de vraies pages capturées (`diagnostic/`, `tests/fixtures/pages_equipes/`), jamais sur des pages imaginées.

## Sources de données — décisions du 24/09/2026

- Football-Data.co.uk est la source principale des données d'équipes pour les **38 divisions** qu'il publie (saisons terminées : `archive_football_data.py`, immuables ; saison en cours : `collecte_football_data.py`).
- Règle d'assemblage : pour un championnat couvert par Football-Data, les matchs Football-Data sont la base, avec leurs données plus complètes (mi-temps, tirs, corners, cartons, xG). Matchendirect ne sert qu'à ajouter les jours manquants, c'est-à-dire les matchs joués après la dernière mise à jour de Football-Data (retard de 1 à 4 jours) ou les matchs absents de Football-Data.
- Vérification exacte, match par match : un match Matchendirect n'est ajouté que si l'équipe n'a AUCUN match Football-Data contre le même adversaire à ± 1 jour. Le ± 1 jour est obligatoire car un match joué tard le soir en heure locale (MLS, Brésil, Argentine…) peut porter la date du lendemain dans l'autre source. Jamais deux fois le même match.
- Chaque match transmis au moteur porte sa source (football-data ou matchendirect) et sa date.
- Pour une compétition non couverte par Football-Data (Cymru Premier, Serie C, Eerste Divisie…), Matchendirect seul, sous contrôle nocturne de `controle_saisons.py`.
- Un marché dont une donnée nécessaire manque (ex. corners d'un match venu de Matchendirect) est écarté.
- Un match ajouté depuis Matchendirect est **PROVISOIRE**. Dès que Football-Data publie le même match (même adversaire à ± 1 jour), la version Football-Data remplace Matchendirect et la version Matchendirect disparaît. L'assemblage est entièrement reconstruit à chaque run à partir des deux sources ; chaque match Matchendirect porte « provisoire : true ».
- Prérequis : correspondance des noms d'équipes (A3) et conservation de la date et de l'adversaire de chaque match Matchendirect (aujourd'hui seuls les buts sont gardés).
- Aucune comparaison de cotes entre bookmakers, aucune API externe. Aucune cote n'est collectée depuis Football-Data.
- **Décision de Patrick (19/10/2026), qui LÈVE la règle du 24/09 pour l'évaluation et le calibrage** : les colonnes de cotes des CSV bruts Football-Data (Bet365, Pinnacle, Betfair, moyenne, maximum ; ouverture et clôture ; 1X2, plus/moins 2,5, handicap asiatique) peuvent être lues par des modules d'évaluation séparés (bancs de test, blocs de saisons : `matrice_scenarios/bloc_saisons.py`) pour juger et calibrer les moteurs. Inchangé : la couche de collecte ne normalise ni ne transmet aucune cote, et `contrat_moteur.py` n'en donne aucune à un moteur ; un pronostic n'est jamais calculé à partir d'une cote Football-Data.
- **Décision de Patrick (10/12/2026), qui LÈVE la règle « aucune API externe » du 24/09 pour Gemini seulement, avec une condition : AUCUN PAIEMENT pour l'utilisation de l'API.** Gemini (avec recherche Google) peut collecter des renseignements factuels sur les matchs à venir : absences (blessures, suspensions), joueurs incertains, retours, compositions, contexte. Conditions :
  - **Gratuit seulement** : niveau gratuit de l'API Gemini, sur un projet Google SANS facturation activée (une facturation activée fait passer le projet au niveau payant). Le collecteur compte ses requêtes, s'arrête AVANT le quota gratuit du jour et traite un refus de quota (429) comme « non collecté », jamais comme une raison de réessayer en boucle ou de passer à un modèle payant. Quota épuisé = matchs non renseignés, le reste du pipeline continue.
  - **Jamais** de statistiques de matchs (scores, mi-temps, buts, cartons, H2H), **jamais** de cote, **jamais** de calcul : Gemini rapporte des faits sourcés, il ne modifie aucune probabilité.
  - Chaque fait porte sa source (URL), sa date de publication, l'heure de consultation et un statut (confirmé, probable, incertain, introuvable) ; une source dont la page ne contient pas le fait annoncé = « non vérifié », non transmis.
  - **Mode mesure d'abord** : rien n'alimente les moteurs tant que le taux d'erreur n'est pas mesuré ; branchement ensuite seulement par `contrat_moteur.py` (nouvelle `VERSION_CONTRAT`) et l'archive de test (anti-fuite, nouveau `SCHEMA_VERSION`). Audit préalable : `docs/AUDIT_COLLECTEUR_GEMINI.md`.
  - Inchangé pour tout le reste : aucune autre API externe sans décision de Patrick.
  - **Constat du 11/12/2026** (premiers essais réels, `docs/RENSEIGNEMENTS_GEMINI.md`) : sur le compte gratuit, la recherche Google de l'API Gemini est refusée sur tous les modèles essayés (gemini-3.5-flash-lite, gemini-3.1-flash-lite, gemini-flash-latest, gemini-4-hydrogen : HTTP 429 « check your plan and billing details ») ; Gemini sans recherche est gratuit mais invente (la date du jour, par exemple). Workflow `renseignements.yml` mis en pause sur GitHub.
- **Décision de Patrick (11/12/2026) : Transfermarkt accepté comme source des blessures et suspensions**, malgré ses conditions d'utilisation qui limitent la lecture automatique, pour un ESSAI EN LECTURE SEULE sur quelques matchs de l'onglet Catégories : pages « blessures et suspensions » (`/sperrenundverletzungen/verein/<id>`) des deux clubs de chaque match, petit volume (une lecture par club, pause entre deux pages), données lues directement sans IA. Sonde : `renseignements/sonde_transfermarkt.py`, workflow manuel `sonde_transfermarkt.yml` (pages gardées en artefact du run, rien n'est écrit dans `data/`, rien n'alimente les moteurs). Tout branchement réel = nouvelle décision.
  - **Résultat du 11/12/2026** : toutes les recherches Transfermarkt depuis GitHub Actions renvoient HTTP 202 avec une page vide (probablement un contrôle anti-robot) : rien n'a été lu. Un contrôle anti-robot (CAPTCHA, défi « êtes-vous humain », pare-feu) n'est jamais franchi ; un navigateur automatisé reste permis pour afficher une page qui a besoin de JavaScript (comme BetPawa).
- **Décision de Patrick (11/12/2026) : FotMob, « la piste qui fonctionne »**, source des absents (blessure, suspension, retour prévu) et des compositions (probable, dernier onze, officielle) des matchs de l'onglet Catégories. PAGES publiques seulement (le robots.txt de FotMob les autorise et interdit son API `/api/`, protégée par une signature, jamais utilisée), lues par une simple requête : données déjà en champs dans la page, sans IA. Petit volume (une page par championnat et par match, pause entre deux pages). Registre `data/renseignements/fotmob/`, rien n'alimente les moteurs. **Affichage décidé par Patrick le 11/12/2026** (« les informations reçues doivent intégrer les différents matchs respectifs ») : absents et composition sur la carte de chaque match d'Analyse Verdict, lecture faite avant le coup d'envoi seulement ; tout usage dans un calcul (filtre, note, exclusion) = nouvelle décision, après mesure. Remplace la recherche Gemini, en pause. Notice : `docs/RENSEIGNEMENTS_FOTMOB.md`.
- La collecte ne calcule rien : elle récupère, normalise, vérifie et transmet.
- Le moteur ne lit les données d'équipes que par `contrat_moteur.py` (`charge_assemblage`, `equipe`) ; tout changement de format passe par une nouvelle `VERSION_CONTRAT` + `docs/CONTRAT_MOTEUR.md` + `tests/test_contrat_moteur.py`.

## Dates des matchs de la nuit (correctif du 24/10/2026)

- Matchendirect liste les matchs de la nuit suivante (environ 00:00-07:00 heure française) à la fin de la page du jour D et en tête de la page D+1, avec le même match_id. Leur vraie date est D+1.
- Avant le correctif, la page D les datait du jour D : coup d'envoi 24 h trop tôt, match vu comme « déjà commencé » (Amériques, Japon, Corée, Australie, Nouvelle-Zélande, Océanie). Mesure du 24/10 : 124 matchs communs aux pages du 24 et du 25.
- Règle : `scraper.corrige_dates_minuit` — un match présent sur deux pages consécutives prend la date de la page la plus tardive ; date et heure du Cameroun recalculées ; date d'origine gardée dans `date_page`. Appliquée dans `scraper.py` (aujourd'hui/demain), `scraper_semaine.py` (J+2/J+3) et `precalcul.py` (fusion des trois fichiers).
- Limite : un match de la nuit qui suit la DERNIÈRE page lue n'a pas de seconde page comme preuve ; il est corrigé au passage suivant du pipeline.
- Correctif du 19/12/2026 (accord de Patrick) : `scraper_semaine.py` lit une page de preuve supplémentaire (J+4, `--jours-preuve`, 1 par défaut ; 0 = ancien comportement), applique `corrige_dates_minuit`, puis retire de la sortie tout match daté après J+3 (`retire_pages_de_preuve`). Cause constatée : les matchs du Japon du 19/12 étaient datés 18/12 dans le gel du 15/12 (dernier jour de la fenêtre, une seule page). Effet seulement sur les passages du pipeline suivants ; les gels déjà écrits ne sont pas modifiés. Tests : `tests/test_scraper_semaine_secours.py`.
- Tests : `tests/test_scraper_date_timezone.py`.

## Noms d'équipes BetPawa dans une autre langue (correctif du 25/10/2026)

- Constat : sur Club Bruges – Saint-Trond, BetPawa écrit « Club Brugge ». Le rapprochement par les mots (`equipe_betpawa.cote_de_l_equipe`) échouait et tous les marchés propres à Bruges (total de buts de l'équipe, cages inviolées) étaient perdus. Le 24 et le 25/10, 145 matchs sur 570 n'avaient aucun total de buts par équipe pour le domicile.
- Règle : `parse_betpawa.cotes_des_equipes` — une page ne parle que de deux équipes ; si l'un des deux noms est reconnu et l'autre non, l'autre est l'équipe restante. Aucun nom reconnu, un seul nom, plus de deux noms, ou deux noms rattachés à la même équipe : rien n'est deviné.
- Portée (complétée le 25/10/2026) : la page réellement lue en production est ANGLAISE (navigateur automatisé : « Over/Under | Club Brugge | Full Time », « Clean Sheet | … »). La règle est dans `equipe_betpawa.cotes_des_equipes` et s'applique aux trois lecteurs : français (`parse_betpawa.py`), anglais séparé (`parse_betpawa_playwright.py`, production), anglais collé (`parse_betpawa_url.py`).
- Tests : `tests/test_equipe_betpawa.py`.

## Identités du chargeur de Gamma (correctif du 01/11/2026, fusionné le 02/11/2026)

- Règle : un alias d'adversaire n'est rattaché à un club que si le bloc de ce club NOMME explicitement l'équipe qui le cite (même jour, score inverse). Jamais sur la seule ressemblance des scores. Une auto-rencontre de la source est isolée (`Ligues.quarantaine`) et exclue des statistiques.
- Preuve indépendante : `audit_identites.py` (identifiant du match dans `url_match`). Tous les alias rattachés doivent être prouvés ; `tests/test_audit_identites.py` le vérifie sur l'assemblage courant.
- Documents : `docs/CHARGEUR_IDENTITES.md`, `docs/AUDIT_PRONOSTICS_GELES.md`, `docs/CONCEPTION_HISTORIQUE_ET_CONTROLES.md` (étude, aucun code).
- Tests : `tests/test_chargeur_identites.py`, `tests/test_audit_identites.py`.

## Enquête assemblage du 01/11/2026

- `data/assemblage/equipes.json` n'est PAS une base de championnats : c'est le reflet du cache `cache_equipes_saison.json`, limité aux équipes des matchs cotés de la fenêtre J0 à J+3 (TTL 30 h, puis purge). Un championnat peut y être incomplet ou absent d'un run à l'autre.
- Contrôle d'intégrité en lecture seule : `controle_assemblage.py` ; analyse, preuves et correctif proposé du chargeur : `docs/ENQUETE_ASSEMBLAGE.md`. Tests : `tests/test_controle_assemblage.py`.

## Historique des pronostics rangé par mois (Patrick, 14/12/2026)

- Constat : `historique_pronostics.json` faisait 57,6 Mo le 14/12/2026 (36 Mo le 14/11) ; la limite de 100 Mo de GitHub aurait été
  atteinte vers fin février, et le fichier entier était réécrit à chaque passage.
- Forme : `historique_pronostics/AAAA-MM.json`, une liste de jours `{date, matchs}` par mois (date du jour), même contenu et même mise
  en forme qu'avant. Code commun `historique_mensuel.py` : `lire` / `lire_ou` rendent la même liste qu'avant (ancien fichier unique
  s'il existe encore, puis les mois dans l'ordre) ; `ecrire` range chaque jour dans son mois, ne réécrit que les mois qui changent
  et retire l'ancien fichier unique (la première écriture du pipeline fait la conversion). Aucun mois n'est jamais supprimé.
- Tout module qui lit ou écrit l'historique passe par ce code (écriture : `run_pipeline.ajoute_matchs_a_historique`,
  `enregistre_scores_historique.py`, `corrige_dates_historique.py` ; lecture : journal, contrôle des saisons, assemblage, archive de
  test, ROI, sélection adaptative, règles d'Analyse Verdict, Megapower, boucle B). Ne jamais relire le fichier avec `json.load` direct.
- Vérifié sur l'historique réel : relecture identique après conversion ; mois de 2,6 à 18,7 Mo.

## Lignes Football-Data incohérentes (Patrick, 20/12/2026)

- Cause : la ligne G1 d'Atromitos – AEK du 16/12/2026 avait ses statistiques décalées (cartons rouges = 6,25 et 4,33, xG = 10 et 11, 14 tirs cadrés pour 1 tir). Le contrat (A5) refusait tout l'assemblage et `journal.yml` remettait chaque nuit, sans alerte, la version du 16/12 16:17 UTC : les équipes arrivées depuis manquaient, Analyse Verdict jugeait leurs matchs « non évaluables » (0 match au même lieu) et les retirait (dimanche 20/12 absent de la page).
- Correctif (`assemblage_equipes.statistiques_coherentes`) : le score final est toujours gardé ; les statistiques d'une ligne (tirs, tirs cadrés, corners, fautes, cartons, xG) sont effacées (null) si un compte n'est pas un entier positif ou nul, si les tirs cadrés dépassent les tirs, ou si le xG dépasse le nombre de tirs ; la mi-temps est effacée seule si elle n'est pas faite d'entiers positifs ou dépasse le score final. Contrôles de structure seulement, aucun seuil choisi à la main. Un flottant entier (2.0) devient un entier. Compteurs `statistiques_football_data_effacees` et `mi_temps_football_data_effacees` dans le bilan A4 bis (par équipe suivie). Saison 2026-27 au 20/12 : 2 lignes (Atromitos – AEK, Fiorentina – Atalanta du 29/10 : 5 tirs cadrés pour 2 tirs).
- Alerte : `contrat_moteur.py --verifier --rapport` écrit `data/controles/contrat_moteur.json` (conforme, écarts, dernier contrôle conforme), repris dans `etat_systeme.json` et affiché sur la page Système ; un contrat rompu produit aussi une erreur visible dans le résumé de l'exécution GitHub Actions.

## Assemblage avant les moteurs (23/12/2026)

- Constat (Patrick : aucun pari anglais proposé pour le 26/12) : `assemblage_equipes.py` ne tournait que dans `journal.yml`, après le pipeline. Les équipes des matchs entrant à J+3 n'étaient donc pas encore assemblées quand l'archive de test et les moteurs passaient : 53 des 58 matchs anglais à venir le 23/12 étaient « équipe absente de l'assemblage », sans aucun pari dans Verdict, Élites et Pat sélection jusqu'au run suivant.
- Correctif : `pipeline.yml` assemble les équipes (avec le contrôle du contrat) juste avant `enregistre_scores_historique.py`, qui écrit l'archive. `journal.yml` garde son passage. Test : `tests/test_assemblage_avant_moteurs.py`.

## Coupes et deuxièmes divisions (Patrick, 23/12/2026)
- `competitions_reintegrees.py` remet dans l'analyse les coupes de clubs et les deuxièmes divisions que le tri du 03/09/2026 (`precalcul.py`) retirait. Restent hors champ : jeunes, réserves, femmes hors liste, sélections nationales, amicaux, divisions 3 et plus.
- Match de coupe : l'historique de chaque équipe est lu dans son **championnat** de la saison (section la plus jouée de sa page, hors coupes et amicaux), jamais dans la coupe (1 ou 2 matchs) ni dans une autre saison. Le titre lu est gardé dans `competition_lue` et le contrôle de saison compare à ce championnat.
- Les phases de ligue européennes gardent leur lecture d'origine.

## Écart de division en coupe (Patrick, 23/12/2026)
- `ecart_division.py` : pour un match de coupe nationale, les scores passés des deux équipes sont ramenés au niveau de l'adversaire avant que les moteurs les lisent (archive commune, et moteur V2.6.10 dans `precalcul.py`). Facteur mesuré : 1,221 par division (`data/ecart_division/parametres.json`, étude `etudes/ecart_division_2026_12`), jamais réglé à la main.
- Vrais scores gardés dans `buts_marques_reels` / `buts_encaisses_reels`, seuls affichés. Un moteur qui calcule lit `buts_marques` / `buts_encaisses` ; une page qui affiche lit les réels.
- Division inconnue : match non évalué. Nouvelle division : l'ajouter à `NIVEAUX`.
- Coupes continentales : non corrigées (écart entre pays non mesuré).
