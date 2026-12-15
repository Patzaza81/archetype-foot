# Préparation commerciale — audit et plan de fiabilisation

Date de l'audit : 15 décembre 2026  
Branche de travail : `commercialisation/fiabilisation-2026-12`  
Périmètre : préparation produit, sécurité des pages statiques, preuve de performance et capacité d'exploitation.  
**Aucun moteur de pronostic ni fichier de données sportives n'est modifié par ce chantier.**

## 1. Verdict

ARCHETYPE Foot dispose d'un socle d'analyse substantiel et d'automatisations actives. Il n'est toutefois pas encore prêt à vendre des abonnements : les pages de compte n'étaient pas reliées à un fournisseur d'identité, aucun paiement n'était réellement actif, le dépôt public exposait une fausse protection administrateur et les données historiques sont volumineuses.

État de décision : **pilote public gratuit et mesuré possible ; encaissement d'abonnements à différer** jusqu'à validation des contrôles P0 ci-dessous.

## 2. Éléments observés dans le dépôt

| Domaine | Preuve consultée | Conclusion |
|---|---|---|
| Automatisation | Runs Actions du 15/12/2026 : pipeline quotidien, Selector, calibration P1, renseignements FotMob et CI terminés avec succès | Automatisation active sur les exécutions observées ; cela ne prouve pas l'absence d'incident à chaque run |
| Sélection | `data/selector/bilan.json` | 307 gagnés / 409 réglés = 75,06 % sur la fenêtre présente dans le fichier ; échantillon court, pas une promesse |
| Sélection historique | `data/selector/modele.json` | 75,04 % sur 11 150 retenus de validation historique ; à distinguer du suivi réel récent |
| Tickets | `docs/TICKETS_NOTE.md` et `data/tickets_note/page.json` | Test hors échantillon : 346 retenus, 70,8 % contre 63,3 % ; rendement flat-stake des tickets encore négatif (−13 à −17 %) |
| Comptes | `compte.html`, `inscription.html`, `abonnement.html` avant correctif | Formulaires de démonstration sans création de compte ni authentification effective |
| Paiement | `abonnement.html` avant correctif | MTN MoMo et Orange Money mentionnés, mais aucun prestataire / flux de paiement actif |
| Admin | `admin.js` et `admin.html` avant correctif | Mot de passe codé côté client ; protection contournable et sans effet sur les JSON publics |
| Hébergement | `wrangler.jsonc` | Cloudflare sert les assets depuis la racine du dépôt |
| Volume | métadonnées GitHub du dépôt | taille annoncée : environ 992 802 Ko ; plusieurs fichiers JSON historiques de 15 à 42 Mo |

Les taux de réussite ne sont pas des taux de rendement. Les résultats historiques, le test hors échantillon et les résultats réels gelés doivent rester trois séries distinctes dans toute communication commerciale.

## 3. Correctifs appliqués sur cette branche

1. Retrait de l'authentification administrateur fictive codée dans le JavaScript.
2. Tableau de diagnostic explicitement présenté comme public ; aucune donnée confidentielle ne doit y être placée.
3. Retrait du faux formulaire de connexion : aucun mot de passe ou identifiant n'est demandé sans backend réel.
4. Inscription présentée comme fermée tant que la vérification SMS / Google n'est pas raccordée.
5. Abonnement présenté comme non ouvert ; les pages ne sollicitent plus de coordonnées ou de paiement.
6. Ajout d'un test automatisé de non-régression pour ces garde-fous.

**Limite sécurité importante :** le retrait du secret du fichier courant ne l'efface pas des anciens commits Git déjà publiés. Le secret doit être considéré comme compromis et changé s'il est encore utilisé ailleurs. Un nettoyage d'historique Git nécessiterait une opération coordonnée et un push forcé ; elle n'est pas exécutée ici.

## 4. Priorités avant le premier client payant

### P0 — Obligatoire

- Choisir un fournisseur d'authentification gérant téléphone/SMS et Google OAuth.
- Implémenter vérification du numéro, connexion, récupération, déconnexion, suppression de compte et limitation anti-abus.
- Stocker les profils et abonnements dans une base privée avec règles d'accès côté serveur ; jamais dans des JSON statiques publics.
- Choisir un prestataire de paiement autorisé et compatible avec le Cameroun. Vérifier les notifications serveur signées, la confirmation transactionnelle, l'idempotence, les remboursements et la réconciliation.
- Définir les droits d'accès serveur : le client ne peut jamais s'accorder lui-même un abonnement payant.
- Ajouter politique de confidentialité, conditions d'utilisation/vente, politique de remboursement, prix TTC, renouvellement et contact de support.
- Faire valider les obligations locales applicables aux services de pronostics sportifs, à la publicité et à la protection des données avant encaissement.
- Déplacer toute administration derrière un contrôle serveur ou une protection d'accès Cloudflare ; ne jamais compter sur un écran JavaScript.
- Examiner les fichiers publiés dans `assets.directory="."` et exclure explicitement les fichiers non destinés au public.

