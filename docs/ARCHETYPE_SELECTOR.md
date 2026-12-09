# ARCHETYPE Selector : sélecteur expérimental au-dessus des moteurs (09/12/2026)

Branche `selector/archetype-selector` : main (`a82fb39`) plus l'audit `audit/ticket-accord` (`72a9d72`). **Rien en production** : aucun
moteur, aucune page et aucun workflow ne sont modifiés ; le sélecteur n'est branché sur rien.

- Code : `archetype_selector/`
- Tests : `tests/test_archetype_selector.py` (41 tests)
- Étude reproductible : `etudes/selector_2026_12/`
- Résultats complets : `resultats_rejeu.json`, `resultats_reel.json`

## 1. Ce que fait le sélecteur

1. **Il lit les sorties de tous les moteurs** sans en appeler ni en modifier aucun :
   - Verdict (TIENT, TIENT AVEC RÉSERVE, NE TIENT PAS) ;
   - Sigma, Élites, Catégories, Best sélection, Omega, Sigma Europe.
2. **Il normalise les marchés** (`marches.py`). Un pari est défini par l'ensemble des scores qui le font gagner, de 0-0 à 10-10. Les paris identiques sont ainsi reconnus quel que soit leur nom. Par exemple, `handicap_0.5|domicile` (Sigma), `double_chance_1x` (Élites) et `1N` (Verdict) sont le même pari. Il garde alors la **meilleure cote BetPawa** parmi les marchés équivalents.
3. **Il regroupe par pari réel** (`candidats.py`). Pour chaque match et chaque pari, il retient :
   - les moteurs qui le proposent ;
   - le nombre de moteurs d'accord ;
   - les moteurs qui proposent un pari incompatible (aucun score gagnant commun) ;
   - l'avis « ne tient pas » de Verdict.

   **Un désaccord n'élimine rien** : c'est une variable du modèle.
4. **Il estime la probabilité de réussite** (`modele.py`). C'est une régression logistique sur le prix BetPawa, le marché, chaque moteur, l'accord et le désaccord.
   - Tous les effets, sauf le prix, sont tirés vers zéro.
   - La force de ce rappel est choisie par **validation chronologique** : on apprend sur les saisons d'avant et on mesure sur la suivante, trois fois.
   - Un effet qui ne se répète pas d'une période à l'autre est donc effacé. C'est ce qui fait primer la performance répétée sur l'accord ponctuel.
