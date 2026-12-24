# Scraping web multi-sources « comme un analyste »

Le module \`renseignements/scraping_humain.py\` est un collecteur indépendant des moteurs.
Il part des rencontres à venir de \`page_verif.json\`, recherche chaque match sur le Web,
ouvre les pages trouvées et conserve les extraits, URL, domaine, date de publication et
heure de consultation.

## Les cinq axes recherchés

- absences, blessures, suspensions et incertitudes ;
- classement, points, maintien, montée, qualification et titre ;
- forme récente, résultats, domicile/extérieur et indices tactiques publiés ;
- confrontations directes ;
- buts par mi-temps et cartons.

Chaque recherche est construite avec les deux équipes et la compétition. Les pages sont
lues séparément ; une page doit nommer une équipe et contenir un indice du thème pour
devenir une preuve. Les sources sont classées « officielle », « presse_reconnue » ou
« a_recouper ». Les sources non reconnues restent visibles mais ne comptent pas dans la
couverture fiable.

## Fonctionnement

\`python -m renseignements.scraping_humain --max 8\`

Chaque exécution traite au plus huit nouveaux matchs, puis sauvegarde immédiatement les
résultats. Le passage suivant reprend les matchs non traités. \`--rejouer\` relance les
recherches pour tous les matchs à venir. Les données sont écrites dans
\`data/renseignements/scraping_humain.json\` et dans le registre daté
\`data/renseignements/scraping_humain/AAAA-MM-JJ.jsonl\`.

## Limites et garde-fous

- Recherche publique sans clé API ni abonnement ; le moteur de recherche peut limiter ou
  bloquer temporairement les requêtes.
- Aucun résultat trouvé ne signifie jamais « aucun absent » ou « aucune confrontation ».
- Une page inaccessible, un résultat sans preuve ou une source non reconnue reste une
  lacune explicitement visible.
- Les extraits sont des éléments à examiner, pas une vérité automatique. Le module ne
  fabrique pas de conclusion tactique à partir d'un nom ou d'une absence.
- Les marchés sont lus exclusivement depuis Catégories. Les moteurs, seuils, probabilités
  et règles de sélection ne sont jamais modifiés.
