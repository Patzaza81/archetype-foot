# Moteur Sigma

Page `pronostics_sigma.html` (lit `data/sigma/pronostics.json`), code `moteur_sigma/`, paramètres `moteur_sigma/parametres.json`,
étude `docs/sigma_etude.json`. Même structure qu'Analyse Verdict et Élites : décision gelée avant le coup d'envoi, résultats réels à part,
cartes d'Analyse Verdict (tableau des équipes, derniers matchs, H2H). Autonome, hors tickets et Journal.

## D'où viennent les règles (07/12/2026)

- 21,3 millions de stratégies testées : 25 mesures × déciles × 2 sens, seules et par paires, × 20+ marchés BetPawa × fenêtres de cote
  [1,26 ; 1,30 / 1,35 / 1,40 / 1,50 / 1,60 / 1,80].
- Données : 5 saisons Football-Data (22 championnats, 2021-2026, cotes BetPawa estimées par calage sur l'archive) et l'archive ARCHETYPE
  (vraies cotes BetPawa, 28/09 → 06/12/2026).
- Gardées : pire saison ≥ 75 %, archive ≥ 75 % (40 paris au moins). Meilleure stratégie de chaque marché : 20 règles.
- Portefeuille : un pari par match, la première règle remplie dans l'ordre de réussite de l'étude.

| Test | Paris | Réussite | Cote moyenne |
|---|---|---|---|
| Étude Football-Data (5 saisons : 75,1 / 76,7 / 75,1 / 76,9 / 76,9 %) | 15 422 | 76,1 % | 1,29 |
| Archive, vraies cotes BetPawa | 1 384 | 78,5 % | 1,30 |
| **Archive, matchs jamais vus** (choix avant le 01/11, mesure après) | **723** | **76,8 %** | ≈ 1,30 |

Environ 140 paris par semaine sur la couverture de l'archive. À 1,30 de cote moyenne et ≈ 77 % de réussite, le rendement attendu est
proche de zéro : Sigma vise la régularité (≥ 72 % demandé), pas un gain par pari.

## Mesures

12 derniers matchs de chaque équipe à son lieu (5 au moins), avant le jour du match : buts marqués et encaissés, parts de victoires, nuls,
défaites, de matchs à 2 buts ou plus, à 2 buts marqués ou plus, sans marquer, sans encaisser ; écarts et sommes ; chances BetPawa (marge
retirée) de la victoire à domicile, du nul et du plus de 2,5 buts. Détail : `moteur_sigma/regle.py`.

## Production

`python -m moteur_sigma.suivi pipeline` (étape du workflow `pipeline.yml`, après Élites) :
- `geler` : ajoute une ligne au journal `data/sigma/journal.jsonl` quand un match est retenu ou que sa décision change (pari, cote,
  écarté) ; rien après le coup d'envoi ; la dernière ligne avant le coup d'envoi compte ;
- `resultats` : une ligne par pronostic réglé ;
- `page` : `data/sigma/pronostics.json` (onglets Tout, Résultat, Handicaps, Buts du match, Buts par équipe ; bilan réel avec rendement).
`python -m moteur_sigma.suivi rejeu` : rejeu sur l'archive (information ; 07/12/2026 : 1 460 paris, 78,8 %, cote 1,30).

Tests : `tests/test_moteur_sigma.py`. Scripts de recherche (hors dépôt, trop lourds) : millions.py, choisir.py, portefeuille.py, holdout.py.
