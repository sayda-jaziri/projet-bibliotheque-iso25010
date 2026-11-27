# Synthèse des tests – Bibliothèque (ISO/IEC 25010)

## Objet

Application web de gestion de bibliothèque : catalogue et recherche, prêts et retours, pénalités,
réservations, gestion des rôles, tableau de bord et journal d’audit. La stratégie de vérification combine
tests automatisés, analyses statiques et essais dans un environnement Docker.

## Tests exécutés et sous-tests

| Catégorie | Sous-tests appliqués | Outils / environnement |
|---|---|---|
| **Unitaires** | Règles métier RM1–RM7 : limites de prêts, durée, retards et pénalités, ISBN, disponibilité, réservations ; transitions autorisées et interdites du workflow | pytest, fonctions métier pures |
| **Intégration** | API et base de données ; CRUD ; pages HTML ; rôles et permissions ; authentification ; CSRF ; validation des identifiants ; audit ; erreurs et en-têtes HTTP de sécurité | pytest, FastAPI TestClient, SQLite en mémoire |
| **Contrat API** | Authentification et autorisation ; codes HTTP et erreurs ; validation JSON ; CRUD ; workflow ; recherche et pagination ; contrôles communs de temps de réponse et d’en-têtes | Postman / Newman, PostgreSQL sous Docker |
| **Parcours E2E** | Connexion selon le rôle ; tableau de bord ; recherche ; création et modification de livre ; prêt, retour et clôture ; accès refusé ; réservation ; gestion des utilisateurs et audit | Playwright, Edge et Chrome |
| **Accessibilité** | Vérification automatisée des pages principales, formulaire, catalogue, prêts, réservations et interfaces d’administration | axe-core avec Playwright |
| **Performance** | Charge concurrente, mesure des temps de réponse et erreurs sur les principaux parcours, avec catalogue de 10 000 livres | Locust, 20 utilisateurs, Docker / PostgreSQL |
| **Fiabilité** | Rollback en cas d’échec ; reprise ; requêtes concurrentes ; réponses 500/503 contrôlées ; arrêt et redémarrage réel de PostgreSQL avec contrôle des données | pytest et scénario de panne Docker |
| **Sécurité** | Contrôle d’accès ; CSRF ; force brute ; XSS et injection SQL ; limites d’entrée ; configuration des en-têtes ; vulnérabilités du code et des dépendances ; scan dynamique authentifié et API | pytest, Bandit (SAST), pip-audit (SCA), OWASP ZAP (DAST) |
| **Maintenabilité** | Style et erreurs statiques ; complexité cyclomatique ; indice de maintenabilité ; couverture du code | Ruff, Radon, coverage.py |
| **Portabilité** | Construction d’image sans cache ; démarrage avec volume neuf ; initialisation PostgreSQL ; contrôle de santé et accès HTTP | Docker Compose |

Les tests unitaires utilisent notamment les partitions d’équivalence et les valeurs limites. Les intégrations
vérifient les échanges entre routes, services et persistance ; les tests E2E reproduisent des parcours de bout
en bout dans un navigateur réel.

## Résultats clés et lien avec ISO/IEC 25010

| Caractéristique qualité | Indicateurs observés | Conclusion étayée par les tests |
|---|---|---|
| **Aptitude fonctionnelle** | Suite actuelle de `Branch1` : 46 tests unitaires, 105 tests d’intégration et 6 tests de fiabilité ; Newman : 32 requêtes, 152 assertions sans échec ; 9 parcours E2E réussis par navigateur | Les règles métier, opérations et principaux parcours ont été vérifiés |
| **Efficacité de performance** | 20 utilisateurs ; 1 502 requêtes ; 0 échec ; p95 global 40 ms ; maximum p95 par requête 340 ms ; 10 000 livres | Objectif projet : p95 inférieur à 500 ms atteint |
| **Compatibilité** | 9/9 parcours sur Edge et 9/9 sur Chrome ; API utilisée par Newman, Locust et ZAP | Vérifié sur deux navigateurs et avec plusieurs clients API ; Firefox non exécuté avec succès sur le poste |
| **Facilité d’utilisation** | 10 pages auditées ; 0 violation axe détectée ; parcours des rôles automatisés | Contrôles automatisés favorables ; étude utilisateur SUS non réalisée |
| **Fiabilité** | 6 tests automatisés ; 10/10 vérifications du scénario de panne PostgreSQL réussies | Rollback, réponses de panne et reprise vérifiés |
| **Sécurité** | Bandit : 0 problème ; pip-audit en conteneur : 0 vulnérabilité connue sur 30 paquets ; ZAP : 0 alerte High/Medium confirmée après corrections | Les contrôles réalisés n’ont pas révélé de problème de ces niveaux |
| **Maintenabilité** | Ruff : 0 erreur ; couverture historique 92 % ; complexité moyenne Radon A (1,97), maximum B (9) ; fichiers Radon MI en rang A | Mesures conformes aux seuils retenus dans le projet (couverture ≥ 80 %, complexité ≤ 10) |
| **Portabilité** | Construction Docker sans cache et démarrage sur volume neuf réussis ; application accessible et base initialisée | Reproductibilité démontrée dans un environnement Docker neuf sur le poste de test |

## Lecture des résultats

Les indicateurs apportent des preuves de test pour les caractéristiques ISO/IEC 25010 visées ; ils ne
constituent pas une certification formelle de conformité. La portabilité n’a pas encore été vérifiée sur une
seconde machine physique, Firefox n’a pas pu être validé et les mesures SUS auprès d’utilisateurs restent à faire.
La duplication du code n’a pas été mesurée.

Les chiffres détaillés et leurs journaux de preuve sont disponibles dans [`rapport_final_ISO25010.md`](rapport_final_ISO25010.md),
la [`matrice de traçabilité`](matrice_tracabilite.md) et le dossier [`reports/`](../reports/).

*Les comptes unitaires, d’intégration et de fiabilité correspondent à la suite actuelle de `Branch1`. Les
autres statistiques proviennent des exécutions documentées du 26 novembre 2026. La CI de `Branch1` a passé
157 tests ; 2 contrôles E2E/accessibilité ont été ignorés faute de dépendances Playwright/axe dans cet
environnement CI. Couverture CI mesurée : 92,12 %.*
