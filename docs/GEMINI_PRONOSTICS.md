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

## Méthode 3 : le vrai code, puis l'enquête Google (demande de Patrick, 25/12/2026)

« Obtenir un Gemini qui connaît ARCHETYPE Foot et qui continue à enquêter sur Internet. L'un ne doit jamais remplacer l'autre. » Une conversation neuve par liste, en trois messages :

1. **Le code** (`renseignements/gemini_contexte.py`) : fonctions réelles de `verif_pronostic.py`, `verif_regles.py`, `verif_categories.py` et `pat_selection/robuste.py`, extraites par Python avec leur empreinte Git, puis 12 questions dont les bonnes réponses sortent du vrai code. Les erreurs sont corrigées dans le message suivant.
2. **L'enquête Google** : seulement les matchs, sans pari ni cote. Sans aucune source externe, la conversation est refaite une fois, sinon les matchs restent INCOMPLETS.
3. **Les verdicts** : paris, données d'ARCHETYPE (passages, verdict, xG, intervalles de Catégories, paris Robustes), réponse en trois origines séparées : CODE, DONNÉES, GOOGLE.

Preuves du 25/12/2026 (mêmes 20 matchs, 2 passages chacun, système en ligne et méthode 3 en alternance) : 6,2 sources par match contre 2,3 ; de vrais absents cités dans 30 réponses sur 40 contre 18 ; 25 paris solides sur 40 contre 18 ; questions sur le code 45 justes sur 48. Donner le code et la liste sans message d'enquête séparé réduisait la recherche (2,6 sources contre 2,9) : version écartée.
Sur les 73 matchs à venir : 73 complets ; 4,7 sources par match contre 2,4 ; 48 paris solides contre 38 ; absents cités dans autant de matchs (41 contre 41).

## Méthode 5 : trois exigences de plus (demande de Patrick, 25/12/2026)

Comparé à un audit Google complet fourni par Patrick, Gemini manquait de confrontations, de noms et de style de jeu. La conversation garde ses trois messages, avec en plus :

1. **Confrontations** : les 5 dernières, une par une, avec date et score (un simple bilan ne suffit pas).
2. **Absents** : le nom de chaque joueur, jamais un simple nombre ; sinon « noms non trouvés » écrit clairement.
3. **Style de jeu** : la manière de jouer de chaque équipe, séparée de la forme, puis une rubrique « Effet sur le pari ».

Après l'enquête, Python relève ce qui manque match par match (`lacunes`) et le redemande dans le dernier message, avec une nouvelle recherche Google. Un verdict sans confrontation ni « non trouvé », sans « Effet sur le pari », sans style de jeu ou avec un nombre d'absents sans noms reste INCOMPLET (`juger`). « Non trouvé » est accepté : Gemini ne doit rien inventer.

Mesure sur les mêmes 73 matchs, méthode 3 puis méthode 5 : sources par match 4,7 puis 6,2 ; matchs avec les 5 confrontations 1 puis 47 ; noms cités environ 330 puis 465 ; 73 complets sur 73 ; paris solides 48 puis 49 ; remplacements moins bons 8 puis 8. Scores des confrontations de cette saison présentes dans les archives d'ARCHETYPE : 17 exacts sur 17 donnés, 2 manquants.
Limites : dans les petits championnats, absents et style de jeu restent souvent « non trouvé » ; les dates de vieilles confrontations peuvent être fausses (Barnet – Colchester : matchs de 2017 et 2018 datés de 2023 et 2024, scores exacts).

## Méthode 9 : ce que chaque absent représente vraiment (demande de Patrick, 25/12/2026)

« Il ne suffit pas de connaître les joueurs absents, il faut mesurer ce qu'ils représentent réellement dans leur équipe et ce que leur absence change pour le pronostic. »

1. **Recherche séparée** : dans un deuxième onglet, un message par match pour les absents nommés dans l'enquête : poste, matchs et titularisations, minutes, buts et passes (offensifs), tacles, interceptions et duels (défensifs), arrêts et buts encaissés (gardien), statut, absence confirmée ou incertaine, remplaçant probable avec ses chiffres, sources. Demandées dans la même enquête, ces statistiques n'étaient trouvées que pour 2 joueurs sur 15.
2. **Pari final annoncé d'abord**, puis une ligne par absent mesurée sur ce pari (`ABSENT | … | FAVORABLE, DÉFAVORABLE, NEUTRE ou INDÉTERMINÉ`) et une conclusion « Bilan des absences ». Avant cette règle, Gemini jugeait parfois les absents sur le pari qu'il venait d'abandonner.
3. **Pas de double compte** : si le joueur manque depuis plusieurs matchs, la forme récente contient déjà son absence ; la baisse de buts de l'équipe est la même conséquence.
4. **Contrôles de Python** (`absences`, `sens`) : sans statistique, l'impact devient INDÉTERMINÉ ; un impact illogique est repéré par la seule logique du pari (moins de buts pour une équipe peut-il aider ce pari ?), sans aucun seuil ; le match est alors redemandé, et au dernier essai l'impact est marqué INDÉTERMINÉ.

Listes de 3 matchs (à 5, le dernier message était coupé) ; environ 3 minutes par liste. Aucune règle des moteurs n'est modifiée ; le contrôle Solide / Fragile reste fondé sur les seuls matchs passés.

Mesure du 25/12/2026 (32 premiers matchs à venir, méthode 9) : 29 complets, 3 à redemander pour contradiction ; 147 absents examinés dans 23 matchs, 136 avec des chiffres de saison, 82 avec un remplaçant chiffré ; conclusion favorable 14, défavorable 3, neutre 4, indéterminée 11 ; 8 paris remplacés parce que les absents pesaient contre eux. Paris solides sur ces 32 matchs : 17, contre 21 avec la méthode 5. Limite : d'un essai à l'autre, Gemini peut choisir un autre pari sur le même match.

