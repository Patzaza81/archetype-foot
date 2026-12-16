# Archives historiques OpenFootball

Cette archive complète séparément les snapshots Football-Data. Elle est importée depuis le dépôt public `openfootball/world`, dont les données sont dédiées au domaine public (CC0). Le commit source et l'empreinte SHA-256 de chaque fichier sont conservés dans `manifest.json`.

## Périmètre

- Ligues nationales disponibles dans les répertoires Afrique et Asie.
- Compétitions continentales et coupes exclues de cet import.
- Chine : saisons 2018–2020 uniquement ; Japon : 2019–2020 uniquement, pour éviter de dupliquer les saisons déjà présentes dans Football-Data.
- Les autres saisons présentes dans la source sont importées telles quelles, sans compléter les saisons absentes.

## Champs

- Date, domicile, extérieur et score final.
- Score à la mi-temps uniquement lorsqu'il est publié par la source ; sinon `null`.
- Les scores officiellement attribués sont conservés avec `result_status=awarded`.
- Les résultats explicitement publiés sans date sont comptés dans le manifeste, mais exclus des enregistrements chronologiques.
- Aucun marché, aucune cote, aucun xG, corner, tir, carton ou donnée de blessure n'est créé.

## Qualité et utilisation

Chaque fichier conserve son nombre de matchs annoncé et son nombre de scores effectivement extraits. `coverage_status` vaut `COMPLETE` seulement si les deux nombres concordent ; sinon il vaut `PARTIAL`. Le statut est également recopié dans chaque enregistrement sous `source_coverage_status`.

Les saisons partielles restent identifiées comme telles : elles ne doivent pas être présentées comme des saisons complètes. Les données sont des résultats historiques, pas des cotes BetPawa ni une preuve de rentabilité. L'adaptateur de la matrice les charge sans cotes et conserve la provenance.

Réimport : workflow GitHub Actions `OpenFootball — archives historiques gratuites`. Aucun abonnement, aucune API payante et aucune clé payante ne sont nécessaires.