### P1 — Fiabilité et preuve

- Publier un bilan par moteur et famille de marchés avec nombre de paris réglés, gagnés, perdus, annulés, taux, intervalle de confiance de Wilson et rendement flat-stake.
- Séparer clairement : replay historique, validation hors échantillon, suivi réel gelé avant coup d'envoi.
- Afficher la date de dernière mise à jour, les données manquantes et les matchs non réglés.
- Ne jamais présenter une probabilité comme une garantie ni transformer une fréquence de réussite en promesse de gains.
- Conserver le principe « aucun pronostic » lorsque les données ou la preuve sont insuffisantes.

### P1 — Performance et exploitation

- Garder les données quotidiennes légères et servir les archives volumineuses depuis un stockage objet / CDN distinct.
- Ne pas charger les journaux complets sur la page d'accueil ou les écrans mobiles.
- Produire des fichiers publics compacts par date, page et moteur ; charger l'historique à la demande.
- Mesurer les temps de chargement réels sur iPhone et réseau mobile avant de fixer les objectifs de performance.
- Ajouter une surveillance des échecs de pipeline, des données périmées, du quota API et des erreurs de paiement.
- Mettre en place sauvegarde et procédure de restauration des profils, abonnements et journaux gelés.

### Publication Cloudflare

Le fichier `.assetsignore` excluait déjà plusieurs éléments non destinés au site (sources GitHub, tests, fonctions Netlify, journaux volumineux et fichiers dépassant les limites de taille documentées). Cette branche étend cette liste aux documents, études et sources Python, tout en conservant les JSON nécessaires aux pages. Les règles suivent le format `.gitignore` reconnu par Cloudflare Workers Static Assets. Les archives JSON non exclues restent à auditer individuellement avant tout déplacement.

## 5. Architecture cible minimale

- Frontend statique Cloudflare : pages publiques, analyses du jour et archives compactes.
- Authentification : fournisseur d'identité gérant OTP téléphone et OAuth Google.
- Backend / fonctions serveur : vérification des sessions, droits d'abonnement, webhook de paiement et journal d'audit.
- Base privée : profils, statut d'abonnement, transactions et préférences.
- Stockage objet : journaux historiques et exports volumineux.
- GitHub Actions : calculs et publication des données publiques uniquement ; aucun secret d'utilisateur ou de paiement dans Git.

Le choix du fournisseur ne doit être fait qu'après comparaison du coût SMS au Cameroun, des frais de transaction, de la disponibilité locale, des conditions de conformité et des possibilités de test sandbox.

## 6. Critères de feu vert commercial

Le lancement payant est bloqué tant que tous les points suivants ne sont pas démontrés :

- [ ] inscription téléphone vérifiée de bout en bout ;
- [ ] connexion Google OAuth et récupération de compte testées ;
- [ ] suppression du compte et des données personnelles vérifiée ;
- [ ] isolation des données entre deux utilisateurs testée ;
- [ ] accès premium refusé à un compte non abonné, même en modifiant le navigateur ;
- [ ] paiement sandbox réussi, échec, doublon, annulation et remboursement testés ;
- [ ] webhook authentifié et idempotent ;
- [ ] conditions, confidentialité, tarifs et assistance publiés ;
- [ ] aucun secret dans le dépôt, les bundles frontend ou les fichiers statiques ;
- [ ] bilan réel des pronostics affiché avec dénominateurs et rendement ;
- [ ] test mobile et charge réalisé.

## 7. Décision recommandée

Continuer à faire fonctionner ARCHETYPE Foot en accès public / pilote, sans collecter de données personnelles ni d'argent tant que l'authentification et les paiements ne sont pas réellement opérationnels. Mesurer les utilisateurs actifs, la rétention à 7 et 30 jours, les pages consultées, les erreurs et l'intention de payer. Ne pas lancer de campagne d'acquisition massive avant ces preuves.

Ce document est un audit technique de préparation commerciale, pas un avis juridique ni une certification de sécurité.
