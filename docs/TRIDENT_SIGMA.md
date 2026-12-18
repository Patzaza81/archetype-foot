# Onglet « Trident + Sigma » de la page Trident (Patrick, 18/12/2026)

Idée de Patrick : quand un moteur donne un sens au match (double chance, victoire) et que l'autre (ou le même) parle des buts, on croise ces
paris avec les buts marqués et encaissés des deux équipes pour DÉDUIRE un meilleur pari.

Code : `moteur_trident/sigma.py` ; réglages : `moteur_trident/parametres.json` (« trident_sigma ») ; journal gelé : `data/trident/sigma/`
(un fichier par mois) ; page : clé `trident_sigma` de `data/trident/pronostics.json`, onglet « Trident + Sigma » de `pronostics_trident.html`.
Lancé par `python -m moteur_trident.suivi pipeline` (étape Trident du pipeline) ; une erreur n'empêche jamais Trident. Tests : `tests/test_trident_sigma.py`.

## Règle
- Paris lus : le pari de Sigma (dernière ligne gelée de `data/sigma/journal.jsonl`) et celui de Trident (`regle.evaluer`), avec les mesures de
  Trident (buts marqués / encaissés par match à leur lieu, matchs joués AVANT le match).
- Favori : l'équipe dont le pari ne gagne que si elle gagne ou fait nul. Deux moteurs qui désignent deux favoris différents : aucun pari.
- Scénario A : un moteur voit des buts (son pari implique « plus de 0,5 / 1,5 / 2,5 buts », une victoire compte) et le favori marque
  2 buts ou plus par match à son lieu -> **le favori marque 2 buts ou plus**.
- Scénario B : un moteur dit que l'adversaire marquera moins de 2,5 buts, et (buts marqués de l'adversaire à son lieu + buts encaissés du
  favori à son lieu) <= 2,262 -> **favori ou nul + moins de 4,5 buts**.
- Cote BetPawa >= 1,26, figée avant le match ; au plus un pari par scénario.

## Étude (`etudes/trident_sigma_2026_12/`, rejeux de Sigma et Trident, pas de résultats réels)
900 matchs joués avec un favori (28/09-17/12/2026). Recherche jusqu'au 28/11 (P1 jusqu'au 07/11, P2 08/11-28/11), contrôle sur le
29/11-16/12 (P3) jamais vu. Recherche libre : 17 signaux, 511 conditions, 115 marchés BetPawa -> 15 092 scénarios ; les 50 meilleurs pris
à l'aveugle tombent à 65 % sur P3 : seuls les scénarios à raisonnement simple tiennent.

| Scénario | Pari | P1 | P2 | P3 (contrôle) |
|---|---|---|---|---|
| A | favori marque 2 buts ou plus | 20/22 | 15/18 | 21/26 (81 %) |
| A | (non retenu) favori gagne | 23/27 | 17/21 | 18/27 (67 %) |
| B | favori ou nul + moins de 4,5 buts | 42/50 | 48/60 | 52/65 (80 %) |

Le seuil de A (2 buts) a été choisi parmi 1,5 / 1,8 / 2 (réussite croissante) ; celui de B est un décile de P1+P2. Limites : rejeux
(Trident choisi sur P1+P2), petits échantillons ; seul le bilan réel du journal confirmera.
