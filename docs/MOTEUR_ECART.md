# Moteur Écart de force (Patrick, 29/12/2026)

Idée de Patrick : note d'une équipe = moyenne de buts marqués − moyenne de buts encaissés. L'écart entre les deux notes dit les forces en présence.

## Règle
1. Notes sur toute la saison avant le match (tous lieux), 5 matchs minimum par équipe. Championnat : 30 matchs joués minimum.
2. Écart + moyenne de buts du championnat → une chance par marché (`moteur_ecart/parametres.json`, courbes figées, apprises sur 10 598 matchs de la
   saison 2025-26). Cette chance sert à TRIER : à cote 1,26 ou plus elle est trop optimiste (77 % annoncés, 69 % réels). Ne pas l'afficher comme probabilité.
3. Pari **confirmé** : pari gelé d'un autre moteur, chance ≥ 0,70, si ce moteur a gagné 75 % ou plus de ses paris confirmés (30 au moins). Refait à chaque passage.
4. Pari **seul** : « extérieur ou nul + plus de 1,5 buts », le seul marché à 75 % ou plus avant ET depuis le 01/12/2026 (38 sur 46 en tout).
5. Un pari par match, cote BetPawa ≥ 1,26, 4 matchs au même lieu, marchés écartés par Patrick le 20/12 exclus.

Le classement n'est pas utilisé (Patrick, 29/12/2026) : corrélé à 0,92 avec la note, aucun gain mesuré.

## Mesures du 29/12/2026
- Méthode sans aide, un pari par match, chance ≥ 0,70, cote ≥ 1,26 (archive BetPawa) : 2443/3542 (69,0 %) avant décembre, 1061/1528 (69,4 %) en décembre.
- Tri des vrais paris gelés de décembre, confirmés / non confirmés : Catégories 71,7 % / 65,8 % ; Selector 74,8 % / 69,2 % ; TIENT 69,6 % / 66,1 % ;
  Sigma 76,0 % / 73,2 % ; Robustes 77,4 % / 75,9 %. Pas de gain sur Best sélection et Tickets de la note.
- Moteur complet rejoué jour par jour (moteurs retenus sur les jours d'avant), 05/12 → 28/12 : 362/498 (72,7 %), cote moyenne 1,30 ; moitiés 207/286 et 155/212.
- Version par couple « moteur + marché » essayée et rejetée : 71 %.

Limites : le seuil de 75 % et le choix « par moteur » ont été faits après avoir vu ces résultats ; décembre seul. Seul le journal gelé `data/ecart/`
dira la vraie réussite. Le moteur ne dépasse pas Sigma pris seul (269/359 = 74,9 % en décembre).

## Fichiers
`moteur_ecart/regle.py` (règle), `etude.py` (étude, `ecrire` refait `parametres.json` : décision de Patrick), `suivi.py` (gel, résultats, page),
`pronostics_ecart.html`, `archetype_moteurs.js` (mode « ecart »), `.github/workflows/moteurs.yml`, `tests/test_moteur_ecart.py`.
