# Classement des moteurs (Patrick, 01/01/2027)

Page `classement_moteurs.html` (menu Moteurs), code `classement_moteurs.py`, données `data/classement_moteurs/page.json`, JS
`archetype_classement_moteurs.js`, dernière étape de `moteurs.yml`. Lecture seule : aucun moteur, pari, ticket ni journal n'est modifié.

- **Vrais résultats seulement** : chaque ligne reprend le bilan que la page du moteur publie (paris gelés avant le coup d'envoi, matchs terminés).
  Jamais d'étude, de rejeu ni d'archive. Ajouter un moteur = une ligne dans `LIGNES`.
- Trois lignes complétées ici : « Catégories, +1,5 buts seulement » (même compte que la table des spécialistes de Pronostics des moteurs),
  Gemini (cote lue dans son registre de résultats) et Selector (dates).
- **Rang** = réussite. **À dépasser** = 1 / cote moyenne : la réussite nécessaire pour être gagnant sur la durée.
- **À confirmer** = moins de 30 paris terminés (`PARIS_MIN`) : pas de rang. Sans match terminé : « En attente ».
- Un bilan illisible est affiché « illisible », jamais caché. Les tickets ne sont pas classés (ce ne sont pas des paris simples).
- Contrôle : `tests/test_classement_moteurs.py` compare chaque ligne au fichier de la page du moteur et recompte Élites, Sigma et Opportunités
  depuis leurs journaux gelés.
