# Archives historiques gratuites Afrique/Asie

## OpenFootball (CC0)

Les résultats des fichiers `normalized/` sont importés depuis `openfootball/world` sous CC0. Les saisons et fichiers sources sont référencés dans `../openfootball/manifest.json`. Les scores officiels attribués sont conservés ; les résultats sans date et les dates non vérifiables sont exclus de la matrice. Les saisons incomplètes restent identifiées comme partielles.

## schochastics/football-data (ODC-BY 1.0)

Le rapport `coverage_audit.json` décrit la couverture Afrique/Asie du Parquet source. Les fichiers `normalized/*.jsonl.gz` ne contiennent qu'un sous-ensemble contrôlé. La source ne fournit pas de saison normalisée : seul `calendar_year` est conservé, sans inventer de saison sportive :
- compétitions nationales Afrique/Asie ;
- résultats à 90 minutes (`full_time=F`) et scores présents ;
- dates à partir de 2000 ;
- pays des deux équipes concordant avec le pays de la compétition ;
- compétitions dont le taux de concordance pays atteint au moins 95 % ;
- dates antérieures à la première saison déjà présente dans Football-Data/OpenFootball pour le même pays, afin d'éviter les doublons.

L'import conserve l'URL, le commit, la licence, l'attribution, la qualité de correspondance et l'année de coupure. Le statut de couverture saisonnière reste `NOT_MEASURED` : la source ne fournit pas de total attendu fiable par saison.

Attribution obligatoire : **Dataset by schochastics, repository schochastics/football-data**, licence **ODC-BY 1.0**. Voir `import_manifest.json`.

## Limites communes

Ces archives fournissent des résultats et des dates, pas des cotes BetPawa, pas de xG, pas de tirs/corners/cartons et pas de scores à la mi-temps pour la source schochastics. Elles ne permettent donc pas, à elles seules, de calculer un ROI BetPawa. Les anciennes données schochastics sont signalées par leur auteur comme susceptibles de contenir des erreurs ; l'import est limité à 2000+ et filtre les incohérences pays/compétition.


## Décalage de documentation source

Le README amont annonce une couverture globale 1888–2023. L'audit du Parquet épinglé à ce dépôt observe toutefois des résultats Afrique/Asie jusqu'au **30/09/2025**. Le sous-ensemble effectivement importé (après filtres et coupures anti-chevauchement) s'arrête au **22/09/2025**. Ces dates sont mesurées dans les fichiers ; elles ne constituent pas une garantie de complétude des saisons. Le rapport `coverage_audit.json` conserve cet écart explicitement.
