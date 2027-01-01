# Page Tickets : tickets de la note (Patrick, 15/12/2026)

La page `tickets.html` affiche désormais les tickets faits avec la **note des pronostics d'Analyse Verdict**. L'ancien tirage au hasard
n'a rien prouvé : il est **supprimé** depuis le 15/12/2026 (décision de Patrick). Retirés : `tickets.js`, `tickets_analyse.js`,
`generateur_tickets.py`, `suivi_tickets.py`, `suivi_selection_generateur.py`, la validation BetPawa (`betpawa_validation.py`,
`betpawa-validation.html` et son workflow), leurs données (`data/tickets*.json`, `data/selection_generateur_historique.json`,
`data/suivi_journal_regularites.json`), leurs étapes du pipeline, le bandeau « Résultats publiés » de l'accueil (il lisait l'archive
du générateur) et le suivi des tickets de la page Système. Le règlement des marchés (gagné / perdu), utilisé par d'autres modules,
est gardé dans `reglement_marches.py`. Netlify n'a plus de commande de build (site statique).

## Méthode (aucune cote dans le choix)

1. **Candidats** : les pronostics qu'Analyse Verdict recommande pour les matchs à venir (`verif_pronostic.selections_page` : Top 20, Règles,
   Étude, +1,5, +2,5, Catégories, −3,5). Un pronostic = un match + un marché, avec la liste des onglets qui le proposent.
2. **Note** = moyenne de 6 réussites apprises sur les paris gelés et terminés d'Analyse Verdict :
   marché, verdict, taux du match (< 70, 70-80, 80-90, ≥ 90), moyenne de buts du championnat (saison en cours, matchs joués avant le match :
   < 2,5, 2,5-3, ≥ 3), nombre d'onglets (1, 2, 3+), et lesquels. Chaque réussite est tirée vers la moyenne (poids 30 paris).
3. **Gardés** : les pronostics dont la note atteint le seuil = les 10 % les mieux notés de l'apprentissage.
4. **Tickets** du jour (heure de Douala) de 2, 3, 4 et 5 matchs : un pronostic par match (le mieux noté), les mieux notés d'abord,
   aucun match dans deux tickets de même taille, 2 matchs du même championnat au plus par ticket.

La cote BetPawa est seulement affichée (pour jouer) et lue pour compter le gain réel.

## Étude (15/12/2026)

5 046 paris gelés d'Analyse Verdict (12/11 → 14/12), dans l'ordre des coups d'envoi :
- apprentissage sur la 1re moitié, coupée en deux pour contrôler chaque critère (un critère appris sur le premier morceau doit se vérifier
  sur le second) : les 6 critères ont tenu ; part gardée choisie sur le second morceau : 10 % ;
- test UNE fois sur la 2de moitié (01/12 → 14/12, jamais vue) : **346 retenus, 70,8 % gagnés contre 63,3 %** pour tous ;
  semaine du 30/11 : 70,2 % contre 63,4 % ; semaine du 07/12 : 70,3 % contre 63,0 %.
