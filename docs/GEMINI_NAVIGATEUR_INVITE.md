# Gemini dans un navigateur invité

## Objectif
Exécuter la recherche documentaire depuis l'interface web Gemini, dans Chromium, sans utiliser le compte Google du propriétaire, sans identifiant, sans cookie de compte et sans API Gemini.

## Fonctionnement
- Lit uniquement les matchs encore à venir de `data/verif_pronostics/page_verif.json`.
- Transmet à Gemini le match et les marchés présents dans Catégories.
- Demande une recherche Google Search assistée par Gemini, des sources directes datées et un verdict indépendant pour chaque marché.
- Enregistre la réponse et les liens externes dans `data/renseignements/gemini_navigateur.json`.
- Enregistre une capture d'écran et une vidéo de la session Chromium dans les artefacts GitHub Actions (14 jours).
- Affiche le rapport dans Analyse Verdict.
- N'écrit dans aucun fichier moteur et ne modifie aucune règle de sélection.

## Session sans compte
Le workflow crée un contexte Playwright neuf, sans profil persistant ni stockage d'authentification. Chromium est lancé en mode visible sous Xvfb ; la vidéo et les captures permettent de vérifier l'interface réellement affichée. Aucun identifiant Google n'est fourni au workflow.

Gemini indique que certaines interactions textuelles sont possibles sans connexion, mais que l'accès invité dépend de l'appareil, du lieu et des fonctionnalités. Si Google exige une connexion ou affiche une vérification anti-robot, le collecteur consigne cet état et s'arrête sans tenter de contourner la protection.

## Lancer
GitHub → Actions → **Gemini navigateur invité (sans compte)** → Run workflow. La valeur par défaut est de deux matchs. L'artefact de session contient la vidéo et les captures.

## Limites à contrôler
- L'interface Gemini peut changer ; les sélecteurs Playwright peuvent nécessiter une adaptation.
- Les réponses Gemini ne sont pas automatiquement des preuves. Les liens et dates doivent être contrôlés.
- Le navigateur est visible et enregistré pendant le job distant ; ce n'est pas un flux interactif en direct dans la page ARCHETYPE.
- La disponibilité de Gemini sans compte n'est pas garantie. Aucun compte personnel ne doit être ajouté pour rendre le workflow fonctionnel.
