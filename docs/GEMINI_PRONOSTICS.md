# Page « Gemini pronostics » (Patrick, 24/12/2026)

Demande : « fournir une liste pareille [un coupon] à l'IA de Google pour qu'il s'exécute, une page doit être dédiée à Gemini ».

- Code `renseignements/gemini_pronostics.py` (lecture de la page Gemini : `gemini_navigateur.py`), page `pronostics_gemini.html`, JS `archetype_gemini.js`, workflow `gemini-navigateur.yml` toutes les 4 heures.
- **La liste** : tous les matchs à venir de l'onglet Catégories, un pari par match (le mieux noté, jamais « NE TIENT PAS »), 10 matchs au plus par liste, un seul jour par liste. Avec chaque pari : cote BetPawa, vrai classement, 5 derniers scores au lieu du match, autres marchés BetPawa du match (cote 1,23 ou plus).
- **La réponse** : RETENU, ou NON RETENU avec un remplacement choisi par son code dans les marchés du match. La cote affichée vient d'ARCHETYPE, jamais de Gemini.
- **COMPLET** seulement si : un verdict sans contradiction, un choix valable, une analyse, une source propre au match (hors pages de Google) et le classement égal au vrai. Sinon INCOMPLET : jamais présenté comme un pronostic, redemandé 2 fois au plus.
- **Pourquoi le contrôle du classement** : au premier essai, Gemini donnait Aston Villa 3e (33 points) et Leeds 17e (16) ; le vrai était 7e (25) et 5e (27), et il avait changé le pari sur cette base.
- **Limite connue** : interrogé deux fois sur le même match, Gemini peut donner deux avis différents. Le premier avis complet est gardé (`data/gemini_pronostics/journal.jsonl`, en ajout seulement, avant le coup d'envoi) et le résultat réel est affiché sur la page.
- Navigateur invité : ni compte Google, ni API ; si Google demande une connexion ou un contrôle, la session s'arrête.
- Aucun moteur, règle ni ticket ne lit ces données. L'ancien bloc Gemini d'Analyse Verdict est retiré (remplacé par cette page).
- **Contrôle sur les vrais matchs** (Patrick, 25/12/2026 : « ajoute ce contrôle ») : Gemini raisonne, Python compte. Pour chaque pari final, passages réels des deux équipes à leur lieu ; SOLIDE = verdict « TIENT » d'ARCHETYPE et remplacement pas moins bon que le pari d'origine, sinon FRAGILE (aucun nouveau seuil). Refait à chaque session, figé au coup d'envoi.

## Ce qu'on donne à Gemini : essai du 25/12/2026

Idée de Patrick : Gemini doit comprendre le système avant de juger. 20 matchs, 2 passages par méthode (40 réponses) :

| Donné à Gemini | Réponses complètes | Paris solides | Remplacements moins bons |
|---|---|---|---|
| Liste seule | 40/40 | 17/40 | 11 |
| Liste + code source | 18/40 | 13/18 | 2 |
| **Liste + règle + vrais passages** | **40/40** | **31/40** | **1** |
| Liste + code source + passages | 0/40 | – | – |

Au-delà d'environ 32 000 caractères, la fenêtre invité coupe la question : le code source ne tient pas. Méthode retenue : la règle en français et les passages réels de chaque marché (`METHODE = 2`). Les analyses de l'ancienne méthode sont refaites avant le coup d'envoi ; dans le journal, la dernière ligne d'un match fait foi. « Solide » mesure l'accord avec les vrais matchs passés, pas encore les résultats à venir.

Essai complet sur tous les matchs à venir : avec la règle et les passages seuls, Gemini recopiait les chiffres comme raison (51 paris solides sur 68, aucune information nouvelle). La question lui demande donc une information de football trouvée dans sa recherche : 42 solides sur 69, contre 39 sur 77 avec l'ancienne méthode. Le contrôle Solide / Fragile reste nécessaire : 27 paris sur 69 sont encore fragiles. Seul le bilan des matchs joués dira quelle méthode réussit le mieux.