5. **Il classe chaque jour tous les pronostics jouables** (cote de 1,26 ou plus), **un seul par match**, du plus probable au moins probable (`selecteur.py`).
6. **Il retient le plus de gagnants par jour sans dégrader la fiabilité** (règle « ensemble + plancher », depuis le 09/12 ; section « Productivité »). Aucun chiffre n'est fixé à la main :
   - **Cible :** la réussite du moteur seul qui a la plus haute borne basse de Wilson sur les saisons de validation (aujourd'hui Sigma, 74,2 %). La borne basse évite de suivre un petit échantillon chanceux.
   - **Seuil :** le plus grand volume dont la réussite d'ENSEMBLE passée atteint encore cette cible.
   - **Plancher :** aucun retenu dont la réussite réelle passée, à sa probabilité (calibration isotonique), est sous celle du meilleur autre moteur qui propose un vrai volume (aujourd'hui Catégories, 69,7 %) : rien de moins fiable que ce qu'un moteur propose déjà seul.
   - **Volume :** aucun nombre imposé. Un jour sans pronostic au-dessus du seuil affiche : « Aucune sélection retenue : aucun pronostic du jour n'atteint le seuil de fiabilité du sélecteur. »
   - L'ancienne règle (chaque pronostic, pris seul, aussi fiable que le meilleur moteur) reste calculée (`seuil_unitaire`) pour comparaison.

7. **Il ne garde que des entrées horodatées** (`sources.py`). Chaque pronostic des journaux doit porter son heure de gel (`gele_le`) et l'heure du coup d'envoi (`coup_d_envoi_utc`), le gel strictement avant le coup d'envoi ; sinon il est rejeté, avec son motif. Après une rupture de la chaîne d'empreintes d'un journal, plus rien n'en est accepté.
8. **Il garde la trace de chaque version gelée.** Chaque entrée garde l'empreinte de la version dont elle vient (celle du journal, sinon le SHA-256 de la ligne brute), sa source (fichier et ligne) et le nombre de versions gelées du même pari ; la dernière version gelée avant le coup d'envoi est celle utilisée.
9. **Best sélection est recalculée chaque jour** (`best.py`), à l'identique de la page (vérifié contre le JavaScript : 42 paris sur 42 identiques sur la page du 09/12, et test automatique avec Node). Chaque classement dit, pour chaque moteur, s'il est présent (et combien de pronostics) ou absent (et pourquoi).
10. **Omega et Sigma Europe sont neutralisés.** Un moteur est « calibré » s'il a des pronostics réglés dans chacune des périodes de validation du modèle ; Omega et Sigma Europe n'ont aucun historique dans le rejeu. Ils n'entrent ni dans l'accord, ni dans les désaccords, ni dans la meilleure cote. Un pari proposé par eux seuls est affiché, sans probabilité, et jamais retenu.
11. **La cote retenue est vérifiée chez BetPawa** : c'est la meilleure cote d'un marché équivalent dans le dernier relevé BetPawa du flux (`data/archive_test`), à condition que ce relevé soit antérieur au moment de la sélection et au coup d'envoi. Le classement donne le marché BetPawa exact, la cote, l'heure du relevé et le fichier source. Sans cote vérifiable, ou sous 1,26 : le pari n'est pas éligible, avec son motif.

12. **Il contrôle chaque marché séparément** (section « Calibration par marché »). Chaque pronostic affiche l'historique de son marché : nombre de pronostics réglés prédits hors échantillon, réussite, borne basse de Wilson, et statut de calibration (« suffisante » à partir de 1 801 pronostics, « insuffisante » en dessous : aucun taux fiable n'est alors annoncé). **Une calibration insuffisante, ou absente, n'est pas un jugement sur le marché : il reste sélectionnable selon le modèle global.** Un marché n'est déclaré réellement faible qu'avec au moins 100 retenus réglés, un déficit significatif et un déficit répété sur deux périodes chronologiques ; même alors, la suspension est désactivée par défaut et il est seulement signalé (section « Correction du garde-fou »).

Commandes (aucune n'est branchée sur une page ou un workflow) :

| Commande | Effet |
|---|---|
| `python -m archetype_selector classement --jour AAAA-MM-JJ` | affiche le classement complet du jour, n'écrit rien |
| `python -m archetype_selector geler --jour AAAA-MM-JJ [--sortie FICHIER]` | écrit le classement (par défaut `data/selector/classement.json`) et ajoute le gel au journal immuable `data/selector/journal.jsonl` |
| `python -m archetype_selector verifier` | contrôle le journal : chaîne d'empreintes, gel avant chaque coup d'envoi, retenus éligibles et au-dessus du seuil |
| `python -m archetype_selector calibrer --predictions wf_selecteur.pkl` | seuil (règle ensemble + plancher) et contrôle par marché sur les prédictions hors échantillon du rejeu → `modele.json` |
| `python -m archetype_selector bilan` | règle le dernier pronostic gelé avant le coup d'envoi de chaque match → `data/selector/bilan.json` |

Le classement contient tous les matchs du jour pas encore commencés (ceux déjà commencés sont écartés et listés), un pronostic par match : rang, probabilité, cote BetPawa vérifiée, moteurs d'accord, moteurs opposés, moteurs neutralisés, motif d'exclusion, entrées des moteurs avec leurs empreintes, et la mention retenu ou non.
Le journal est en ajout seul : chaque gel écrit un en-tête (heure, empreinte SHA-256 du modèle, seuil, moteurs calibrés, état des sources) puis une ligne par match ; chaque ligne est chaînée à la précédente par une empreinte SHA-256. Modifier, retirer ou insérer une ligne casse la chaîne.

## 2. Tests chronologiques

| Test | Données | Cotes | Séparation |
|---|---|---|---|
| Rejeu saison par saison | 15 saisons Football-Data (2011-12 → 2025-26), 956 788 pronostics | reconstruites | tout est appris sur les saisons d'avant, puis gelé pour la saison testée |
| **Réel A : la validation sur le réel** | journaux gelés des moteurs, 27/10 → 08/12/2026, 6 949 pronostics réglés | **vraies BetPawa** | modèle et seuil appris sur le rejeu (jusqu'à 2025-26), appliqués tels quels |
| Réel B : variante de sensibilité | mêmes journaux, mêmes journées que A depuis le 23/11 | **vraies BetPawa** | tout réappris jusqu'au 22/11, gelé, joué du 23/11 au 08/12 |

Le rejeu s'arrête le 03/09/2026 et les journaux commencent le 27/10/2026 : aucun match commun.

**A et B portent sur les mêmes journées : B n'est pas une seconde validation indépendante.** La seule validation sur le réel est A, sur toute la période. B dit seulement si le résultat tient quand tout est réappris sur le réel.

Contrôles sur les journaux réels : 15 034 entrées acceptées, **0 rejetée** (toutes horodatées et gelées avant le coup d'envoi, chaînes d'empreintes de Verdict et des sélections intactes) ; 2 313 paris ont plusieurs versions gelées (18 934 versions lues en tout), seule la dernière avant le coup d'envoi compte.
**Best sélection est absente de l'évaluation sur le réel** : elle n'a pas de journal gelé, et `journal_selections.jsonl` ne garde ni la note de la matrice ni la catégorie qu'elle utilise. Elle est évaluée en rejeu, et intégrée au classement du jour.

## 3. Résultats : sélecteur contre chaque moteur seul

### Rejeu 2011-12 → 2025-26 (règles gelées chaque saison)

| | Réussite | Paris | Par jour | Wilson | Cote moyenne |
|---|---|---|---|---|---|
| **Sélecteur** | **74,9 %** | 53 933 | 17,5 | 74,6 % | 1,27 |
| Sigma | 73,9 % | 49 110 | 16,6 | 73,5 % | 1,29 |
| Élites | 75,7 % | 2 018 | 1,8 | 73,8 % | 1,30 |
| Verdict TIENT | 68,3 % | 382 582 | 117 | 68,1 % | 1,39 |
| Catégories | 69,6 % | 64 291 | 21,1 | 69,2 % | 1,38 |
| Best sélection | 69,6 % | 27 532 | 9,1 | 69,0 % | 1,38 |

**Mêmes matchs.** Sur les matchs où le moteur et le sélecteur ont chacun un pronostic :

| Moteur | Matchs | Moteur | Sélecteur |
|---|---|---|---|
| Sigma | 36 655 | 74,2 % | 74,9 % |
| Élites | 1 597 | 76,0 % | 77,5 % |
| Verdict TIENT | 53 450 | 69,0 % | 74,9 % |
| Catégories | 29 961 | 70,2 % | 75,1 % |
| Best sélection | 18 868 | 70,3 % | 75,3 % |

**Même volume chaque jour.** Le sélecteur prend ses N premiers pronostics, N étant le volume du moteur ce jour-là :

| Moteur | Moteur | Sélecteur |
|---|---|---|
| Sigma | 73,9 % | 74,9 % |
| Élites | 75,7 % | 77,0 % |
| Best sélection | 69,6 % | 75,2 % |
| Catégories | 69,6 % | 75,0 % |

**Par période.**

| Période | Contamination | Sélecteur | Meilleur moteur à volume comparable (Sigma) |
|---|---|---|---|
| 2011-16 | Catégories réglée sur ces saisons | 75,1 % (15/jour) | 73,7 % |
| **2017-20** | **aucun moteur rejoué réglé dessus** | **74,5 %** (22,7/jour) | 73,2 % |
| 2021-25 | Sigma et Élites réglés sur ces saisons | 75,2 % (16,3/jour) | 74,7 % |

**Stabilité.**
- **Par saison :** 73,1 / 75,6 / 75,2 / 75,1 / 75,7 / 75,5 / 75,0 / 74,9 / 74,1 / 73,8 / 76,0 / 75,6 / 75,0 / 73,3 / 76,1 %. Aucune saison sous 73 %.
- **Par championnat :** le plus faible, avec 200 pronostics ou plus, est la Bundesliga, à 73,2 %.
- **Par marché :** de 73,4 % (handicap +1,5 extérieur) à 77,8 % (X2).
- **Jours sans sélection :** 189 sur 3 263 (5,8 %).

**Volume et réussite.** Prendre les k premiers pronostics de chaque jour donne :

| k | 1 | 2 | 3 | 5 | 8 | 12 | 20 |
|---|---|---|---|---|---|---|---|
| Réussite | 76,2 % | 76,4 % | 75,9 % | 75,6 % | 75,0 % | 74,7 % | 74,5 % |

Le classement sait donc ordonner, mais l'écart entre le haut et le bas reste faible.

### Réel, vraies cotes BetPawa (après les corrections du 09/12)

Chiffres de la règle de seuil unitaire d'origine. Avec la règle « ensemble + plancher » en place depuis le 09/12 : 74,4 % sur 1 277 retenus, 950 gagnants au lieu de 537 (section « Productivité »).

| Test | Sélecteur | Par jour | Wilson | IC 95 % (jours) | Cote | Témoin « cote seule » |
|---|---|---|---|---|---|---|
| **A, toute la période (la validation)** | **75,5 %** sur 711 | 22,9 | 72,2 % | 72,0-78,1 % | 1,27 | 75,1 % |
| A, avant le 23/11 (descriptif) | 74,1 % sur 262 | 17,5 | 68,4 % | 67,8-79,3 % | 1,27 | 75,0 % |
| A, depuis le 23/11 (descriptif) | 76,4 % sur 449 | 28,1 | 72,2 % | 72,2-78,8 % | 1,27 | 75,1 % |
| B, sensibilité, mêmes journées que la ligne précédente | 73,6 % sur 870 | 54,4 | 70,5 % | 70,6-76,8 % | 1,29 | 72,2 % |

Moteurs seuls sur toute la période (A) :

| Moteur | Réussite | Paris | Cote |
|---|---|---|---|
| Verdict TIENT | 67,9 % | 3 752 | 1,40 |
| Catégories | 70,5 % | 701 | 1,41 |
| Sigma | 69,2 % | 26 | 1,29 |
| Élites | 60,0 % | 5 | 1,30 |
| Omega (neutralisé) | 67,2 % | 3 072 | 1,43 |
| Sigma Europe (neutralisé) | 33,3 % | 3 | 1,28 |

Mêmes matchs (A), moteur contre sélecteur : Verdict 71,2 % contre 75,6 % (700 matchs) ; Catégories 69,6 % contre 76,6 % (222) ; Sigma 65,0 % contre 66,7 % (15).
Le garde-fou du commit 7aa1294 faisait passer A à 75,7 % sur 707 en écartant 5 retenus (3 gagnants) ; le garde-fou corrigé n'écarte rien : A revient à 75,5 % sur 711 (section « Correction du garde-fou »).

**Jouabilité réelle des retenus.** Sur les 711 retenus, 701 ont un relevé BetPawa pris avant le coup d'envoi (le matin du match). Dans ce relevé, **150 sur 701 (21 %) n'étaient plus jouables** : leur meilleure cote était passée sous 1,26 (baisse médiane de 0,02), ou, pour 3 d'entre eux, le marché n'y figurait plus. Les 551 encore jouables ont gagné à 75,7 % (Wilson 71,9 %). Les retenus étant pris tout près de 1,26 (cote moyenne 1,27), une petite baisse de cote suffit à les rendre injouables : il faut jouer tôt, et la vérification de la cote au moment de la sélection est indispensable.

## Finalisation du 09/12 : corrections et avant / après

| Point | Correction | Effet mesuré |
|---|---|---|
| 1. Horodatage | rejet de toute entrée sans `gele_le` ou `coup_d_envoi_utc`, ou gelée au coup d'envoi ou après ; journaux chaînés vérifiés | 0 rejet sur 15 034 entrées : les journaux réels étaient déjà propres ; la règle est désormais garantie et testée |
| 2. Versions gelées | empreinte de la version source, fichier et ligne, nombre de versions, sur chaque entrée et dans le journal du sélecteur | 2 313 paris à plusieurs versions ; la dernière avant le coup d'envoi est utilisée |
| 3. Best sélection | recalculée chaque jour, identique au JavaScript ; état de chaque source dans le classement | présente le 10/12 (7 paris) ; absente du réel, signalé |
| 4. Omega, Sigma Europe | neutralisés (ni accord, ni désaccord, ni cote) ; seuls, jamais retenus | A : 75,6 % sur 710 → 75,5 % sur 711. 10/12 : 14 → 13 retenus, seul Rennes - D. Zagreb (Sigma Europe seul) sort |
| 5. Cote BetPawa | cote vérifiée dans le relevé BetPawa antérieur à la sélection et au coup d'envoi | 10/12 : les 13 retenus ont une cote vérifiée ≥ 1,26 ; en réel, 21 % des retenus n'étaient plus jouables au dernier relevé |
| 6. A et B | A est la seule validation ; B est une variante de sensibilité sur les mêmes journées | B (moteurs calibrés sur le réel : Verdict seul) : 74,7 % sur 789 → 73,6 % sur 870 |
| 8. Sorties du jour | `geler` : classement complet, retenus, journal immuable ; `verifier`, `bilan` | premier gel le 09/12 à 12:37 UTC pour le 10/12 : 34 matchs, 13 retenus, journal valide |

Le rejeu (section précédente) ne change pas : Omega et Sigma Europe n'y figurent pas, et le modèle réappris est identique coefficient pour coefficient (seule la liste des moteurs calibrés est ajoutée à `modele.json`).

## Productivité : le plus de gagnants par jour (09/12)

**Objectif.** Proposer chaque jour le plus grand nombre possible de pronostics réellement gagnants et jouables, en gardant un taux de réussite élevé et stable. L'ordre de priorité : gagnants par jour, puis réussite, puis stabilité, puis disponibilité aux cotes acceptables (1,26 au minimum).

**Le défaut de la règle d'origine.** Elle exigeait que CHAQUE retenu, pris seul, soit aussi fiable que le meilleur moteur (74,2 %). Elle écartait ainsi des pronostics à 72-74 % de réussite réelle : des gagnants perdus pour quelques dixièmes de point.

**Walk-forward 2014-25** (`productivite.py` ; 12 saisons, 2 622 jours ; chaque seuil gelé avant sa saison, sur l'historique hors échantillon des saisons d'avant) :

| Règle | Retenus/jour | **Gagnants/jour** | Réussite | Wilson | Cote | Pire / meilleure saison | Pire championnat (≥ 200) | Pire marché (≥ 300) | Jours sans sélection |
|---|---|---|---|---|---|---|---|---|---|
| Unitaire (d'origine) | 16,8 | 12,6 | 74,95 % | 74,5 % | 1,272 | 73,3 / 76,1 % | Bundesliga 72,7 % | handicap −1,5 ext. 73,1 % | 153 |
| Ensemble seul | 24,3 | 18,0 | 74,28 % | 73,9 % | 1,281 | 73,1 / 75,2 % | Bundesliga 72,1 % | +2,5 buts 70,1 % | 31 |
| **Ensemble + plancher (retenue)** | **23,9** | **17,8** | **74,35 %** | 74,0 % | **1,280** | 73,1 / 75,2 % | Bundesliga 72,5 % | +2,5 buts 70,2 % | 34 |

- **+41 % de gagnants par jour** (17,8 contre 12,6) pour 0,6 point de réussite en moins.
- **Stabilité tenue.** La pire saison passe de 73,3 à 73,1 %. L'écart entre championnats se resserre (écart-type de 0,90 à 0,75 point), et celui entre marchés aussi (de 1,14 à 0,99 point). Les journées faibles (sous 60 % avec au moins 5 retenus) restent dans la même proportion : 8,7 % des journées, contre 8,6 %. Les jours sans sélection tombent de 153 à 34.
- **Cotes plus jouables.** La cote moyenne monte de 1,272 à 1,280, et la part des retenus sous 1,30 baisse de 94 % à 81 % : moins de retenus collés au minimum de 1,26.
- Le plancher ne coûte que 0,2 gagnant par jour par rapport à « ensemble seul ». Il empêche, certaines saisons, de descendre jusqu'à des pronostics à 60 % de probabilité.

**Réel A** (journaux gelés, vraies cotes BetPawa, mêmes journées et mêmes entrées ; seuil gelé avant la période) :

| Règle | Retenus | Réussite | Wilson | Gagnants | Cote | Gagnants encore jouables au dernier relevé |
|---|---|---|---|---|---|---|
| Unitaire (d'origine) | 711 | 75,5 % | 72,2 % | 537 | 1,270 | 417 |
| **Ensemble + plancher** | 1 277 | 74,4 % | 71,9 % | **950** | 1,284 | **809** |

Sur le réel : 77 % de gagnants en plus, et presque deux fois plus de gagnants encore jouables au dernier relevé avant le match. Les retenus encore jouables y passent de 79 % à 87 % des retenus vérifiables, car leurs cotes sont moins collées à 1,26. Mêmes matchs : Verdict 69,6 % contre 74,3 % pour le sélecteur (1 254 matchs) ; Catégories 71,0 % contre 76,0 % (375).

**Ce qui est en place.** `modele.json` : `regle_seuil` = `ensemble+plancher`, `seuil` 0,7141 (au lieu de 0,7381), `plancher` 0,6967, `seuil_unitaire` gardé pour comparaison. Sur tout l'historique hors échantillon 2011-25, ce seuil retient 81 178 pronostics sur 88 863, à 74,22 %. Le contrôle par marché compare désormais chaque marché au plancher (un marché est réellement faible si ses retenus sont, de façon significative et répétée, moins fiables que ce qu'un moteur propose seul) ; aucun ne l'est aujourd'hui. Si aucun autre moteur n'a de volume (cas du test B), le plancher est la cible elle-même : la règle redevient unitaire, prudente.

## Exécution automatique (09/12, déclenchement corrigé)

Workflow `.github/workflows/selector.yml`, nouveau et indépendant : aucun moteur, aucune page, aucun autre workflow n'est modifié.
- **Déclenchement automatique, seulement si tout est vrai** (job `garde`, décision dans `archetype_selector/automatisation.py`, testée) :
  - « Calibration P1 (mode parallèle) » s'est terminée avec `conclusion == success` (jamais après un échec, une annulation, un délai dépassé) ;
  - elle a tourné sur la branche `main` de ce dépôt (filtre `branches: [main]`, puis branche et dépôt revérifiés ; jamais depuis une autre branche, un fork ou une pull request) ;
  - le « Pipeline quotidien » qui l'a précédée sur `main` a lui aussi réussi. La calibration part après **chaque** fin du pipeline, même en échec : le 04/12, le pipeline 47438978831 a échoué à 23:04:33 et la calibration 47443703181 est partie à 23:04:37 ; le 08/12 à 05:00, la calibration 47990779846 a réussi juste après un pipeline annulé. Si l'API GitHub ne répond pas, pas de gel.
  - Double barrière : le job de gel relit aussi `conclusion`, branche et dépôt dans son propre `if`.
- **À la main :** Actions > ARCHETYPE Selector > Run workflow, depuis `main` seulement (décision humaine, sans contrôle du pipeline).
- **Concurrence :** groupe propre `archetype-selector`, deux gels ne tournent jamais en même temps. Il ne partage plus le groupe du pipeline : GitHub annule le passage *en attente* d'un groupe quand un nouveau arrive, un gel aurait pu annuler un pipeline en attente. Un refus n'entre dans aucun groupe.
- **Étapes :** tests du sélecteur ; journal vérifié ; gel d'aujourd'hui et des 3 jours suivants, à l'heure de Douala ; journal revérifié ; bilan.
- **Relances :** une relance dont le classement est identique au dernier gel du jour n'ajoute rien au journal (la sortie garde l'heure du gel existant). Un vrai changement (cote, source, match commencé) ajoute un gel ; le bilan règle chaque match une fois, avec le dernier gel avant son coup d'envoi. `verifier` signale un gel en double ou un match classé deux fois dans un gel.
- **Publication :** seul `data/selector` est ajouté ; un autre fichier modifié est signalé (avertissement) et n'est pas publié. Avant chaque push, après `pull --rebase` : journal revérifié et liste des fichiers envoyés limitée à `data/selector/` ; sinon rien n'est publié. Conflit de rebase : rien n'est publié. Push concurrent d'un autre workflow : rebase et nouvel essai (4 au plus).
- **Preuves avant fusion :** `.github/workflows/selector-ci.yml` tourne sur les branches `selector/**` seulement, en lecture seule : suite complète, les quatre cas de déclenchement avec la vraie ligne de commande, gel à blanc avec relance identique.

## Page publique (09/12)

`selector.html` (+ `af-selector.css`, `af-selector.js`) : nouvelle page, aucune autre page modifiée. Affichage seul, aucune décision.
- **En-tête :** nombre de pronostics retenus du jour, réussite visée, cote minimale, heure du gel.
- **Jours :** les 7 derniers jours, aujourd'hui et les 3 jours suivants (heure de Douala), avec pour chacun « gagnés / réglés » ou le nombre de retenus. Le workflow gèle aujourd'hui et les 3 jours suivants à chaque passage du pipeline : un match pas encore commencé est regelé avec les cotes et pronostics du moment, le bilan prend le dernier gel avant son coup d'envoi.
- **Nom du pari :** celui de BetPawa, tiré du marché exact sur lequel la cote a été relevée (« Total buts : -3.5 », « Double chance : 1X », « Pise marque -1.5 buts », « Cage inviolée Arezzo : Non », « Handicap : Odra +1.5 »…), avec la phrase simple en petit dessous.
- **Historique des équipes :** sous chaque carte, repliés, les derniers matchs À domicile / À l'extérieur / H2H du module commun à tous les moteurs (`af-derniers-onglets.js`, `data/derniers_onglets.json`) ; même couverture que les moteurs (championnats reliés à un historique).
- **Sélection :** une carte par pronostic retenu (championnat et drapeau, équipes, heure ou score final, pari en mots simples, cote BetPawa, chance estimée avec le seuil d'entrée, moteurs d'accord, statut à venir / en cours / gagné / perdu). Tri « les plus sûrs » ou « par heure ». Les matchs non retenus sont repliés en bas, avec leur chance estimée.
- **Résultats réels :** réussite, gagnés sur réglés, cote moyenne, barre gagnés/perdus jour par jour ; le test sur 12 saisons est affiché à part, comme référence.
- **Données :** `classements/AAAA-MM-JJ.json` (dernier gel du jour) et `bilan.json` (dernier gel avant chaque coup d'envoi, réglé), qui porte désormais aussi championnat, coup d'envoi, moteurs et rang : un match déjà commencé au moment d'un nouveau gel reste affiché.
- Libellés des paris vérifiés contre la définition Python des marchés sur tous les scores (test `test_page_selector_libelles_et_donnees`).

## Calibration par marché (09/12)

**La question.** Une victoire sèche, une double chance, un +1,5 but ou un BTTS n'ont pas la même probabilité. Le sélecteur leur applique-t-il un taux commun ?

**Ce que fait le code.** La probabilité estimée est propre à chaque pronostic : elle part de la cote BetPawa du marché, et le modèle a un effet propre à chaque marché canonique (les paris équivalents, comme handicap +0,5 domicile et double chance 1X, sont réunis car ils gagnent sur exactement les mêmes scores). Ce qui est commun, c'est l'exigence : chaque pronostic retenu doit avoir une chance de gagner au moins égale à celle du meilleur moteur seul. Une victoire sèche n'est retenue que si sa cote la rend aussi sûre qu'une double chance retenue. La faiblesse réelle était ailleurs : la calibration (probabilité annoncée contre réussite réelle) n'était vérifiée que tous marchés confondus.

**Test, en chronologique strict** (`calibration_marches.py`). Rejeu 2014-25, 12 saisons. Pour chaque saison, l'historique de calibration est fait des prédictions hors échantillon des saisons d'avant uniquement. Cinq règles, toutes gelées avant la saison testée :

| Règle | Réussite | Retenus par jour | **Gagnants par jour** | Pire marché (≥ 300 retenus) | Marchés nettement sous la cible |
|---|---|---|---|---|---|
| **G0 : seuil global (actuel)** | 74,95 % | 16,8 | **12,6** | 73,1 % | 0 |
| G0 + garde-fou corrigé, suspension active | 74,96 % | 16,8 | 12,6 | 73,1 % | 0 |
| G : seuil global, historique long | 75,25 % | 14,4 | 10,8 | 73,1 % | 0 |
| M : seuil propre à chaque marché ; marché insuffisant exclu | 75,11 % | 12,6 | 9,5 | 74,6 % | 0 |
| Mg : seuil propre à chaque marché ; marché insuffisant au seuil global | 75,32 % | 15,0 | 11,3 | 73,8 % | 0 |
| R : cible et seuil propres à chaque marché | 75,22 % | 13,2 | 9,9 | 73,5 % | 0 |

Ce que montrent ces chiffres :
1. **Les modèles actuels sont déjà calibrés marché par marché, au niveau du bruit.** L'erreur entre la réussite annoncée et la réussite réelle, par marché et par saison, est de 1,87 point avec la probabilité du modèle, pour un bruit d'échantillonnage attendu de 1,88 point. Une courbe de calibration propre à chaque marché fait **pire** hors échantillon : 2,17 points. Elle apprend le hasard.
2. **Les écarts entre marchés ne se répètent pas.** Corrélation de l'écart (réussite moins probabilité) entre 2011-17 et 2018-25 : 0,09 pour les retenus, −0,12 pour tous les pronostics. Le test de calibration par marché est compatible avec le hasard (χ² = 32,4 pour 25 marchés). La fourchette de 73,4 à 77,8 % est surtout du bruit.
3. **Des seuils propres à chaque marché coûtent des gagnants** : de 1,3 à 3,2 gagnants par jour en moins, pour au plus 0,4 point de réussite en plus.
4. **Il faut 1 801 pronostics réglés pour mesurer la réussite d'un marché à ± 2 points près.** Avec 15 saisons de rejeu, 12 marchés sur 40 les ont. Les retenus des autres marchés ont gagné **75,3 % sur 10 921**, plus que ceux des marchés bien fournis (74,8 %) : les exclure ferait perdre de bons pronostics sans gain de fiabilité.
5. **Un garde-fou par marché ne fait pas gagner plus** : voir la section suivante.

**Ce qui est en place.**
- Probabilité propre à chaque pronostic (cote du marché, effet du marché) et exigence commune de fiabilité : inchangées, car c'est ce qui donne le plus de gagnants à fiabilité égale.
- Contrôle par marché (`controle_marches` dans `modele.json`, calculé sur les 88 863 pronostics hors échantillon du rejeu 2011-25) : statut de calibration, réussite, Wilson, retenus passés par période chronologique et résultat du contrôle de chaque marché, affichés sur chaque pronostic. Calibration insuffisante ou absente : sélectionnable.
- Les seuils par marché (M, Mg, R) restent dans la bibliothèque (`calibration_par_marche`, `seuils_lignes`) et dans l'étude, pour être réévalués quand l'historique grandira.

**Sur le réel** (A, 711 retenus), aucun marché n'a assez de pronostics pour être jugé seul : le plus fourni, la double chance 12, en a 134 (73,1 %, Wilson 65,1 %). Les retenus des marchés à calibration insuffisante y gagnent 77,8 % (126), ceux des marchés suffisants 75,2 % (580), ceux des marchés sans historique 3 sur 5. Détail complet : `resultats_reel.json`, clé `retenus_par_marche_tous`.

## Correction du garde-fou par marché (09/12)

**Le défaut.** Le garde-fou du commit `7aa1294` suspendait un marché dès que la borne haute à 95 % de ses retenus passés passait sous la cible, quel que soit leur nombre, et ne retenait jamais un marché sans historique. Il suspendait ainsi `1N & -2,5 buts` sur 2 pertes, et confondait « historique insuffisant » et « marché mauvais ».

**La règle corrigée** (`controle_marches`). Un marché n'est déclaré réellement faible que si les trois conditions sont réunies :
1. au moins **100 retenus réglés** ;
2. un déficit significatif : borne haute à 95 % de leur réussite sous la cible ;
3. un déficit **répété** : ses retenus, coupés en deux périodes chronologiques successives, sont sous la cible dans chacune.

Une calibration insuffisante ou absente ne déclenche jamais rien : le marché reste sélectionnable selon le modèle global. `1N & -2,5 buts` n'est plus suspendu (test automatique).

**Walk-forward 2014-25** (12 saisons, 2 622 jours ; modèle global et seuil global gelés avant chaque saison ; historique du garde-fou limité aux saisons d'avant) . Le walk-forward complet du modèle (2011-25) a été relancé le 09/12 : les 692 903 probabilités sont identiques à celles utilisées (écart maximal nul), et les résultats ci-dessous aussi :

| Variante | Réussite | Retenus | Gagnants | Gagnants par jour | Cote | Pire / meilleure saison |
|---|---|---|---|---|---|---|
| **Seuil global seul** | 74,95 % | 44 151 | **33 090** | **12,62** | 1,272 | 73,3 / 76,1 % |
| Garde-fou de 7aa1294 | 74,96 % | 43 949 | 32 943 | 12,56 | 1,272 | 73,3 / 76,1 % |
| Garde-fou corrigé (suspension active) | 74,96 % | 43 968 | 32 959 | 12,57 | 1,272 | 73,3 / 76,1 % |

Ce que chaque garde-fou retire et ajoute, par rapport au seuil global seul (un pari écarté peut être remplacé par un autre pari du même match) :

| Garde-fou | Supprimés | dont gagnants | dont perdants | Ajoutés (gagnants / perdants) | **Gagnants nets** |
|---|---|---|---|---|---|
| 7aa1294 | 254 | 181 | 73 | 52 (34 / 18) | **−147** |
| Corrigé | 231 | 164 | 67 | 48 (33 / 15) | **−131** |

Le garde-fou corrigé ne se déclenche plus que sur deux marchés, ceux dont le déficit se répète : N2 & +1,5 buts (138 retenus supprimés, 97 gagnants) et +2,5 buts (93, 67 gagnants). Les suspensions sur petits échantillons (`1N & -2,5`, `N2 & -2,5`, `dom +2,5`, `-2,5 buts` : 8 retenus, dont 5 gagnants) ont disparu. Par saison, la réussite ne bouge pas de plus de 0,12 point.

**Réel A** (mêmes journées, mêmes entrées, tables gelées avant la période) :

| Variante | Réussite | Retenus | Gagnants | Effet |
|---|---|---|---|---|
| Seuil global seul | 75,53 % | 711 | 537 | — |
| Garde-fou de 7aa1294 | 75,67 % | 707 | 535 | 5 écartés (3 gagnants, 2 perdants : 4 marchés jamais vus dans le rejeu), 1 gagnant ajouté : −2 gagnants |
| Garde-fou corrigé | 75,53 % | 711 | 537 | rien n'est écarté |

**Décision.** Même corrigé, le garde-fou supprime 164 gagnants pour 67 perdants, soit 131 gagnants de moins sur 12 saisons, pour un gain de 0,01 point de réussite. Selon l'objectif fixé (le maximum de gagnants jouables sans dégrader la fiabilité), ce n'est pas une amélioration. Le contrôle corrigé est donc **calculé et affiché, mais sa suspension est désactivée** (`suspension_marches_active: false` dans `modele.json`). Un marché qui remplirait les trois conditions resterait sélectionnable, avec une alerte « déficit significatif et répété ». Aujourd'hui, sur tout l'historique 2011-25, aucun marché ne les remplit : avec ou sans suspension, le classement est identique.

Fichiers : `garde_fou_marches.py` → `resultats_garde_fou_marches.json`.

## 4. D'où vient le gain (à lire avant toute décision)

**Le sélecteur ne bat pas la cote, et ce n'est pas son but.** Sa réussite est celle du témoin « la cote seule » à 0,1 point près (74,9 % contre 75,0 % en rejeu). Son gain sur les moteurs vient de trois choses :

1. **Le choix du pari le plus probable de chaque match, parmi tous les moteurs.** Les moteurs proposent souvent des paris à 1,35-1,45 ; le sélecteur prend l'option jouable la plus sûre (cote moyenne 1,27).
2. **La normalisation.** Un même pari sous plusieurs noms donne la meilleure cote BetPawa disponible, et compte une seule fois.
3. **Un seuil appris.** Il écarte les jours et les paris sous la fiabilité du meilleur moteur.

**Accords et désaccords.** Ils pèsent peu : la validation chronologique les efface presque.
- Seule exception régulière : la combinaison **Sigma + Élites + Verdict**. Elle fait +3,1 points au-dessus de la cote, positifs 11 saisons sur 15, mais sur seulement 564 pronostics, et Élites a été réglé sur 2021-26.
- Un désaccord coûte environ 1 à 2 points.

## 5. Limites constatées

- **Cotes du rejeu reconstruites.** Seuls les journaux réels portent les vraies cotes, et ils ne couvrent que six semaines.
- **Données manquantes par moteur.**
  - Omega : aucun rejeu, journal réel seulement. Il est neutralisé jusqu'à ce qu'un modèle soit appris sur un historique qui le contienne.
  - Sigma Europe : coupes d'Europe absentes de la base, et 3 pronostics réglés en réel. Neutralisé de même.
  - Best sélection : pas de journal réel ; elle n'est évaluée qu'en rejeu.
- **Cote vérifiée sur le dernier relevé seulement.** Le flux garde un seul relevé BetPawa par match (le dernier). La cote est vérifiée sur ce relevé s'il précède la sélection ; un relevé plus ancien n'est pas conservé.
- **Échantillons réels trop petits** pour juger Sigma (26), Élites (5) et Sigma Europe (3) en production.
- **Contamination des paramètres.**
  - Sigma et Élites ont été réglés sur 2021-26. Quand ces saisons servent de validation (tests 2023 et 2024), la pénalité choisie devient faible, et 2024 tombe à 73,3 %, la pire saison. La période propre 2017-20 est la référence.
  - Verdict utilise des règles et un modèle xG appris sur le flux de 2026.
  - La matrice de Best sélection a été réglée sur des résultats réels de 2026.
- **Calibration par marché limitée par le volume.** 28 marchés sur 40 ont moins de 1 801 pronostics dans le rejeu : leur réussite propre n'est pas connue à ± 2 points. Ils sont signalés comme tels, pas exclus, car leurs retenus ont gagné au moins autant que les autres.
- **Validation peu sensible à la pénalité.** Les pertes de validation varient à la 5e décimale. Les effets des moteurs ne sont pas mesurables au-delà de la cote, d'où des pénalités très fortes (jusqu'à la plus forte de la grille dans le test B).
- **La référence dépend des moteurs présents.** En réel seul (B), seul Verdict a un historique dans les deux semaines de validation : il devient la référence (68,3 %), donc le seuil est plus bas et le volume plus grand (54 par jour). Le modèle de production garde la référence du rejeu : Sigma, 74,2 %, seuil 0,738.

## 6. Avant toute mise en production

1. Le gel quotidien est automatique (section « Exécution automatique »). Il peut être relancé à la main : un gel identique au précédent n'ajoute rien, un gel différent s'ajoute au journal, et le bilan prend le dernier gel avant chaque coup d'envoi.
2. Suivre `data/selector/bilan.json` : gagnants par jour, réussite et cotes des pronostics gelés, sur des jours réels. C'est le seul test sans aucune contamination ni cote reconstruite.
3. Décider ensuite, avec Patrick, s'il remplace ou complète le Ticket Accord.
