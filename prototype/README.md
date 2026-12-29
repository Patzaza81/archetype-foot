# Prototype du parcours (28/12/2026)

Demande de Patrick : revoir le parcours et la navigation avant toute nouvelle page. Prototype à valider, rien n'est branché sur le site.

- Ordre d'une carte : match, puis le pronostic et sa cote côte à côte, même importance (Patrick, 28/12/2026 : « la cote est un élément charnière »), fiabilité, raison, moteurs.
- Cinq rubriques : Accueil, Pronostics, Moteurs, Tickets, Résultats. Le Journal complet est dans Résultats ; Corners, Système et Compte sont en bas de l'accueil.
- « Fiabilité » = `probabilite` du Selector, telle quelle. Confirmations et points d'attention = avis de Verdict, lecture du xG et absents FotMob déjà publiés. Rien n'est calculé ici.
- `donnees.js` = instantané des vrais fichiers, écrit par `construire_donnees.py` (lecture seule). La version finale lira les fichiers du site en direct.
- Moteurs : tous les onglets et tous les paris du site, matchs à venir, commencés et terminés (avec score et résultat). Chaque carte se déplie : autres paris, classement, absents, et l'historique du site tel quel (`af-derniers-onglets.js`, À domicile / À l'extérieur / H2H).
- `contenu.js` : contenu réel des cartes, sections, Tickets, Journal et Corners, relevé sur les pages du site par `capturer.py` (rien n'est réécrit). `fichier_unique.py` : le prototype en un seul fichier.
- `sans_script.py` : le prototype en un fichier HTML sans aucun script (tout est déjà écrit dedans), pour les aperçus qui bloquent les scripts.