- Refait par le module (appris jusqu'au 30/11) : 370 retenus, 71,4 % contre 63,5 %.
- Tickets du test, réussite : 2 matchs 49 % (hasard 40 %), 3 matchs 34 % (26 %), 4 matchs 26 % (16 %), 5 matchs 19 % (11 %).
- Gain à mise fixe encore négatif (−13 à −17 % de 2 à 5 matchs) : les pronostics retenus sont plus sûrs, donc moins bien payés.

## Réglages figés

`config/tickets_note.json`, appris le 15/12/2026 sur 5 046 paris (12/11 → 14/12). `python tickets_note.py apprendre [AAAA-MM-JJ]` les refait :
décision de Patrick seulement.

## Registre et bilan réel

- `python tickets_note.py page` (workflow « Calibration P1 », après la page Verdict) écrit `data/tickets_note/page.json` et gèle
  `data/tickets_note/journal.jsonl` (ajout seulement, empreintes chaînées) : une ligne par jour quand ses pronostics ou ses tickets changent,
  seulement AVANT le premier coup d'envoi du jour.
- Bilan réel = la dernière version gelée avant le premier coup d'envoi du jour, jours terminés seulement : pronostics gagnés, tickets
  gagnés par taille, gain pour une mise de 1.
- Tests : `tests/test_tickets_note.py`.


## Tickets des deux marchés coriaces : +1,5 et −3,5 buts (Patrick, 15/12/2026)

En plus des tickets de la note, la page montre en haut, chaque jour, **un ticket des 2 meilleurs** et **un ticket des 3 meilleurs**
pronostics « plus de 1,5 buts » et « moins de 3,5 buts » recommandés par Analyse Verdict.

- Candidats : ces deux marchés, **quelle que soit leur note** (`tickets_note.coriace`, réglage `coriaces` de `config/tickets_note.json`).
- Écarté : le moins de 3,5 proposé par le **seul onglet Top 20** (`exclure_si_seulement`) : 63,6 % sur la 1re moitié, 59,6 % sur la 2e.
- Rangement : par la note, un pronostic par match, 2 du même championnat au plus ; pas de ticket si le jour n'a pas assez de pronostics.
- Aucune cote dans le choix (affichée seulement).
- Gel : dans la même ligne du registre (`coriaces`), avant le premier match du jour ; bilan réel à part (`bilan()["coriaces"]`).

Étude (paris d'Analyse Verdict gelés avant le coup d'envoi, matchs terminés ; règle choisie sur 12/11 -> 30/11, testée une fois sur
01/12 -> 14/12, jamais vue) :

| 01/12 -> 14/12 | Tickets de la note | +1,5 et −3,5 |
|---|---|---|
| Pronostics gagnés | 71,4 % (264/370) | 75,6 % (201/266) |
| Ticket des 2 meilleurs du jour | 7 jours sur 14 | 10 jours sur 14 |
| Ticket des 3 meilleurs du jour | 6 jours sur 14 | 8 jours sur 14 |

Mieux sur chacune des deux semaines du test. Sur la 1re moitié (apprentissage), les deux règles font à peu près pareil.


## Tickets des marchés confirmés (Patrick, 01/01/2027)

« J'aimerais que le générateur de tickets utilise ce filtre. » En tête de la page, les tickets de 2 à 5 matchs faits avec les pronostics de
Pronostics des moteurs dont le marché est **retenu** par le filtre (`moteur_moteurs/filtre.py`, docs/PRONOSTICS_MOTEURS.md).

- Ordre : plus de 1,5 buts de Catégories d'abord, puis la part de l'équipe la moins favorable au même lieu. Un pari par match, 2 matchs du
  même championnat au plus (`tickets`, inchangé).
- `python tickets_note.py filtres`, lancé par le workflow « Pronostics des moteurs » après la page ; écrit seulement
  `data/tickets_note/filtres.json` et `journal_filtres.jsonl` (ajout seulement, empreintes chaînées). Les tickets d'un jour ne sont plus
  refaits dès que leur premier match a commencé.
- Les tickets de la note et les coriaces restent, avec leurs réglages figés et leur bilan : comparaison sur les mêmes jours.

Pourquoi ces pronostics et pas le filtre posé sur ceux de la note : sur les jours du 15/12 au 31/12/2026, la note passe de 99/133
(74,4 %) à 58/77 (75,3 %) avec le filtre, les coriaces de 99/132 (75,0 %) à 55/72 (76,4 %) ; les pronostics filtrés de Pronostics des moteurs
font 46/57 (80,7 %, reconstitution). Tickets de 2 : 17/24 contre 33/60 pour la note ; de 3 : 8/13 contre 15/39 ; de 4 : 5/10 contre 8/25 ;
de 5 : 2/7 contre 4/19. Petit nombre de tickets, règle choisie sur ces résultats : rien n'est prouvé avant le bilan réel.
