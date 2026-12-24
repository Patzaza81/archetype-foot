# Analyse contextuelle indépendante

Le module `renseignements/analyse_contextuelle.py` construit
`data/renseignements/analyse_contextuelle.json` à partir de la page Analyse Verdict,
du registre de faits Gemini vérifiés et de la page FotMob.

## Ce que le rapport fait
- reprend, sans les recalculer, les marchés et verdicts statistiques déjà publiés ;
- ne conserve que les faits Gemini vérifiés sur leur page et consultés avant le coup d'envoi ;
- rattache les absences et compositions FotMob au match correspondant ;
- liste comme alternatives uniquement les marchés déjà présents dans Analyse Verdict,
  portant le verdict `TIENT` et une cote observée d'au moins 1,23 ;
- affiche le rapport en lecture seule dans la page de vérification.

## Ce que le rapport ne prétend pas faire
Cette version ne mesure pas l'effet tactique individuel d'une absence, ne reconstruit pas
les classements, les enjeux, les cartons ou les H2H absents des sources. Elle ne déduit pas
qu'une équipe est affaiblie à partir du seul nombre d'absents. Ces informations restent
non évaluées tant qu'une source vérifiable et une méthode de mesure ne sont pas disponibles.

Le collecteur Gemini existant a été mis en pause car l'ancrage Google Search a rencontré
des refus de quota/facturation sur le compte testé. Le rapport fonctionne donc avec les
faits Gemini déjà présents et les informations FotMob disponibles ; il n'active pas
l'API Gemini sans garantie de disponibilité gratuite.

## Exécution et contrôle
Le workflow FotMob lance le rapport après la collecte :
`python -m renseignements.analyse_contextuelle`

Tests :
`python -m pytest tests/test_analyse_contextuelle.py -q`

Aucun fichier moteur, seuil, contrat ou calcul de sélection n'est modifié.
