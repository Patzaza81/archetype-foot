# Historique européen archivé par saison / année (07/12/2026)

- `coupes/<saison>.json` : Ligue des champions (et qualifications), Ligue Europa, Ligue Conférence. Un match par ligne :
  date, compétition (`ldc`, `el`, `ecl`, suffixe `_q` = qualifications), tour, équipes et pays (code à 3 lettres), `dom_id` / `ext_id`
  (nom unifié « PAYS|club »), score à 90 minutes (`h`, `a`), mi-temps (`ht`), prolongation, tirs au but, terrain neutre (finale).
  1999-00 → 2010-11 : Ligue des champions seulement (footballcsv/europe-champions-league) ; 2011-12 → 2019-20 : Ligue des champions
  (openfootball/champions-league) ; 2020-21 → 2025-26 : Ligue des champions, Europa, Conférence, qualifications à partir de 2024-25 ;
  2025-26 : phases principales d'Europa et de Conférence absentes de la source.
- `internationaux/<année>.json` : tous les matchs internationaux masculins 1990 → novembre 2026 (martj42/international_results),
  dont la Ligue des nations (compétition « UEFA Nations League », 814 matchs 2018-2026).
Sources publiques sur GitHub (domaine public / licences des dépôts). Aucune ne donne de cotes pour les coupes d'Europe :
la force des équipes est mesurée par un Elo calculé ici (ClubElo n'est plus accessible aux scripts depuis 2026).
