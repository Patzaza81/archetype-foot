# Système de design ARCHETYPE Foot (Patrick, 28/12/2026)

Source unique : `af-design.css` (jetons, police, composants) et `af-design.js` (replis, filtres, mémoire des onglets), chargés EN DERNIER sur toutes les pages, actifs sur `<body class="... af-ds">`. Présentation seule : aucun calcul, pronostic, cote, donnée, route ni JSON.

## Jetons
| Rôle | Clair | Nuit |
|---|---|---|
| Fond `--ds-fond` | #F8F6F0 crème | #0B1828 bleu nuit |
| Carte `--ds-carte` | #FFFFFF | #14283F marine |
| Surface en creux `--ds-creux` | #EFEDE5 | #1D3650 |
| Texte `--ds-texte` | #14283F | #EEF3F8 |
| Texte secondaire `--ds-doux` | #56657A | #A3B3C6 |
| Accent `--ds-accent` | #0F766E | #5CC6BB |
| Aplat `--ds-plein` (texte blanc) | #0F766E | #0F766E |
| Or `--ds-or` | #D6A84F : Selector et mise en avant seulement | idem |

L'ardoise #64748B n'atteint pas 4,5 de contraste sur le crème : elle sert aux tracés, `--ds-doux` (un ton plus foncé) sert au texte.
Police Inter hébergée sur le site (`fonts/`, licence OFL), repli sur la police du téléphone. Rayons 20 / 14 / 10 px.

## Règles
1. Carte de match : compétition et heure, équipes, classement et écart de points (toujours visibles), puis LE pari et sa cote, en plus grand. Le même pari n'est écrit qu'une fois sur la carte repliée.
2. Haut de page : titre, introduction sur deux lignes (« Lire la suite »), dates et championnat sur deux lignes, filtres sur une ligne qui défile, bilans repliés sous leur titre. Rien n'est supprimé : un toucher ouvre.
3. Statuts : vert gagné, rouge perdu, ambre réserve, toujours avec un mot. Un signal exploratoire porte un contour en pointillés dorés (`.ds-explore`), jamais l'aplat d'un pronostic validé.
4. Zone tactile de 44 px au moins, texte à 4,5 de contraste, aucun débordement de 320 à 414 px, clair ET nuit.
5. Aucune couleur nouvelle dans une page : un jeton, ou rien. Pas de dégradé, pas de verre dépoli hors de la barre, pas d'emoji ajouté.
6. Nouvelle page : `af-barre.css`, `af-classement.css`, puis `af-design.css` ; `af-classement.js`, puis `af-design.js` ; classe `af-ds`.

Contrôles : `tests/test_design_system.py`.