## Méthode 10 : Gemini audite les pronostics d'ARCHETYPE (demande de Patrick, 25/12/2026)

ARCHETYPE produit le pronostic à partir de ses règles ; Gemini examine les preuves, cherche ce qui manque et le conteste s'il le faut. Les deux décisions sont gardées. Code : `renseignements/gemini_audit.py`.

1. **Dossier du match** (`dossier`), donné avant la recherche Google : classement, bilans et scores des deux équipes à domicile et à l'extérieur, buts, xG, buts attendus, championnat, confrontations présentes dans ARCHETYPE, nombre de matchs, pronostic initial avec cote, fréquences réelles et justification du moteur. Un chiffre absent est écrit « inconnu ».
2. **Décision unique** : CONFIRMER, AMÉLIORER ou REFUSER, avec une confiance. AMÉLIORER : seulement un marché du même match passé au moins aussi souvent que le pari initial (les autres ne sont pas proposés). REFUSER : aucun remplacement. La cote seule ne suffit pas à refuser.
3. **Six points d'audit** sur le pronostic initial : statistiques, domicile et extérieur, confrontations, absences, actualité, cote ; chacun SOUTIENT, CONTREDIT, NEUTRE ou INTROUVABLE, avec sa preuve. Les estimations et les informations manquantes sont à part.
4. **Contrôles de Python** : décision et code cohérents, audit complet, décision contraire à l'audit redemandée (`contradictions`), fractions citées introuvables dans le dossier affichées « à vérifier » (`chiffres_faux`).
5. **Reproductibilité** : dossier complet, son empreinte et la version du code sont gardés avec chaque audit. Les données d'entrée sont donc rejouables à l'identique ; la réponse de Gemini, elle, peut varier.
6. **Évaluation** : `data/gemini_pronostics/bilan.jsonl` garde, une fois par match terminé, le résultat du pronostic initial et du pronostic final, par décision. Pour les refusés, on regarde si le pronostic initial aurait gagné.

Essai du 25/12/2026 sur les 71 matchs de référence encore à venir (2 déjà commencés, exclus) : 66 audits complets, 5 à redemander. Confirmés 42 (fréquence réelle moyenne du pronostic initial 78 %), améliorés 7 (64 %), refusés 17 (58 %). Paris finaux solides : 40 sur 49, aucun remplacement moins bon que l'initial. Aucune fraction fausse repérée ; aucune décision contraire à son audit parmi les audits complets. Sur 19 matchs refaits, 8 ont changé de décision : l'avis de Gemini n'est pas stable. Aucun match audité n'est encore terminé dans les données : le taux de réussite initial / final reste à mesurer.

## Méthode 11 : une décision stable (demandes de Patrick, 25/12/2026, PR #259 non validée)

**Constat.** Sur 883 pronostics Catégories gelés avant match (25/11 au 24/12/2026), le pronostic initial réussit à 73,6 %, que sa fréquence passée soit basse (moins de 55 % : 38 sur 50) ou haute (plus de 85 % : 114 sur 161). Le remplacer par un marché du même match plus souvent passé fait baisser la réussite : 79 sur 108 avant, 69 sur 108 après. Refuser ou remplacer sur la seule fréquence n'est donc pas justifié.

**Règle unique** (`gemini_audit.decider`) : Gemini apporte les preuves, la règle décide, la cote n'y entre pas.
- Le pronostic initial est gardé, sauf si la majorité des trois points de la recherche (confrontations, absences, actualité) le contredit et qu'aucun ne le soutient. Moins de 4 matchs au même lieu : refusé.
- **Confrontations** : comptées par Python à partir des scores trouvés (4 au moins). **Absences** : seulement les titulaires, absents confirmés, avec statistiques, dont le nom figure dans une source ouverte par Python. **Actualité** : fait daté et sourcé.
- **Améliorer** (`meilleur_marche`) : verdict TIENT, meilleur sur les mêmes matchs réels des deux équipes, bilan réel du marché supérieur au-delà de deux écarts types, confrontations pas contraires. Sinon : refusé, sans remplacement.
- Un refus ou une amélioration doit être confirmé par une deuxième lecture des mêmes preuves ; sinon le pronostic initial est gardé.
- L'avis brut de Gemini est gardé à part et mesuré lui aussi.

**Mêmes données, même décision** : un audit complet n'est jamais refait ; un audit incomplet réutilise l'enquête déjà gardée (`preuves`). Mesure : `--rejeu N` (`stabilite.json`).

**Tout est gardé** : `audits/AAAA-MM-JJ.jsonl.gz`, en ajout seulement (dossier, enquête, réponse, sources et leur état, pronostic initial et final, avis de Gemini, version du service Gemini, version du code, analyses incomplètes, rejeux, relectures). `journal.jsonl` ne garde que l'essentiel. Google n'affiche pas le nom du modèle en mode invité : on garde la version du service web.

**Après les vrais résultats** : `bilan.jsonl` compare initial, final et avis de Gemini seul, une fois par match, seulement si l'audit était fini avant le coup d'envoi ; un refus est « à raison » ou « à tort ». Les essais d'avant la règle stable sont comptés à part.

**Mesure du 25/12/2026** : 68 matchs, 68 audits complets (3 autres matchs avaient commencé et gardent leur audit précédent). Confirmés 61, amélioré 1, refusés 6. Mêmes preuves données deux fois à Gemini (66 matchs) : son avis change 15 fois, la décision de la règle 1 fois, et ce cas est couvert par la deuxième lecture. Absents retrouvés dans une source ouverte : 254 sur 265. Aucune adresse citée introuvable (404) ; 625 refusent la lecture automatique (403).
