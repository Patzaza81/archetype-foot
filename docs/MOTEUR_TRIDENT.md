# Moteur Trident (Patrick, 18/12/2026)

Page `pronostics_trident.html` (JS `archetype_trident.js`), code `moteur_trident/` (`regle.py`, `suivi.py`, `parametres.json`), données `data/trident/`,
étape « Trident » du pipeline (`python -m moteur_trident.suivi pipeline`, juste après Pat sélection). Configuré comme Pat sélection : journal gelé avant
le coup d'envoi, résultats réglés ensuite, cartes d'Analyse Verdict, onglets, bilan réel. Autonome, hors tickets.

## Méthode (étude : `docs/ETUDE_PROFILS.md`, scripts `etude_profils/`)
Chaque match passe dans trois repères (les trois dents), tous tirés des 4 592 matchs de la saison (28/09-16/12/2026) et gardés seulement s'ils ont
marché sur le 28/09-28/11 PUIS sur le 29/11-16/12, jamais vu par la recherche :
1. **Profils de match** (`profils`) : deux mesures des équipes prises ensemble (à son lieu, saison, 5 derniers, croisements, championnat) ;
2. **Championnats réguliers** (`championnats`) : un marché qui tient toute la saison dans un championnat ;
3. **Équipes fiables** (`equipe_fiable`) : l'équipe répète un marché à son lieu (80 % ou plus sur 5 matchs ou plus) et ce signal s'est déjà confirmé
   à chaque fois, 4 fois au moins (matchs terminés avant le match). Seule : 65 % : JAMAIS proposée seule, elle confirme un autre repère.

Un pari par match, le plus précis. Paliers (`paliers`) : **Accord de sources** = 2 repères ou plus sur le même marché BetPawa (précision 85 %) ;
**Fort** = repère à 80 % ou plus ; **Bon** = 75 à 79 % ; moins de 75 % jamais proposé. Cote BetPawa ≥ 1,26 exigée. Précisions = mesurées sur la
période de contrôle ; chaque équipe : 4 matchs minimum au même lieu ; moyennes du championnat : 10 matchs joués minimum avant le jour du match.

## Rejeu sans fuite (ÉTUDE, jamais compté comme résultat réel) : `python -m moteur_trident.suivi rejeu 2026-11-29 2026-12-16`
Accord de sources 42/49 = 85,7 % (rendement +20,4 %) ; Fort 159/201 = 79,1 % (+11,1 %) ; Bon 132/171 = 77,2 % (+10,2 %). La même période a servi
à mesurer les précisions des repères : seul le bilan réel du journal (`data/trident/journal_AAAA-MM.jsonl`) les confirmera.

## Journal et page
`data/trident/journal.jsonl` puis un fichier par mois (outils de `pat_selection.suivi`), ajout seulement ; nouvelle ligne seulement si le pari, sa
cote, son palier ou la marque Catégories change ; la dernière ligne avant le coup d'envoi fait foi ; carte d'Analyse Verdict écrite une fois par
match puis seulement si elle change. Page `data/trident/pronostics.json` : onglets Tout / ★ Accord de sources / Fort / Bon, onglets par marché,
bouton « Catégories seulement », plaque repliée (pari, cote, palier, première raison), dépliage « Pourquoi ce pari » (chaque repère en mots simples),
tableau des équipes et derniers matchs ; bilan réel au total, par palier, par marché. Tests : `tests/test_moteur_trident.py`.

## Onglet « Trident + Sigma » (18/12/2026)
Voir `docs/TRIDENT_SIGMA.md`.
