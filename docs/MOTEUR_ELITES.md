# Moteur Élites (06/12/2026, demande de Patrick)

Un seul marché : **la victoire à domicile**. Une règle à seuils, sans probabilité estimée : le moteur retient un match quand l'équipe qui reçoit domine nettement l'équipe qui se déplace, et que la cote BetPawa le confirme.

Code : `moteur_elites/` (`regle.py` la règle, `etude.py` l'étude, `suivi.py` le journal et la page). Paramètres : `moteur_elites/parametres.json`. Page : `pronostics_elites.html` (+ `archetype_elites.js` ; cartes construites comme celles de Megapower et Omega : même en-tête, même repli, même historique des équipes, drapeaux), qui lit `data/elites/pronostics.json` sans rien calculer. Autonome : aucun lien avec les autres moteurs, le Journal ni le générateur de tickets.

## La règle (valeurs de Patrick, version `elites-1`)

Données : saison en cours, même compétition, matchs **strictement avant le jour du match** ; l'équipe qui reçoit = ses **12 derniers matchs à domicile**, la visiteuse = ses **12 derniers matchs à l'extérieur** ; **au moins 5** de chaque côté, sinon aucun pari.

1. Écart de buts marqués (moyenne du domicile − moyenne de l'extérieur) **≥ +1,1**.
2. Écart de buts encaissés (moyenne du domicile − moyenne de l'extérieur) **≤ −0,5**.
3. L'équipe qui reçoit a gagné **au moins 65 %** de ces matchs à domicile.
4. Cote BetPawa de la victoire à domicile **strictement sous 1,40** (sans cote : aucun pari).

Les conditions 1 et 2 forment le « profil ». Comparaisons sur les valeurs exactes (non arrondies). Les seuils ont été trouvés avec Patrick le 06/12/2026 : profil par balayage des écarts (pas de 0,1), puis les deux conditions 3 et 4 ajoutées après l'analyse des échecs (équipes aux bonnes moyennes tirées par quelques gros scores mais qui gagnent peu chez elles ; cotes plus hautes).

## Étude sur Football-Data (`python -m moteur_elites.etude` → `docs/elites_etude.json`)

22 championnats européens, saisons 2021-22 à 2025-26 (snapshots immuables), du 2021-09-28 au 2026-05-31. Chaque match est jugé par la **même fonction** que la production, avec les seuls matchs antérieurs de la même saison et division. Cote : moyenne du marché (Football-Data), pas BetPawa.

| Règle | Matchs | Victoire à domicile |
|---|---|---|
| Tous les matchs jugeables | 28350 | 43,4 % |
| Profil (écarts de buts) | 1755 | 71,1 % |
| Profil + victoires à domicile | 1224 | 73,2 % |
| Profil + cote | 940 | 81,2 % |
| Élites (profil + victoires à domicile + cote) | 766 | 82,4 % |

| Saison | Matchs | Réussite |
|---|---|---|
| 21-22 | 128 | 81,2 % |
| 22-23 | 179 | 83,8 % |
| 23-24 | 185 | 83,2 % |
| 24-25 | 146 | 79,5 % |
| 25-26 | 128 | 83,6 % |

Saisons 2021-24 (période d'où viennent les seuils) : 82,9 % sur 492 ; 2024-26 : 81,4 % sur 274. Environ 153 matchs retenus par saison ; pire série : 6 échecs d'affilée.

| Championnat (20 matchs ou plus) | Matchs | Réussite |
|---|---|---|
| Portugal D1 | 86 | 88,4 % |
| Grèce D1 | 40 | 87,5 % |
| Écosse D1 | 79 | 87,3 % |
| Pays-Bas D1 | 73 | 84,9 % |
| Angleterre D5 | 55 | 83,6 % |
| Italie D1 | 38 | 81,6 % |
| Angleterre D1 | 59 | 81,4 % |
| Turquie D1 | 36 | 80,6 % |
| Belgique D1 | 24 | 79,2 % |
| Espagne D1 | 69 | 78,3 % |
| France D1 | 40 | 75,0 % |
| Angleterre D2 | 38 | 73,7 % |
| Allemagne D1 | 57 | 71,9 % |

**Limites (à rappeler dans tout rapport)** :
- matchs rejoués après coup (étude), pas des pronostics gelés : ce n'est pas un résultat réel du moteur ;
- les seuils ont été choisis en regardant toutes ces saisons : la séparation 2021-24 / 2024-26 n'est pas une validation stricte ;
- la condition de cote fait l'essentiel du gain (profil + cote : 81,2 % ; la condition des victoires à domicile ajoute environ 1 point) ;
- championnats européens seulement : les autres championnats du flux BetPawa (Amérique du Sud, Afrique, Balkans…) ne sont pas couverts par l'étude.

## Rejeu sur l'archive ARCHETYPE (information, avant branchement)

`python -m moteur_elites.suivi rejeu` : la règle rejouée sur les matchs joués de `data/archive_test` (cotes BetPawa prises avant le coup d'envoi). Au 06/12/2026 : **65 victoires à domicile sur 75 matchs (86,7 %)**, du 11/10 au 05/12/2026, cote moyenne 1,225. Rejeu, pas un bilan réel.

## Production : journal gelé (`data/elites/journal.jsonl`)

Étape « Moteur Élites » de `pipeline.yml` (`continue-on-error`, après Megapower) : `python -m moteur_elites.suivi pipeline`.
- Matchs : `moteur_omega.donnees.charger_archive` (archive de test, une version par match, cotes du dernier run).
- `geler` : ligne « pronostic » ajoutée quand un match à venir est retenu, ou quand un match déjà gelé change (cote, match écarté). Aucune ligne modifiée ; la **dernière ligne écrite avant le coup d'envoi** fait foi ; rien après le coup d'envoi.
- `resultats` : une ligne « resultat » par match dont la dernière décision avant le coup d'envoi est « retenu » et dont le score est connu ; jamais modifiée.
- `page` : à venir, en cours (6 h), réglés (7 jours), **bilan réel** (seulement les pronostics gelés avant le match) et l'étude, affichée à part.

Tests : `tests/test_moteur_elites.py` (règle : cas retenus et écartés, bornes, anti-fuite, fenêtre ; journal : gel avant le coup d'envoi seulement, match écarté avant le coup d'envoi, règlement unique, bilan ; étude sur un snapshot minimal).
