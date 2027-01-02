# Confrontations directes (H2H) sur toutes les pages

Demande de Patrick, 02/01/2027 : « tous les historiques H2H des matchs doivent être affichés ».

## Pourquoi elles manquaient
1. Matchendirect prépare l'onglet « FàF » à la première visite : cette première réponse n'a pas le tableau « Confrontations entre les deux équipes ». L'ancienne lecture (`cache_h2h.py`, moteur V2) ne passait qu'une fois et gardait le vide 4 jours (428 matchs vides sur 512 le 02/01/2027).
2. Les cartes ne lisaient pas cette source : elles cherchaient les confrontations dans les matchs de la saison en cours.

## Règle
- `confrontations.py` lit l'onglet « FàF » de chaque match (14 jours passés et matchs à venir), jusqu'à 4 passages espacés de 45 s. Une page sans tableau n'est jamais une lecture réussie : elle est redemandée à l'exécution suivante (`.github/workflows/confrontations.yml`, 3 fois par jour).
- Au plus les 10 dernières rencontres (règle de Patrick du 06/11/2026), toutes compétitions, jouées avant le jour du match. Nom d'équipe différent : rencontre ignorée, jamais devinée.
- Sortie : `data/confrontations.json`, clé = match_id.
- Affichage seulement : aucun moteur, aucune probabilité, aucune sélection ne lit ce fichier (test). Les fiches gelées ne sont pas modifiées.

## Affichage
- Pages des moteurs : `af-confrontations.js` et `.css` (toute nouvelle page de pronostics doit les charger, test). Carte avec « Derniers matchs » : onglet H2H rempli. Autre carte : ligne dépliable « Confrontations directes ».
- Site du parieur : `distributeur/suivi.py` (`fiche`) les ajoute à la carte ; l'année est écrite pour les matchs de plus de 300 jours (`site/equipes.js`).
- Aucune confrontation trouvée : deux équipes sans rencontre connue de Matchendirect, ou page encore vide chez eux.

`cache_h2h.py` et le moteur V2 ne changent pas. Tests : `tests/test_confrontations.py` (vraies pages dans `tests/fixtures/pages_face_a_face/`).
