<div class="page-titre" markdown="1">

# Rapport final de conformité ISO/IEC 25010

**Application « Bibliothèque »**
Gestion de catalogue, prêts, pénalités, réservations, tableau de bord et journal d'audit

Projet « Développement d'une application logicielle conforme à la norme ISO/IEC 25010 »
Module Qualité et Automatisation des Tests — GLSI 5

Date des exécutions : 26 novembre 2026

</div>

**Sommaire**

1. Introduction · 2. Présentation de l'application · 3. Architecture · 4. Modèle de données ·
5. Rôles et permissions · 6. Fonctionnalités · 7. Règles métier RM1 → RM7 · 8. Workflow des prêts ·
9. Stratégie de test · 10. Résultats des tests (10.1 unitaires · 10.2 intégration · 10.3 API · 10.4 E2E et recette ·
10.5 performance · 10.6 fiabilité · 10.7 SAST · 10.8 SCA · 10.9 DAST · 10.10 compatibilité · 10.11 portabilité ·
10.12 maintenabilité) · 11. Conformité ISO/IEC 25010 · 12. Matrice de traçabilité · 13. Limites ·
14. Corrections effectuées · 15. Conclusion · 16. Annexes

> **Lecture des figures.** Chaque figure est une preuve d'exécution réelle. Sous chaque figure : l'application
> ou le test, l'objectif, l'action réalisée, le résultat obtenu, ce que la capture prouve (avec le chemin du
> journal brut) et la caractéristique ISO/IEC 25010 concernée.


# 1. Introduction

Ce rapport présente l'application **Bibliothèque**, développée dans le cadre du projet « Développement d'une
application logicielle conforme à la norme ISO/IEC 25010 », ainsi que **la preuve, exécutée et traçable**,
de sa conformité aux 8 caractéristiques de qualité de la norme.

**Règle appliquée dans tout le document :** aucun résultat n'est affirmé sans exécution réelle. Chaque
résultat renvoie à une capture d'écran (`reports/screenshots/`) **et** au journal brut complet de la commande
(`reports/logs/`, avec la date, la commande exacte et le code de sortie). Les exécutions en échec qui ont
conduit à une correction sont **conservées** et présentées (sections 10 et 14) : elles font partie de la preuve.

**Méthode de capture.** Les captures « terminal » sont produites par `tools/preuves.py` : l'outil exécute
réellement la commande, enregistre la sortie brute complète dans `reports/logs/<nom>.log`, puis affiche cette
sortie dans un rendu de terminal et en fait une capture (Microsoft Edge piloté par Playwright). Les captures
« navigateur » sont prises par les tests Playwright eux-mêmes, au moment des vérifications.

**Environnement d'exécution des preuves :** Windows 11, Python 3.14.7 (tests locaux), Docker Desktop 29.8.2
(12 CPU), images `python:3.12-slim` et `postgres:16-alpine`, Microsoft Edge 158.0.4370.33,
Google Chrome 158.0.8127.88, OWASP ZAP 2.17.0 (image `zaproxy/zap-stable`).

# 2. Présentation de l'application

Application web de gestion d'une bibliothèque : catalogue (livres, auteurs, exemplaires), prêts avec workflow
à statuts, pénalités de retard, réservations, tableau de bord, recherche paginée et journal d'audit.
Trois profils utilisateurs ont des droits différenciés (section 5).

| Couche | Choix | Justification (2–3 lignes) |
|---|---|---|
| Backend | FastAPI + SQLAlchemy 2 + Pydantic | Écosystème Python vu en cours (pytest, Bandit, pip-audit) ; validation automatique des entrées ; `TestClient` pour l'intégration ; OpenAPI généré. |
| Frontend | Rendu serveur Jinja2 + CSS/JS locaux | Moins de code qu'un SPA, échappement HTML automatique (anti-XSS), compatible avec une CSP stricte `default-src 'self'`. |
| Base de données | PostgreSQL 16 (SQLite en mémoire pour les tests) | Transactions réelles et verrous `SELECT … FOR UPDATE` (fiabilité) ; SQLite rend les tests rapides et isolés. |
| Authentification | JWT dans un cookie `HttpOnly`/`SameSite=Lax` (pages) ou en-tête `Bearer` (API), bcrypt | Standard, sans état ; cookie inaccessible au JavaScript. |
| Conteneurisation | Docker Compose (application + PostgreSQL + volume) | Installation reproductible en une commande (portabilité). |

# 3. Architecture

Architecture **en couches** : la présentation ne contient aucune règle métier, les règles sont isolées dans
des fonctions pures, l'accès aux données passe par SQLAlchemy.

```
 Navigateur ──► routes/pages.py (HTML, Jinja2) ──┐
 Client API ──► routes/auth|catalogue|prets|     │
                utilisateurs|dashboard (JSON) ───┼──► services/prets.py (cas d'utilisation, transactions)
                                                 │        └─► services/regles.py (RM1–RM7, workflow : fonctions pures)
                                                 │    services/audit.py (journal)
 Transverse : security.py (JWT, bcrypt, rôles, anti-CSRF, anti force brute) · main.py (en-têtes, erreurs)
                                                 └──► models.py (SQLAlchemy) ──► PostgreSQL / SQLite
```

| Dossier / fichier | Rôle |
|---|---|
| `app/models.py` | 9 tables : 8 entités + la table d'association N-N `livre_auteur` |
| `app/schemas.py` | Contrats d'entrée/sortie de l'API (Pydantic) |
| `app/services/regles.py` | Règles RM1–RM7 et transitions du workflow, sans base de données |
| `app/services/prets.py` | Emprunt, retour, retards, clôture, paiement, réservations — une transaction par fonction |
| `app/routes/*.py` | API REST (34 opérations documentées sur `/docs`) |
| `app/routes/pages.py` | 27 routes de l'interface web (réutilise les mêmes fonctions métier que l'API) |
| `app/security.py` | Authentification, contrôle d'accès `require_role`, CSRF, limiteur de connexion |
| `app/main.py` | CSP stricte, X-Frame-Options, nosniff, gestion uniforme des erreurs (404/409/429/503/500) |
| `tests/` | `unit`, `integration`, `reliability`, `e2e`, `api` (Newman), `performance` (Locust) |
| `tools/` | Outils de preuve : captures, panne PostgreSQL réelle, ZAP, pip-audit, PDF |

# 4. Modèle de données

| Entité | Attributs principaux | Relations |
|---|---|---|
| `Utilisateur` | email (unique), nom, mot_de_passe_hash, role, actif | 1-N Pret, 1-N Reservation |
| `Auteur` | nom | N-N Livre (table `livre_auteur`) |
| `Livre` | isbn (unique, ISBN-13 valide), titre, categorie, annee | N-N Auteur, 1-N Exemplaire, 1-N Reservation |
| `Exemplaire` | code (unique), disponible | N-1 Livre, 1-N Pret |
| `Pret` | date_emprunt, date_retour_prevue, date_retour, statut | N-1 Utilisateur, N-1 Exemplaire, 1-1 Penalite |
| `Penalite` | montant, payee | 1-1 Pret |
| `Reservation` | date_reservation, statut | N-1 Utilisateur, N-1 Livre |
| `AuditLog` | utilisateur_id, action, entite, entite_id, details, horodatage | N-1 Utilisateur |

Les relations 1-N et N-N exigées par le cahier des charges (§4) sont donc présentes (≥ 4 entités métier liées).

# 5. Rôles et permissions

Le contrôle d'accès est fait **côté serveur** sur chaque route (dépendance `require_role` pour l'API,
fonction `_acces` pour les pages). Un rôle non autorisé reçoit **403**, un visiteur non connecté **401**
(API) ou une redirection vers `/connexion` (pages).

| Action | Admin | Bibliothécaire | Adhérent |
|---|:---:|:---:|:---:|
| Créer des comptes, changer un rôle, désactiver un compte | ✔ | 403 | 403 |
| Consulter le journal d'audit | ✔ | 403 | 403 |
| Créer / modifier / supprimer livres, auteurs, exemplaires | ✔ | ✔ | 403 |
| Créer un prêt, enregistrer un retour, clôturer, encaisser une pénalité | ✔ | ✔ | 403 |
| Tableau de bord | ✔ | ✔ | 403 |
| Consulter le catalogue et les fiches livres | ✔ | ✔ | ✔ |
| Voir ses propres prêts / réservations (jamais ceux des autres) | — | — | ✔ |
| Réserver un livre indisponible, annuler sa réservation | — | — | ✔ |

# 6. Fonctionnalités

| Exigence du cahier des charges (§4) | Réalisation |
|---|---|
| Authentification + ≥ 3 rôles | Connexion/déconnexion (pages et API), 3 rôles, blocage après 5 échecs (429) |
| ≥ 4 entités liées, CRUD complet | Livre, Auteur, Exemplaire, Utilisateur (CRUD API + pages), Prêt, Pénalité, Réservation |
| Workflow à statuts | Prêt : EN_COURS → EN_RETARD → RENDU → CLOTURE (section 8) |
| Tableau de bord | 6 indicateurs + top 5 ; filtres par période et catégorie (`/api/dashboard?debut&fin&categorie`) |
| Recherche / filtrage à fort volume | Titre/ISBN, catégorie, auteur, disponibilité, pagination (10 000 livres en base de test) |
| Journal d'audit | 21 types d'actions tracées (connexion, échec, blocage, CRUD, prêts, rôles…) ; page admin filtrable |
| ≥ 5 règles métier | 7 règles RM1–RM7 + règles de workflow WF1–WF4 (section 7) |

# 7. Règles métier RM1 → RM7

| ID | Règle | Implémentation | Code d'erreur |
|---|---|---|---|
| RM1 | Au plus **3 prêts** en cours (EN_COURS ou EN_RETARD) par adhérent | `regles.verifier_emprunt` | 409 `RM1` |
| RM2 | Durée de prêt **14 jours** ; au-delà, passage EN_RETARD | `regles.date_retour_prevue`, `prets.marquer_retards` | — |
| RM3 | Pénalité **0,5 DT par jour** de retard, plafonnée à **20 DT** | `regles.calculer_penalite` | — |
| RM4 | Aucun emprunt tant qu'une pénalité est impayée | `regles.verifier_emprunt` | 409 `RM4` |
| RM5 | Un exemplaire n'est prêté qu'à **une** personne à la fois (verrou `FOR UPDATE`) | `regles.verifier_emprunt`, `prets.emprunter` | 409 `RM5` |
| RM6 | ISBN-13 **valide** (clé de contrôle) et **unique** ; email et code d'exemplaire uniques | `regles.isbn13_valide`, routes | 409 `RM6` |
| RM7 | Réservation possible **seulement si aucun exemplaire n'est disponible** ; une seule réservation en attente par livre et par adhérent | `regles.verifier_reservation`, `prets.reserver` | 409 `RM7` |

# 8. Workflow des prêts

```
            emprunt (RM1, RM4, RM5)
                  │
                  ▼
            ┌──────────┐  date prévue dépassée (RM2)  ┌───────────┐
            │ EN_COURS │ ───────────────────────────► │ EN_RETARD │
            └──────────┘                              └───────────┘
                  │ retour                                  │ retour (pénalité RM3)
                  ▼                                         ▼
            ┌─────────────────────────────────────────────────┐
            │                      RENDU                      │
            └─────────────────────────────────────────────────┘
                  │ clôture (refusée si pénalité impayée : WF2)
                  ▼
            ┌──────────┐
            │ CLOTURE  │   (état final)
            └──────────┘
```

Toute autre transition est refusée avec **409 `WF1`** (ex. EN_COURS → CLOTURE, RENDU → RENDU).
Chaque transition est une transaction unique et produit une ligne d'audit.

# 9. Stratégie de test

La stratégie suit la **pyramide des tests** (beaucoup de tests unitaires rapides, moins de tests E2E) et
associe chaque couche à une caractéristique ISO 25010. Les techniques de conception ISTQB du cours sont
appliquées dans les tests unitaires : **partitions d'équivalence** et **analyse des valeurs limites**
(ex. RM1 : 2, 3, 4 prêts ; RM3 : 39, 40, 41 jours). L'oracle vient toujours de la spécification (RM1–RM7).

| Couche | Outil | Environnement | Caractéristiques ISO 25010 |
|---|---|---|---|
| Unitaires | pytest | Fonctions pures | Aptitude fonctionnelle, Maintenabilité |
| Intégration (API + BDD, pages) | pytest + TestClient | SQLite en mémoire | Aptitude fonctionnelle, Sécurité |
| API (contrat HTTP) | Postman / Newman | Docker + PostgreSQL | Aptitude fonctionnelle, Compatibilité |
| E2E | Playwright | Docker, Edge et Chrome réels | Aptitude fonctionnelle, Facilité d'utilisation, Compatibilité |
| Accessibilité | axe-core (Playwright) | Docker, Edge | Facilité d'utilisation |
| Performance | Locust | Docker + PostgreSQL, 10 000 livres | Efficacité de performance |
| Fiabilité | pytest + panne Docker réelle | SQLite / Docker | Fiabilité |
| SAST | Bandit | Code source | Sécurité |
| SCA | pip-audit | Conteneur Linux | Sécurité |
| DAST | OWASP ZAP (baseline, full actif authentifié, API) | Docker | Sécurité |
| Qualité | Ruff, radon, coverage.py | Code source | Maintenabilité |
| Portabilité | Docker Compose depuis zéro (`--no-cache`, volume vide) | Docker | Portabilité |

**Environnement Docker de test « propre ».** Les tests système (API, E2E, performance, fiabilité, DAST) sont
exécutés sur un projet Compose séparé (`-p biblio-propre`, port 8001, volume neuf, 10 000 livres), construit
depuis zéro. L'environnement de démonstration (port 8000) n'est pas modifié.


# 10. Résultats des tests

Synthèse des exécutions **finales** (code et image Docker définitifs, 26/11/2026). Toutes les valeurs ci-dessous
sont lues dans les journaux bruts de `reports/logs/` ; les captures en sont la représentation.

| Couche | Outil | Exécuté | Résultat final |
|---|---|:---:|---|
| Unitaires | pytest | oui | **43 / 43 réussis** |
| Intégration | pytest + TestClient | oui | **104 / 104 réussis** |
| Fiabilité (code) | pytest | oui | **6 / 6 réussis** |
| Total pytest + couverture | pytest-cov | oui | **153 réussis, 0 échec** (19 tests E2E ignorés car lancés séparément) – couverture **92 %** |
| API | Newman | oui | **32 requêtes, 152 assertions, 0 échec** |
| E2E | Playwright | oui | **Edge 9/9, Chrome 9/9** ; Firefox : non exécutable sur ce poste |
| Accessibilité | axe-core | oui | **10 pages, 0 violation** (toutes gravités) |
| Performance | Locust | oui | 20 utilisateurs, 1 502 requêtes, **0 échec, p95 = 40 ms** |
| Fiabilité (réelle) | panne PostgreSQL Docker | oui | **10 / 10 vérifications réussies** |
| SAST | Bandit | oui | **0 problème** (1 553 lignes) |
| SCA | pip-audit | oui (conteneur) | **0 vulnérabilité connue** (30 paquets de l'image) ; sur le poste : erreur SSL |
| DAST | OWASP ZAP | oui | **0 alerte High/Medium confirmée** après corrections (détail 10.9) |
| Maintenabilité | Ruff, radon | oui | Ruff 0 erreur ; complexité moyenne **A (1,97)** |
| Portabilité | Docker Compose | oui | Construction depuis zéro + démarrage sur volume vide : **réussis** |

## 10.1 Tests unitaires

Les règles métier sont testées sans base de données avec les techniques du cours : partitions d'équivalence
et **valeurs limites** (RM1 : 0, 2, 3, 4 prêts ; RM2 : 14, 15, 16 janvier ; RM3 : 0, 1, 39, 40, 41, 365 jours ;
RM6 : ISBN valide, clé fausse, 12 chiffres, lettres, vide) ; toutes les transitions du workflow autorisées
et 5 transitions interdites.

**Figure 1 — Tests unitaires des règles métier (pytest)**

![Figure 1](../reports/screenshots/01_fonctionnel/02_pytest_unitaires.png)

- **Application / test :** `tests/unit/test_regles.py` – fonctions pures de `app/services/regles.py`.
- **Objectif :** vérifier chaque règle RM1–RM7 et le workflow WF1 de façon isolée, aux valeurs limites.
- **Action réalisée :** `pytest tests/unit -v`.
- **Résultat obtenu :** **43 tests réussis, 0 échec**, en 0,58 s.
- **Preuve :** la capture montre la liste des cas paramétrés (ex. `test_RM3_penalite_et_plafond[40-20.0]`,
  `test_WF1_transitions_interdites[EN_COURS-CLOTURE]`) tous `PASSED`. Journal : `reports/logs/01_fonctionnel/02_pytest_unitaires.log`.
- **ISO/IEC 25010 :** Aptitude fonctionnelle (exactitude), Maintenabilité (testabilité).

## 10.2 Tests d'intégration

L'API et les pages HTML sont testées avec la vraie base (SQLite en mémoire recréée à chaque test) :
CRUD, workflow complet, règles RM1–RM7 au niveau HTTP, rôles (401/403), audit, CSRF, anti force brute,
identifiants hors limites, en-têtes de sécurité (reprise automatisée des tests D01–D07 du TP3).

**Figure 2 — Tests d'intégration API + base + pages**

![Figure 2](../reports/screenshots/01_fonctionnel/03_pytest_integration.png)

- **Application / test :** `tests/integration/` (7 fichiers) avec `TestClient` FastAPI.
- **Objectif :** vérifier les interactions routes ↔ services ↔ base et les parcours de l'interface web.
- **Action réalisée :** `pytest tests/integration -v`.
- **Résultat obtenu :** **104 tests réussis, 0 échec**.
- **Preuve :** la fin de la liste (tests `test_securite_http.py` D01–D07) et le résumé `104 passed`.
  Journal : `reports/logs/01_fonctionnel/03_pytest_integration.log`.
- **ISO/IEC 25010 :** Aptitude fonctionnelle (complétude, exactitude), Sécurité.

**Figure 3 — Exécution complète pytest avec mesure de couverture**

![Figure 3](../reports/screenshots/01_fonctionnel/01_pytest_complet.png)

- **Application / test :** toute la suite pytest (unitaires + intégration + fiabilité) avec `pytest-cov`.
- **Objectif :** obtenir le résultat global et la couverture de code (lignes + branches).
- **Action réalisée :** `pytest -v --cov=app --cov-branch --cov-report=html:reports/coverage --html=reports/pytest.html`.
- **Résultat obtenu :** **153 réussis, 0 échec, 19 ignorés** ; couverture **92 %** (1 130 instructions,
  66 non couvertes ; 202 branches). Les 19 tests ignorés sont les tests E2E/accessibilité, qui exigent
  l'application lancée et sont exécutés séparément (10.4).
- **Preuve :** tableau de couverture par fichier et ligne finale `153 passed, 19 skipped`.
  Journal : `reports/logs/01_fonctionnel/01_pytest_complet.log` ; rapports `reports/pytest.html`, `reports/coverage/`.
- **ISO/IEC 25010 :** Aptitude fonctionnelle, Maintenabilité (testabilité).

**Figure 4 — Rapport HTML pytest**

![Figure 4](../reports/screenshots/01_fonctionnel/07_pytest_rapport_html.png)

- **Application / test :** rapport `reports/pytest.html` produit par `pytest-html` lors de l'exécution de la figure 3.
- **Objectif :** conserver un rapport consultable, test par test.
- **Résultat obtenu :** 153 passed, 0 failed, 19 skipped.
- **Preuve :** en-tête du rapport avec les compteurs et l'environnement.
- **ISO/IEC 25010 :** Aptitude fonctionnelle.

## 10.3 Tests API (Newman)

La collection `tests/api/bibliotheque.postman_collection.json` (32 requêtes) vérifie codes HTTP,
authentification, autorisation, validation (422), erreurs (404/409), structure JSON, CRUD, workflow,
pagination et recherche. **Trois tests globaux sont appliqués à chaque réponse** : temps < 500 ms,
en-têtes de sécurité présents, absence d'en-tête `Server`.

**Figure 5 — Exécution Newman contre l'application Docker**

![Figure 5](../reports/screenshots/01_fonctionnel/04b_newman_api.png)

- **Application / test :** collection Postman exécutée par Newman sur l'environnement Docker (PostgreSQL).
- **Objectif :** valider le contrat HTTP de l'API de bout en bout.
- **Action réalisée :** `newman run tests/api/bibliotheque.postman_collection.json -e tests/api/local.postman_environment.json --env-var base_url=http://127.0.0.1:8001 -r cli,htmlextra,junit`.
- **Résultat obtenu :** **32 requêtes, 152 assertions, 0 échec** ; temps moyen 45 ms (max 219 ms).
- **Preuve :** tableau récapitulatif Newman (`assertions 152 / failed 0`).
  Journal : `reports/logs/01_fonctionnel/04b_newman_api.log` ; rapport `reports/api/newman.html`.
- **ISO/IEC 25010 :** Aptitude fonctionnelle, Compatibilité (interopérabilité via contrat HTTP/JSON), Sécurité.

**Figure 6 — Rapport HTML Newman**

![Figure 6](../reports/screenshots/01_fonctionnel/06_newman_rapport_html.png)

- **Application / test :** rapport `newman-reporter-htmlextra` de l'exécution de la figure 5.
- **Résultat obtenu :** 1 itération, 152 assertions, 0 test en échec, 0 ignoré.
- **Preuve :** tableau de bord Newman. **ISO/IEC 25010 :** Aptitude fonctionnelle.

## 10.4 Tests E2E (Playwright) et recette des parcours utilisateurs

Neuf scénarios (S0–S9) pilotent un **vrai navigateur** sur l'application Docker. Chaque scénario vérifie
le résultat attendu (assertions `expect`) et prend une capture au moment de la vérification.

| Scénario | Parcours | Résultat attendu | Edge | Chrome |
|---|---|---|:---:|:---:|
| S0 | Navigateur réellement piloté (User-Agent) | Edge : `Edg/` ; Chrome : sans `Edg/` | réussi | réussi |
| S1 | Bibliothécaire : connexion → tableau de bord | redirection, 6 indicateurs, top 5 | réussi | réussi |
| S2 | Recherche « Livre 12 » + page suivante | résultats filtrés, `page=2` | réussi | réussi |
| S3 | Créer puis modifier un livre (nouvel auteur) | « Livre créé. » puis « Livre modifié. » | réussi | réussi |
| S4–S5 | Ajouter un exemplaire, prêter, retour, clôture | EN_COURS → RENDU → CLOTURE | réussi | réussi |
| S6 | Adhérent → tableau de bord / audit | **403** « Accès refusé », lien masqué | réussi | réussi |
| S7 | Mauvais mot de passe | message « Echec de connexion » | réussi | réussi |
| S8 | Admin crée un emprunteur, prêt du seul exemplaire, adhérent réserve | réservation EN_ATTENTE (RM7) | réussi | réussi |
| S9 | Admin : créer un compte → journal d'audit filtré | ligne UTILISATEUR_CREE | réussi | réussi |

**Figure 7 — Exécution des scénarios E2E dans Microsoft Edge**

![Figure 7](../reports/screenshots/01_fonctionnel/05_e2e_playwright_edge.png)

- **Application / test :** `tests/e2e/test_parcours.py`, Playwright + Microsoft Edge 158.0.4370.33.
- **Objectif :** valider les parcours réels des trois rôles dans l'interface.
- **Action réalisée :** `pytest tests/e2e/test_parcours.py -m e2e --browser-channel msedge -v -s`.
- **Résultat obtenu :** **9 / 9 réussis** en 40 s (dont 0,9 s d'attente avant chaque capture pour la lisibilité).
- **Preuve :** la capture montre la version d'Edge et le User-Agent contenant `Edg/158`, puis les 9 tests `PASSED`.
  (Le suffixe `[chromium]` est le nom du moteur, pas du navigateur.) Journal : `reports/logs/01_fonctionnel/05_e2e_playwright_edge.log`.
- **ISO/IEC 25010 :** Aptitude fonctionnelle, Facilité d'utilisation.

**Figure 8 — S1 : tableau de bord du bibliothécaire (Edge)**

![Figure 8](../reports/screenshots/01_fonctionnel/e2e_msedge_S1_tableau_de_bord.png)

- **Application / test :** scénario S1 – connexion `biblio@biblio.tn` puis redirection automatique.
- **Objectif :** vérifier l'authentification, la redirection selon le rôle et le tableau de bord.
- **Résultat obtenu :** réussi – 6 indicateurs (livres, adhérents, prêts en cours, en retard, taux de retard,
  pénalités impayées) et le top 5 des livres empruntés.
- **Preuve :** la capture prise par le test après les assertions montre le tableau de bord avec les valeurs
  réelles de la base de test : 10 000 livres, 20 adhérents, 17 prêts en cours, 7 en retard (taux 29,2 %), 0,0 DT impayé.
- **ISO/IEC 25010 :** Aptitude fonctionnelle (exigence « tableau de bord »), Facilité d'utilisation.

**Figure 9 — S2 : recherche dans le catalogue de 10 000 livres (Edge)**

![Figure 9](../reports/screenshots/01_fonctionnel/e2e_msedge_S2_recherche.png)

- **Application / test :** scénario S2 – saisie « Livre 12 » dans le champ « Rechercher un titre ou un ISBN ».
- **Objectif :** vérifier la recherche/filtrage sur l'entité à fort volume et la pagination.
- **Résultat obtenu :** réussi – « Résultats pour : Livre 12 (111) » et les fiches correspondantes s'affichent ;
  le lien « Suivant → » mène à `page=2`.
- **Preuve :** la capture montre les livres 3D filtrés et le nombre de résultats.
- **ISO/IEC 25010 :** Aptitude fonctionnelle, Facilité d'utilisation.

**Figure 10 — S3 : livre créé puis modifié depuis l'interface (Edge)**

![Figure 10](../reports/screenshots/01_fonctionnel/e2e_msedge_S3b_livre_modifie.png)

- **Application / test :** scénario S3 – formulaire « Nouveau livre » (ISBN calculé valide, nouvel auteur) puis « Modifier ».
- **Objectif :** vérifier le CRUD de l'entité Livre et la relation N-N avec Auteur depuis l'interface.
- **Résultat obtenu :** réussi – messages « Livre créé. » puis « Livre modifié. » ; titre « (2e édition) » affiché.
- **Preuve :** fiche du livre avec le message de confirmation, l'auteur « Équipe Qualité » et l'ISBN.
- **ISO/IEC 25010 :** Aptitude fonctionnelle (CRUD).

**Figure 11 — S4 : prêt créé depuis la fiche livre (Edge)**

![Figure 11](../reports/screenshots/01_fonctionnel/e2e_msedge_S4_pret_cree.png)

- **Application / test :** scénario S4 – ajout d'un exemplaire, puis « Prêter » à l'adhérent 20.
- **Objectif :** vérifier la création d'un prêt (RM1, RM4, RM5 contrôlées côté serveur).
- **Résultat obtenu :** réussi – « Prêt enregistré. », ligne du prêt au statut **EN_COURS**, retour prévu à J+14 (RM2).
- **Preuve :** liste des prêts avec la ligne du nouvel exemplaire. **ISO/IEC 25010 :** Aptitude fonctionnelle.

**Figure 12 — S5 : workflow complet du prêt jusqu'à la clôture (Edge)**

![Figure 12](../reports/screenshots/01_fonctionnel/e2e_msedge_S5_workflow_cloture.png)

- **Application / test :** scénario S5 – bouton « Retour » puis « Clôturer » sur le prêt créé en S4.
- **Objectif :** vérifier les transitions EN_COURS → RENDU → CLOTURE dans l'interface.
- **Résultat obtenu :** réussi – « Prêt clôturé. », statut **CLOTURE**, plus aucune action proposée sur la ligne.
- **Preuve :** la capture montre le message et la ligne « Livre du workflow » au statut CLOTURE.
- **ISO/IEC 25010 :** Aptitude fonctionnelle (workflow à statuts).

**Figure 13 — S6 : accès refusé à un adhérent (Edge)**

![Figure 13](../reports/screenshots/01_fonctionnel/e2e_msedge_S6_acces_refuse.png)

- **Application / test :** scénario S6 – adhérent connecté qui ouvre `/tableau-de-bord` puis `/admin/audit`.
- **Objectif :** vérifier le contrôle d'accès par rôle côté serveur.
- **Résultat obtenu :** réussi – réponses HTTP **403**, page « Accès refusé », lien « Tableau de bord » absent du menu.
- **Preuve :** page d'erreur affichée pour l'utilisateur « Adhérent 1 ». **ISO/IEC 25010 :** Sécurité (confidentialité).

**Figure 14 — S8 : réservation d'un livre indisponible (Edge)**

![Figure 14](../reports/screenshots/01_fonctionnel/e2e_msedge_S8_reservation.png)

- **Application / test :** scénario S8 – trois contextes de navigation (admin, bibliothécaire, adhérent).
- **Objectif :** vérifier RM7 (réservation seulement si aucun exemplaire disponible) dans un parcours multi-rôles.
- **Résultat obtenu :** réussi – « Réservation enregistrée. », statut **EN_ATTENTE**.
- **Preuve :** page « Mes réservations » de l'adhérent. **ISO/IEC 25010 :** Aptitude fonctionnelle.

**Figure 15 — S9 : création de compte puis journal d'audit filtré (Edge)**

![Figure 15](../reports/screenshots/01_fonctionnel/e2e_msedge_S9b_audit.png)

- **Application / test :** scénario S9 – administrateur.
- **Objectif :** vérifier la gestion des utilisateurs et la traçabilité (qui a fait quoi, quand).
- **Résultat obtenu :** réussi – la première ligne filtrée est `UTILISATEUR_CREE` avec l'auteur et l'horodatage.
- **Preuve :** page « Journal d'audit » filtrée. **ISO/IEC 25010 :** Sécurité (traçabilité / non-répudiation).

### Facilité d'utilisation : recette des parcours et accessibilité

La recette des parcours représentatifs des trois rôles est **automatisée** (tableau ci-dessus, figures 8 à 15) :

| Rôle | Parcours | Attendu | Obtenu | Preuve |
|---|---|---|---|---|
| Bibliothécaire | connexion → tableau de bord → recherche → prêt → retour → clôture | chaque étape confirmée par un message | conforme | Fig. 8, 9, 11, 12 |
| Adhérent | connexion → consultation → réservation ; accès interdit refusé | réservation EN_ATTENTE ; 403 | conforme | Fig. 13, 14 |
| Admin | connexion → gestion utilisateur → audit | compte créé, ligne d'audit | conforme | Fig. 15 |

Ergonomie vérifiée : messages de confirmation (`role="status"`) et d'erreur (`role="alert"`) explicites,
redirection selon le rôle, menu adapté au rôle, focus clavier visible, mouvement réduit respecté
(`prefers-reduced-motion`). **Non réalisé :** questionnaire SUS avec de vrais utilisateurs (section 13).

**Figure 16 — Audit d'accessibilité axe-core sur 10 pages**

![Figure 16](../reports/screenshots/04_utilisabilite/02_axe_resume.png)

- **Application / test :** `tests/e2e/test_accessibilite.py` – moteur axe-core (règles WCAG 2.x A/AA) injecté
  dans Edge sur 10 pages (accueil, connexion, tableau de bord, catalogue, fiche, formulaire, prêts,
  réservations, utilisateurs, audit).
- **Objectif :** vérifier l'accessibilité de base (critère : 0 violation sérieuse/critique).
- **Action réalisée :** `pytest tests/e2e/test_accessibilite.py -m e2e --browser-channel msedge` puis `python tools/resume_axe.py`.
- **Résultat obtenu :** **10 / 10 pages réussies, 0 violation** de toute gravité (après correction, cf. 14).
- **Preuve :** tableau par page et par gravité, total 0 ; rapports JSON dans `reports/accessibilite/`.
  Journaux : `reports/logs/04_utilisabilite/01b_axe_apres_correction.log`, `02_axe_resume.log`.
- **ISO/IEC 25010 :** Facilité d'utilisation (accessibilité).

**Figure 17 — Message d'erreur de connexion (S7)**

![Figure 17](../reports/screenshots/01_fonctionnel/e2e_msedge_S7_echec_connexion.png)

- **Application / test :** scénario S7 – identifiants invalides.
- **Objectif :** vérifier un retour d'erreur clair et neutre (pas d'indication que l'email existe).
- **Résultat obtenu :** réussi – alerte « Echec de connexion » (lue par les lecteurs d'écran : `role="alert"`).
- **Preuve :** formulaire avec le message d'erreur. **ISO/IEC 25010 :** Facilité d'utilisation (protection contre les erreurs), Sécurité.

## 10.5 Tests de performance (Locust)

**Exigence :** temps de réponse < 500 ms (p95) avec **20 utilisateurs simultanés**.
**Conditions :** application Docker (2 processus uvicorn) + PostgreSQL 16, **10 000 livres / 20 165 exemplaires**,
20 utilisateurs (16 adhérents, 4 bibliothécaires), montée 5/s, durée 2 min, client `127.0.0.1`.

| Requête | Nb | Échecs | Médiane | p95 | p99 | Max |
|---|---:|---:|---:|---:|---:|---:|
| GET /api/livres?q=[mot] (recherche) | 755 | 0 | 23 ms | 35 ms | 61 ms | 200 ms |
| GET /catalogue?q=[mot] (page HTML) | 335 | 0 | 24 ms | 35 ms | 54 ms | 85 ms |
| GET /api/prets (adhérent) | 154 | 0 | 15 ms | 23 ms | 38 ms | 39 ms |
| GET /api/dashboard | 106 | 0 | 24 ms | 40 ms | 50 ms | 62 ms |
| GET /api/livres?disponible=true | 76 | 0 | 26 ms | 44 ms | 240 ms | 240 ms |
| POST /api/prets (création) | 30 | 0 | 26 ms | 37 ms | 41 ms | 41 ms |
| GET /api/prets?statut=EN_COURS | 26 | 0 | 33 ms | 59 ms | 92 ms | 92 ms |
| POST /api/auth/login (bcrypt) | 20 | 0 | 250 ms | 340 ms | 340 ms | 340 ms |
| **Agrégé** | **1 502** | **0 (0 %)** | **23 ms** | **40 ms** | 230 ms | 340 ms |

Débit : **12,54 requêtes/s** (charge définie par les temps d'attente des utilisateurs simulés, 1 à 3 s).
**Conclusion : exigence respectée** – p95 global 40 ms et p95 de **chaque** requête < 500 ms, aucun échec.
Les refus métier (409) de `POST /api/prets` sont comptés comme succès, car c'est le comportement attendu.

**Figure 18 — Résultat Locust, 20 utilisateurs, 2 minutes**

![Figure 18](../reports/screenshots/02_performance/01b_locust_20_utilisateurs.png)

- **Application / test :** `tests/performance/locustfile.py` contre l'application Docker.
- **Objectif :** mesurer temps de réponse, débit et taux d'erreur sous la charge du cahier des charges.
- **Action réalisée :** `locust -f tests/performance/locustfile.py --host http://127.0.0.1:8001 -u 20 -r 5 -t 2m --headless --html reports/performance/locust.html`.
- **Résultat obtenu :** 1 502 requêtes, **0 échec**, médiane 23 ms, **p95 40 ms**, 12,54 req/s.
- **Preuve :** tableaux « statistics » et « percentiles » de Locust. Journal : `reports/logs/02_performance/01b_locust_20_utilisateurs.log`.
- **ISO/IEC 25010 :** Efficacité de performance (comportement temporel, capacité).

**Figure 19 — Rapport HTML Locust (graphiques)**

![Figure 19](../reports/screenshots/02_performance/04_locust_rapport_html.png)

- **Application / test :** rapport `reports/performance/locust.html` de la même exécution.
- **Résultat obtenu :** débit stable autour de 12,5 req/s, aucune erreur, 20 utilisateurs maintenus, p95 sous
  50 ms après la phase de connexion initiale.
- **Preuve :** graphiques « Total Requests per Second », « Response Times » et « Number of Users ».
- **ISO/IEC 25010 :** Efficacité de performance.

**Figure 20 — Mesure isolée du login (bcrypt)**

![Figure 20](../reports/screenshots/02_performance/02b_diagnostic_login_127001.png)

- **Application / test :** `tools/mesure_login.py` – logins séquentiels, puis 5 et 20 simultanés.
- **Objectif :** caractériser l'opération la plus coûteuse (hachage bcrypt, volontairement lent pour la sécurité).
- **Résultat obtenu :** séquentiel médiane 225 ms ; 5 simultanés 246 ms ; **20 simultanés : médiane 460 ms, max 545 ms**.
- **Preuve :** mesures affichées par l'outil. **Interprétation :** 20 connexions *strictement simultanées*
  dépassent légèrement 500 ms au maximum (charge CPU de bcrypt) ; ce cas extrême n'arrive pas en usage réel
  (Locust : p95 login = 340 ms). Compromis sécurité/performance assumé (section 13).
- **ISO/IEC 25010 :** Efficacité de performance, Sécurité.

## 10.6 Tests de fiabilité

**Figure 21 — Tests de fiabilité automatisés (rollback, reprise, panne)**

![Figure 21](../reports/screenshots/05_fiabilite/01_pytest_fiabilite.png)

- **Application / test :** `tests/reliability/test_transactions.py`.
- **Objectif :** démontrer qu'une panne au milieu d'une opération ne laisse aucune donnée incohérente.
- **Action réalisée :** `pytest tests/reliability -v`. Scénarios : (1) panne simulée pendant l'écriture du
  journal d'audit **au milieu** d'un emprunt → rollback complet (aucun prêt, exemplaire toujours disponible,
  aucune ligne d'audit) ; (2) reprise : l'opération rejouée réussit ; (3) erreur inattendue → 500 neutre ;
  (4) base injoignable → **503** + `Retry-After` ; (5) 5 rejeux du même emprunt → un seul prêt ;
  (6) entrées invalides / JSON cassé → 404/422, jamais 500.
- **Résultat obtenu :** **6 / 6 réussis**.
- **Preuve :** les 6 tests `PASSED`. Journal : `reports/logs/05_fiabilite/01_pytest_fiabilite.log`.
- **ISO/IEC 25010 :** Fiabilité (tolérance aux pannes, récupérabilité), Aptitude fonctionnelle (exactitude).

**Figure 22 — Panne RÉELLE de PostgreSQL dans Docker, puis reprise**

![Figure 22](../reports/screenshots/05_fiabilite/02_panne_reelle_postgresql.png)

- **Application / test :** `tools/fiabilite_docker.py` sur l'environnement Docker.
- **Objectif :** vérifier en conditions réelles le comportement en cas de panne de la base et la persistance.
- **Action réalisée :** création d'un livre témoin → `docker compose stop db` → appels API → `docker compose start db`
  → `docker compose restart app`.
- **Résultat obtenu :** **RÉUSSI (10/10 vérifications)** : base arrêtée → l'API répond **503** « Service
  temporairement indisponible », sans trace technique, avec `Retry-After` ; le processus applicatif reste vivant ;
  à la reprise, reconnexion automatique (pool `pre_ping`) et **donnée témoin conservée** ; après redémarrage
  de l'application, disponible en 3 s avec les données intactes.
- **Preuve :** chaque étape `[PASS]` et `RÉSULTAT GLOBAL : RÉUSSI`. Journal : `reports/logs/05_fiabilite/02_panne_reelle_postgresql.log`.
- **ISO/IEC 25010 :** Fiabilité (tolérance aux pannes, récupérabilité, disponibilité).

## 10.7 Tests SAST (Bandit)

**Figure 23 — Analyse statique de sécurité Bandit**

![Figure 23](../reports/screenshots/06_securite/01_bandit.png)

- **Application / test :** Bandit sur `app/` (configuration `pyproject.toml`).
- **Objectif :** détecter les vulnérabilités et anti-patterns dans le code source (comme au TP2).
- **Action réalisée :** `bandit -r app -c pyproject.toml`.
- **Résultat obtenu :** **No issues identified** – 0 Low, 0 Medium, 0 High sur 1 553 lignes ; aucune
  exclusion `#nosec` dans `app/`.
- **Preuve :** résumé Bandit. Journal : `reports/logs/06_securite/01_bandit.log`.
- **ISO/IEC 25010 :** Sécurité, Maintenabilité.

## 10.8 Tests SCA (pip-audit)

**Figure 24 — pip-audit sur le poste Windows : erreur SSL (résultat non disponible)**

![Figure 24](../reports/screenshots/06_securite/02_pip_audit_hote.png)

- **Application / test :** `pip-audit -r requirements.txt` sur le poste Windows.
- **Objectif :** détecter les CVE connues des dépendances.
- **Résultat obtenu :** **non disponible sur ce poste** – `SSLError: CERTIFICATE_VERIFY_FAILED (unable to get
  local issuer certificate)` en interrogeant pypi.org. Le certificat d'un intermédiaire réseau du poste n'est pas
  reconnu par la bibliothèque `requests` utilisée par pip-audit.
- **Preuve :** trace complète conservée. Journal : `reports/logs/06_securite/02_pip_audit_hote.log`.
- **Méthode alternative appliquée :** exécution de pip-audit dans un conteneur Linux (figures 25 et 26).

**Figure 25 — pip-audit dans un conteneur Linux (requirements.txt)**

![Figure 25](../reports/screenshots/06_securite/03_pip_audit_docker_requirements.png)

- **Application / test :** `tools/pip_audit_docker.sh` dans `python:3.12-slim` (base PyPI Advisory / OSV).
- **Action réalisée :** `docker run --rm -v "%CD%:/src:ro" python:3.12-slim sh /src/tools/pip_audit_docker.sh`.
- **Résultat obtenu :** **No known vulnerabilities found** pour les 9 dépendances déclarées (versions résolues au moment de l'analyse).
- **Preuve :** sortie de pip-audit. Journal : `reports/logs/06_securite/03_pip_audit_docker_requirements.log`.
- **ISO/IEC 25010 :** Sécurité.

**Figure 26 — pip-audit sur les versions EXACTES de l'image Docker livrée**

![Figure 26](../reports/screenshots/06_securite/04_pip_audit_image_exacte.png)

- **Application / test :** `pip freeze` de l'image de l'application (30 paquets, dépendances transitives incluses)
  → `reports/securite/requirements-image.txt`, puis pip-audit sur ce fichier.
- **Objectif :** auditer exactement ce qui est déployé (et pas seulement les contraintes `>=`).
- **Résultat obtenu :** **No known vulnerabilities found** (30 paquets). L'image finale reconstruite contient
  exactement les mêmes 30 versions (comparaison `pip freeze` : identique).
- **Preuve :** liste des 30 paquets épinglés et verdict. Journal : `reports/logs/06_securite/04_pip_audit_image_exacte.log`.
- **ISO/IEC 25010 :** Sécurité.

## 10.9 Tests DAST (OWASP ZAP)

ZAP 2.17.0 (conteneur `zaproxy/zap-stable`) est lancé **dans le réseau Docker** de l'application et cible
`http://app:8000`. Trois types de scan, chacun **avant** puis **après** corrections (démarche du TP3) :

| Scan | Avant | Après |
|---|---|---|
| Baseline (spider + passif, non authentifié) | 0 FAIL – 6 WARN dont **4 Medium** (CSRF, CSP/SRI de `/docs`) | 0 FAIL – 4 WARN : **0 Medium/High** (1 Low faux positif + 3 Informational) |
| Full (spider + **actif**, authentifié admin, 20 min max) | 0 FAIL – 3 WARN dont **erreur 500 réelle** (`POST /prets`) | 741 URL, 112 PASS, 0 FAIL – 2 WARN : **plus d'erreur 500** (2 faux positifs : Path Traversal confiance faible, Timestamp Low) |
| API (34 opérations OpenAPI, authentifié admin) | 0 FAIL – 3 WARN dont **erreurs 500 réelles** (identifiants hors limites) | 0 FAIL – 2 WARN : **plus aucune erreur 500** (2 Low faux positifs) |

**Analyse finale des alertes restantes (aucune n'est un vrai problème) :**

| Alerte (risque) | Où | Vrai / Faux | Justification |
|---|---|:---:|---|
| Path Traversal (High, **confiance faible**) | `?statut=prets`, `POST …/exemplaires` code=`exemplaires` | **F** | Aucune preuve dans la réponse ; l'application n'ouvre jamais de fichier ; `statut` est comparé à une liste fermée, le code d'exemplaire est stocké comme texte (liste blanche `[A-Za-z0-9_-]`). Tests : `test_ZAP_statut_inconnu_sans_acces_fichier`, `test_ZAP_code_exemplaire_refuse_caracteres_dangereux`. |
| Timestamp Disclosure (Low) | `swagger-ui-bundle.js`, pages livres, `/api/auteurs` | **F** | Constantes numériques du code minifié de Swagger UI, et **données créées par les outils de test eux-mêmes** (auteurs nommés `<horodatage>` par ZAP, `Auteur Newman <timestamp>`). |
| Unexpected Content-Type (Low) | `GET /` | **F** | `/` est la page d'accueil HTML, hors de l'API JSON scannée. |
| User Controllable HTML Element Attribute (Info) | `?statut=`, `?action=` | **F** | La valeur sert uniquement à présélectionner une option d'une liste fermée ; elle est échappée par Jinja2. |
| Authentication / Session Management Response Identified, Modern Web Application, Client Error (Info) | — | Info | Simples constats (formulaire de connexion, cookie CSRF, codes 404/409 attendus). |

**Figure 27 — ZAP baseline AVANT corrections**

![Figure 27](../reports/screenshots/06_securite/05a_zap_baseline_avant.png)

- **Application / test :** `zap-baseline.py -t http://app:8000 -m 2 -z "-silent"`.
- **Objectif :** scan passif (en-têtes, cookies, formulaires) comme l'étape 6 du TP3.
- **Résultat obtenu :** 56 règles PASS, 0 FAIL, 6 WARN : **Absence of Anti-CSRF Tokens (Medium)** sur
  `/connexion` ; **CSP `unsafe-inline` script/style, Sub Resource Integrity manquant (Medium)** et
  **Cross-Domain JavaScript (Low)** sur `/docs` (Swagger chargé depuis un CDN) ; 2 Informational.
- **Preuve :** liste des alertes WARN-NEW. Rapports `reports/zap/zap_baseline_avant.{html,json,md}`.
- **ISO/IEC 25010 :** Sécurité.

**Figure 28 — ZAP baseline APRÈS corrections**

![Figure 28](../reports/screenshots/06_securite/05b_zap_baseline_apres.png)

- **Corrections appliquées :** jeton anti-CSRF dans les 14 formulaires (cookie `HttpOnly`/`SameSite=Strict` +
  champ caché, vérification serveur) ; Swagger UI servi **en local** (`app/static/swagger`) avec un script
  d'initialisation externe → **une seule CSP stricte** pour tout le site, sans `unsafe-inline` ni CDN.
- **Résultat obtenu :** 58 PASS, 0 FAIL, 4 WARN : **plus aucune alerte Medium** ; reste 1 Low faux positif
  (Timestamp Disclosure dans `swagger-ui-bundle.js`) et 3 Informational.
- **Preuve :** liste des alertes. Rapports `reports/zap/zap_baseline_apres.*`. **ISO/IEC 25010 :** Sécurité.

**Figure 29 — ZAP full scan ACTIF authentifié, AVANT correction**

![Figure 29](../reports/screenshots/06_securite/06a_zap_full_avant.png)

- **Application / test :** `zap-full-scan.py`, en-tête `Authorization: Bearer <jeton admin>` fourni par variable
  d'environnement (jamais affiché), 20 min de scan actif max (injections SQL, XSS, commandes OS, SSTI…).
- **Résultat obtenu :** 111 règles PASS, 0 FAIL ; **aucune injection SQL, aucun XSS** détecté. 3 WARN dont
  **Application Error Disclosure : `POST /prets` → HTTP 500** (vrai défaut), Path Traversal (confiance faible), Timestamp.
- **Analyse :** journal applicatif → `ObjectDeletedError` : pendant que ZAP supprimait des livres, une demande de
  prêt invalide relisait un exemplaire supprimé après le rollback. Réponse neutre (« Erreur interne du serveur »)
  mais défaut de robustesse → corrigé (figures 30 et 31).
- **Preuve :** alertes WARN-NEW. Rapports `reports/zap/zap_full_avant.*`. **ISO/IEC 25010 :** Sécurité, Fiabilité.

**Figure 30 — Test de régression reproduisant le défaut ZAP (AVANT correction)**

![Figure 30](../reports/screenshots/06_securite/07a_regression_zap_avant_correction.png)

- **Application / test :** nouveaux tests `test_ZAP_*` dans `tests/integration/test_pages.py`, écrits **avant** la correction.
- **Objectif :** reproduire le 500 (suppression concurrente simulée) et exiger la validation du code d'exemplaire.
- **Résultat obtenu :** **7 échecs** (attendu : le défaut est présent) – `ObjectDeletedError` reproduit,
  codes `/exemplaires`, `\exemplaires`, `../../etc/passwd`… acceptés. Un 7ᵉ échec venait d'une hypothèse du test
  (valeur > 20 caractères refusée en 422) : le test a été précisé.
- **Preuve :** résumé `7 failed`. Journal : `reports/logs/06_securite/07a_regression_zap_avant_correction.log`.

**Figure 31 — Tests de régression APRÈS correction**

![Figure 31](../reports/screenshots/06_securite/07b_regression_zap_apres_correction.png)

- **Corrections :** l'identifiant du livre est lu **avant** la transaction (`pages.creer_pret`) ; le code
  d'exemplaire est validé par une liste blanche `^[A-Za-z0-9_-]+$` (API et pages).
- **Résultat obtenu :** **tous les tests `test_ZAP_*` réussis** (plus de 500 : réponse 404 propre ; codes dangereux refusés en 422).
- **Preuve :** tests `PASSED`. Journal : `reports/logs/06_securite/07b_regression_zap_apres_correction.log`.
- **ISO/IEC 25010 :** Fiabilité, Sécurité.

**Figure 32 — ZAP full scan ACTIF authentifié, APRÈS corrections (version finale)**

![Figure 32](../reports/screenshots/06_securite/06b_zap_full_apres.png)

- **Application / test :** même scan qu'à la figure 29, sur l'image finale (toutes corrections appliquées).
- **Objectif :** confirmer la disparition du défaut et l'absence de vulnérabilité exploitable (test de confirmation + régression, TP3 partie C).
- **Action réalisée :** `tools\zap_scans.cmd full zap_full_apres` (jeton admin par variable d'environnement).
- **Résultat obtenu :** **741 URL explorées, 112 règles PASS, 0 FAIL, 2 WARN** ; l'alerte « Application Error
  Disclosure » (500) a **disparu** ; aucune injection SQL, XSS, injection de commande ou SSTI détectée.
  Restent 2 faux positifs justifiés dans le tableau ci-dessus (Path Traversal à confiance faible sans preuve ;
  Timestamp = suffixe `{{$timestamp}}` des données créées par Newman, ex. `EX-NEWMAN-1795730393`).
- **Preuve :** résumé `FAIL-NEW: 0 … WARN-NEW: 2 … PASS: 112`. Journal : `reports/logs/06_securite/06b_zap_full_apres.log` ;
  rapports `reports/zap/zap_full_apres.{html,json,md}`.
- **ISO/IEC 25010 :** Sécurité (confidentialité, intégrité), Fiabilité.

**Figure 33 — ZAP API scan AVANT correction : erreurs 500 sur identifiants hors limites**

![Figure 33](../reports/screenshots/06_securite/08a_zap_api_avant.png)

- **Application / test :** `zap-api-scan.py -t http://app:8000/openapi.json -f openapi` (87 URL issues des 34 opérations).
- **Résultat obtenu :** 113 PASS, 0 FAIL, 3 WARN dont **« A Server Error response code was returned » (Low,
  confiance haute)** : `GET /api/auteurs/2578570347654912503`, `/api/livres/…`, `/api/prets/…` → **500**
  (valeur impossible à représenter en INTEGER PostgreSQL → erreur de base).
- **Preuve :** alertes et URL. Rapports `reports/zap/zap_api_avant.*`. **ISO/IEC 25010 :** Sécurité, Fiabilité.

**Figure 34 — Tests de régression des identifiants hors limites**

![Figure 34](../reports/screenshots/06_securite/10_regression_identifiants.png)

- **Corrections :** tous les identifiants (chemins, corps JSON, formulaires, filtres) bornés à 1 … 2 147 483 647
  (`schemas.Identifiant`, `IdCorps`) ; filet de sécurité global : `DataError`/`OverflowError` → **422**.
- **Action réalisée :** `pytest tests/integration/test_identifiants.py -v` (valeur exacte envoyée par ZAP).
- **Résultat obtenu :** **11 / 11 réussis** : 422 pour les valeurs hors limites (API, JSON, formulaire, page),
  404 à la limite exacte, 422 au-delà, et 422 (jamais 500) même si une valeur échappait à la validation.
- **Preuve :** tests `PASSED`. Journal : `reports/logs/06_securite/10_regression_identifiants.log`.
- **ISO/IEC 25010 :** Sécurité (intégrité), Fiabilité.

**Figure 35 — ZAP API scan APRÈS correction**

![Figure 35](../reports/screenshots/06_securite/08b_zap_api_apres.png)

- **Résultat obtenu :** 113 PASS, 0 FAIL, 2 WARN : **plus aucune réponse 500** ; restent 2 Low faux positifs
  (Timestamp = nom d'auteur créé par Newman ; Content-Type HTML de la page d'accueil `/`).
- **Preuve :** alertes. Rapports `reports/zap/zap_api_apres.*`. **ISO/IEC 25010 :** Sécurité.

**Figure 36 — Documentation de l'API servie en local sous CSP stricte**

![Figure 36](../reports/screenshots/06_securite/09_docs_swagger_local.png)

- **Application / test :** page `/docs` ouverte dans Edge (Playwright) avec relevé de la console.
- **Objectif :** vérifier que la correction CSP n'a pas cassé la documentation.
- **Résultat obtenu :** 34 opérations affichées, **aucune erreur console** (aucune violation CSP).
- **Preuve :** page Swagger UI chargée depuis `/static/swagger`. **ISO/IEC 25010 :** Sécurité, Maintenabilité.

## 10.10 Tests de compatibilité

| Fonction | Microsoft Edge 158.0.4370.33 | Google Chrome 158.0.8127.88 | Firefox (Playwright) |
|---|:---:|:---:|:---:|
| Connexion + redirection (S1, S7) | réussi | réussi | non exécutable |
| Tableau de bord (S1) | réussi | réussi | non exécutable |
| Recherche + pagination (S2) | réussi | réussi | non exécutable |
| CRUD livre (S3) | réussi | réussi | non exécutable |
| Prêt + workflow complet (S4–S5) | réussi | réussi | non exécutable |
| Contrôle d'accès (S6) | réussi | réussi | non exécutable |
| Réservation (S8) | réussi | réussi | non exécutable |
| Admin + audit (S9) | réussi | réussi | non exécutable |

Coexistence avec des systèmes tiers : l'API est consommée sans adaptation par **Newman/Postman** (10.3),
**Locust** (10.5) et **OWASP ZAP** via sa définition OpenAPI (10.9).

**Figure 37 — Mêmes scénarios E2E dans Google Chrome**

![Figure 37](../reports/screenshots/03_compatibilite/01_e2e_playwright_chrome.png)

- **Application / test :** `tests/e2e/test_parcours.py` avec `--browser-channel chrome`.
- **Objectif :** démontrer le fonctionnement sur un 2ᵉ navigateur (exigence ≥ 2 navigateurs).
- **Résultat obtenu :** **9 / 9 réussis** ; version 158.0.8127.88, User-Agent **sans** `Edg/` (c'est bien Chrome).
- **Preuve :** en-tête NAVIGATEUR/USER-AGENT puis 9 `PASSED`. Journal : `reports/logs/03_compatibilite/01_e2e_playwright_chrome.log`.
- **ISO/IEC 25010 :** Compatibilité (interopérabilité, coexistence).

**Figure 38 — Tableau de bord rendu dans Chrome**

![Figure 38](../reports/screenshots/03_compatibilite/e2e_chrome_S1_tableau_de_bord.png)

- **Application / test :** capture du scénario S1 exécuté dans Chrome.
- **Résultat obtenu :** rendu identique à Edge (figure 8) : indicateurs, top 5, thème 3D.
- **Preuve :** capture Chrome. **ISO/IEC 25010 :** Compatibilité, Facilité d'utilisation.

**Figure 39 — Workflow du prêt dans Chrome**

![Figure 39](../reports/screenshots/03_compatibilite/e2e_chrome_S5_workflow_cloture.png)

- **Résultat obtenu :** « Prêt clôturé. » et statut CLOTURE, comme dans Edge (figure 12).
- **ISO/IEC 25010 :** Compatibilité, Aptitude fonctionnelle.

**Figure 40 — Firefox : diagnostic d'impossibilité d'exécution**

![Figure 40](../reports/screenshots/03_compatibilite/03_diagnostic_firefox.png)

- **Application / test :** Firefox de Playwright (`playwright install firefox`, téléchargement réussi :
  `reports/logs/03_compatibilite/03_tentative_firefox.log`), puis exécution des scénarios (`--browser firefox`).
- **Résultat obtenu :** **non disponible** – les 9 tests sont en erreur dès le lancement (`spawn UNKNOWN`,
  `reports/logs/03_compatibilite/02_e2e_playwright_firefox.log`) ; lancement direct de `firefox.exe` :
  « configuration côte-à-côte incorrecte » sur Windows 11 build 26300.
- **Preuve :** diagnostic ci-dessus. Firefox n'est pas exigé (le cahier demande ≥ 2 navigateurs, satisfait par Edge et Chrome).

## 10.11 Tests de portabilité

**Figure 41 — Construction de l'image depuis zéro**

![Figure 41](../reports/screenshots/08_portabilite/01_docker_compose_build.png)

- **Application / test :** `Dockerfile` (base `python:3.12-slim`, utilisateur non-root).
- **Objectif :** prouver une installation reproductible sans cache local.
- **Action réalisée :** `docker compose -p biblio-propre build --no-cache` (après `down -v`).
- **Résultat obtenu :** image construite, code de sortie 0 (88,8 s pour la construction finale).
- **Preuve :** fin du journal de construction. Journal : `reports/logs/08_portabilite/01_docker_compose_build.log`.
- **ISO/IEC 25010 :** Portabilité (installabilité).

**Figure 42 — Démarrage depuis un volume vide**

![Figure 42](../reports/screenshots/08_portabilite/02_docker_compose_up.png)

- **Action réalisée :** `docker compose -p biblio-propre up -d` avec `SEED_LIVRES=10000`, `APP_PORT=8001`.
- **Résultat obtenu :** réseau, volume, PostgreSQL (healthcheck « Healthy ») puis application démarrés en 7 s.
- **Preuve :** sortie Docker Compose. **ISO/IEC 25010 :** Portabilité (installabilité, adaptabilité par variables d'environnement).

**Figure 43 — Conteneurs en marche et journal de démarrage**

![Figure 43](../reports/screenshots/08_portabilite/03_docker_ps_logs.png)

- **Résultat obtenu :** `biblio-propre-app-1` Up (port 127.0.0.1:8001), `biblio-propre-db-1` Up (healthy) ;
  journal : « OK : 22 utilisateurs, 100 auteurs, 10000 livres, 24 prêts créés », 2 processus uvicorn démarrés.
- **Preuve :** `docker compose ps` + `logs`. **ISO/IEC 25010 :** Portabilité.

**Figure 44 — Application accessible et base PostgreSQL remplie**

![Figure 44](../reports/screenshots/08_portabilite/04_acces_http.png)

- **Action réalisée :** `curl /health`, `curl -I /`, requête SQL de comptage dans le conteneur PostgreSQL.
- **Résultat obtenu :** `{"statut":"ok"}`, `HTTP/1.1 200 OK` avec CSP, X-Frame-Options, nosniff et **sans en-tête
  Server** ; base : 10 000 livres, 20 165 exemplaires, 22 utilisateurs, 24 prêts.
- **Preuve :** réponses HTTP et résultat SQL. **ISO/IEC 25010 :** Portabilité, Sécurité.

**Limite :** le test a été fait sur le même poste avec un environnement Docker neuf (projet, réseau et volume
séparés, image sans cache). Le test sur une **seconde machine physique** reste à faire par le groupe (section 13).

## 10.12 Maintenabilité

**Figure 45 — Ruff : 0 erreur**

![Figure 45](../reports/screenshots/07_maintenabilite/01_ruff.png)

- **Application / test :** Ruff avec les familles E, F, W, I, B, UP, **S** (sécurité) et **C90** (complexité ≤ 10).
- **Action réalisée :** `ruff check . --statistics`.
- **Résultat obtenu :** **All checks passed!** (après corrections : 11 lignes trop longues, ordre d'imports).
- **Preuve :** sortie Ruff. **ISO/IEC 25010 :** Maintenabilité (analysabilité, modifiabilité).

**Figure 46 — Couverture de code par fichier**

![Figure 46](../reports/screenshots/07_maintenabilite/02_couverture_html.png)

- **Application / test :** rapport HTML coverage.py de l'exécution de la figure 3.
- **Résultat obtenu :** **92 %** au total ; **100 %** sur `regles.py`, `models.py`, `schemas.py`, `audit.py` ;
  90 % `services/prets.py` ; 88 % `pages.py`.
- **Preuve :** tableau coverage.py. **ISO/IEC 25010 :** Maintenabilité (testabilité).

**Figure 47 — Complexité cyclomatique (radon cc)**

![Figure 47](../reports/screenshots/07_maintenabilite/03_radon_complexite.png)

- **Résultat obtenu :** complexité moyenne **A (1,97)** ; toutes les fonctions en A ou B ; les plus complexes :
  `calculer_indicateurs` B (9), `emprunter` B (7), `rechercher_livres` B (6). Aucune en C ou plus.
- **Preuve :** sortie radon. **ISO/IEC 25010 :** Maintenabilité.

**Figure 48 — Indice de maintenabilité (radon mi)**

![Figure 48](../reports/screenshots/07_maintenabilite/04_radon_maintenabilite.png)

- **Résultat obtenu :** **tous les fichiers en rang A** ; le plus bas : `routes/pages.py` (28,58), qui
  regroupe les 27 routes de l'interface (piste d'amélioration : le découper par domaine).
- **Preuve :** sortie radon mi. **ISO/IEC 25010 :** Maintenabilité.

**Figure 49 — Volume du code (radon raw)**

![Figure 49](../reports/screenshots/07_maintenabilite/05_radon_duplication_volume.png)

- **Résultat obtenu :** `app/` : 2 033 lignes (LOC), 1 495 lignes de code source (SLOC), 69 commentaires sur une ligne.
- **Duplication :** **non mesurée par un outil** – l'exécution de jscpd (`npx jscpd`) a été refusée dans
  l'environnement d'exécution (téléchargement et exécution d'un paquet npm non validés). Procédure : section 13.
- **ISO/IEC 25010 :** Maintenabilité.

**Structure en couches (vérifiable dans le code) :** aucune requête SQL dans les templates, aucune règle métier
dans les routes (elles appellent `services/`), une seule implémentation des règles partagée par l'API et les pages,
séparation présentation (Jinja2/CSS/JS statiques) / API JSON / services / modèles.


# 11. Conformité ISO/IEC 25010

| Caractéristique | Exigence (mesurable) | Test | Outil | Résultat obtenu | Statut | Preuve |
|---|---|---|---|---|:---:|---|
| **Aptitude fonctionnelle** | Toutes les fonctions du §4 implémentées et exactes ; RM1–RM7 respectées | 43 unitaires, 104 intégration, 32 requêtes API, 9 scénarios E2E | pytest, Newman, Playwright | 153/153 pytest, 152/152 assertions, 9/9 E2E (Edge) | **Conforme** | Fig. 1–15 |
| **Efficacité de performance** | p95 < 500 ms à 20 utilisateurs simultanés, 0 % d'erreur, 10 000 livres | Charge 2 min, 8 types de requêtes | Locust | p95 global 40 ms, p95 max par requête 340 ms (login), 0 échec, 12,5 req/s | **Conforme** | Fig. 18–20 |
| **Compatibilité** | ≥ 2 navigateurs ; coexistence avec des systèmes tiers | 9 scénarios E2E par navigateur ; API consommée par Newman, Locust, ZAP | Playwright (Edge, Chrome) | Edge 9/9, Chrome 9/9 ; Firefox non exécutable sur ce poste | **Conforme** (2 navigateurs) | Fig. 7, 37–40 |
| **Facilité d'utilisation** | Parcours des 3 rôles validés ; accessibilité de base (0 violation grave) | Recette automatisée des parcours ; audit WCAG sur 10 pages | Playwright, axe-core | Parcours conformes ; **0 violation axe** (toutes gravités) | **Conforme** – SUS non réalisé | Fig. 8–17 |
| **Fiabilité** | Pas de perte ni d'incohérence en cas d'erreur/panne ; reprise correcte | Rollback, rejeu, panne BDD (503) ; panne PostgreSQL réelle | pytest, Docker | 6/6 tests ; 10/10 vérifications réelles (reconnexion auto, données conservées) | **Conforme** | Fig. 21–22, 30–31, 34 |
| **Sécurité** | Authentification robuste, contrôle d'accès par rôle, absence de failles connues (OWASP Top 10) | Tests 401/403, CSRF, force brute, D01–D07 ; SAST ; SCA ; DAST ×3 | pytest, Bandit, pip-audit, OWASP ZAP | Bandit 0 ; pip-audit 0 CVE (30 paquets) ; ZAP : 0 High/Medium confirmée après corrections | **Conforme** | Fig. 13, 23–36 |
| **Maintenabilité** | Code en couches, complexité maîtrisée (≤ 10), couverture mesurée (≥ 80 %) | Analyse statique, couverture, complexité, indice MI | Ruff, coverage.py, radon | Ruff 0 ; couverture 92 % ; complexité moyenne A (1,97), max B (9) ; MI rang A partout | **Conforme** – duplication non mesurée | Fig. 3, 45–49 |
| **Portabilité** | Installation reproductible sur une autre machine (conteneur) | Construction sans cache + démarrage sur volume vide | Docker Compose | Construction et démarrage réussis, données chargées, application accessible | **Conforme** sur environnement neuf – 2ᵉ machine à faire | Fig. 41–44 |

### Couverture OWASP Top 10 (2021)

| Catégorie | Mesure dans l'application | Preuve |
|---|---|---|
| A01 Contrôle d'accès défaillant | `require_role` / `_acces` sur chaque route ; un adhérent ne voit que ses prêts | Tests 403/404, S6, Newman dossier 03 |
| A02 Défaillances cryptographiques | bcrypt (coût 12) ; JWT signé HS256 ; cookies `HttpOnly`, `SameSite`, `Secure` activable | `test_login_ok…cookie_protege`, Newman |
| A03 Injection | ORM SQLAlchemy (requêtes paramétrées) ; Jinja2 (échappement auto) ; validation Pydantic | D03, D04, D05 ; ZAP actif : 0 injection SQL / XSS |
| A04 Conception non sécurisée | Règles métier côté serveur, transactions, limites d'entrée, anti force brute | Tests RM, `test_SEC_*` |
| A05 Mauvaise configuration | CSP stricte, X-Frame-Options, nosniff, pas d'en-tête `Server`, pas de mode debug, erreurs neutres | D01, D02, D06 ; ZAP baseline |
| A06 Composants vulnérables | Audit des 30 paquets de l'image | pip-audit : 0 CVE |
| A07 Identification/authentification | Blocage après 5 échecs (429), message neutre, mot de passe ≥ 8 caractères | `test_SEC_blocage_*` |
| A08 Intégrité des données | Jeton anti-CSRF sur les 14 formulaires ; JWT signé | `tests/integration/test_csrf.py` |
| A09 Journalisation | Journal d'audit (21 types d'actions, échecs et blocages de connexion inclus) | S9, `test_SEC_blocage_formulaire_et_audit` |
| A10 SSRF | Aucune requête sortante vers une URL fournie par l'utilisateur | Revue de code ; ZAP |

# 12. Matrice de traçabilité

Exigence → implémentation → test → outil → résultat → preuve. (Version complète et maintenue : `docs/matrice_tracabilite.md`.)

| ID | Exigence | Implémentation | Test(s) | Outil | Résultat | Preuve |
|---|---|---|---|---|---|---|
| RM1 | Max 3 prêts en cours | `regles.verifier_emprunt` | `test_RM1_*` (unit), `test_RM1_quatrieme_pret_refuse`, `test_pret_refuse_affiche_regle_sur_la_fiche` | pytest | réussis | Fig. 1, 2 |
| RM2 | Prêt de 14 jours, puis EN_RETARD | `regles.date_retour_prevue`, `prets.marquer_retards` | `test_RM2_*`, Newman « RM2 : 14 jours », S4 | pytest, Newman, Playwright | réussis | Fig. 1, 5, 11 |
| RM3 | 0,5 DT/jour, plafond 20 DT | `regles.calculer_penalite` | `test_RM3_*` (7 valeurs limites), `test_workflow_pret_complet_par_les_pages` (20,0 DT) | pytest | réussis | Fig. 1, 2 |
| RM4 | Pas d'emprunt si pénalité impayée | `regles.verifier_emprunt` | `test_RM4_*`, `test_RM2_RM3_RM4_retard_penalite_puis_blocage` | pytest | réussis | Fig. 1, 2 |
| RM5 | Un exemplaire, un emprunteur | `verifier_emprunt` + `FOR UPDATE` | `test_RM5_*`, `test_emprunts_repetes_…`, Newman « RM5 » | pytest, Newman | réussis | Fig. 2, 5, 21 |
| RM6 | ISBN-13 valide et unique ; email, code uniques | `regles.isbn13_valide`, routes | `test_RM6_*`, Newman « RM6 », `test_admin_cree_utilisateur_et_email_unique` | pytest, Newman | réussis | Fig. 1, 5 |
| RM7 | Réservation seulement si indisponible | `regles.verifier_reservation`, `prets.reserver` | `test_RM7_*`, `test_reservation_par_page`, S8 | pytest, Playwright | réussis | Fig. 2, 14 |
| WF1 | Transitions autorisées uniquement | `regles.verifier_transition` | `test_WF1_*` (9 cas), Newman « WF1 », S5 | pytest, Newman, Playwright | réussis | Fig. 1, 5, 12 |
| WF2 | Clôture impossible si pénalité impayée | `prets.cloturer` | `test_RM2_RM3_RM4_…`, `test_workflow_pret_complet_par_les_pages` | pytest | réussis | Fig. 2 |
| EF1 | Authentification + 3 rôles | `security.py`, `require_role` | `test_auth_roles.py` (14), S1, S6, Newman dossier 01/03 | pytest, Playwright, Newman | réussis | Fig. 2, 8, 13 |
| EF2 | CRUD ≥ 4 entités liées | `routes/catalogue.py`, `utilisateurs.py`, `pages.py` | `test_crud_complet_livre`, `test_crud_auteur`, `test_exemplaires`, S3, Newman dossier 02 | pytest, Playwright, Newman | réussis | Fig. 2, 10 |
| EF3 | Workflow à statuts | `services/prets.py` | WF1, WF2, S4–S5 | pytest, Playwright | réussis | Fig. 11, 12 |
| EF4 | Tableau de bord + filtres | `dashboard.calculer_indicateurs` | `test_dashboard_indicateurs`, S1, Newman « Tableau de bord » | pytest, Playwright, Newman | réussis | Fig. 8 |
| EF5 | Recherche/pagination à fort volume | `catalogue.rechercher_livres` | `test_recherche_pagination_et_filtres`, S2, Locust (10 000 livres) | pytest, Playwright, Locust | réussis ; p95 35 ms | Fig. 9, 18 |
| EF6 | Journal d'audit | `services/audit.py`, `/admin/audit` | `test_changement_de_role_journalise`, `test_page_audit_et_filtre`, S9 | pytest, Playwright | réussis | Fig. 15 |
| Q-PERF | p95 < 500 ms à 20 utilisateurs | index SQL, pagination, 2 workers | `locustfile.py` | Locust | p95 40 ms, 0 échec | Fig. 18–19 |
| Q-COMP | ≥ 2 navigateurs | HTML/CSS standard | `test_parcours.py` | Playwright | Edge 9/9, Chrome 9/9 | Fig. 7, 37 |
| Q-UTIL | Accessibilité de base | labels, rôles ARIA, focus, ordre des titres | `test_accessibilite.py` | axe-core | 0 violation | Fig. 16 |
| Q-FIA | Pas de perte / reprise | transactions, 503, `pool_pre_ping` | `tests/reliability`, `fiabilite_docker.py` | pytest, Docker | 6/6 ; 10/10 | Fig. 21–22 |
| Q-SEC-1 | Accès par rôle | `require_role`, `_acces` | tests 403, S6 | pytest, Playwright | réussis | Fig. 13 |
| Q-SEC-2 | Anti force brute | `LimiteurConnexion` | `test_SEC_blocage_*` | pytest | réussis | Fig. 2 |
| Q-SEC-3 | Anti-CSRF | `verifier_csrf`, `_csrf.html` | `test_csrf.py` (10) | pytest, ZAP | réussis ; alerte ZAP supprimée | Fig. 27–28 |
| Q-SEC-4 | 0 vulnérabilité SAST | — | Bandit | Bandit | 0 | Fig. 23 |
| Q-SEC-5 | 0 CVE connue | dépendances à jour | pip-audit | pip-audit | 0 (30 paquets) | Fig. 26 |
| Q-SEC-6 | 0 alerte DAST High/Medium confirmée | corrections CSRF, CSP, 500 | ZAP baseline/full/API | OWASP ZAP | 0 confirmée (faux positifs justifiés) | Fig. 27–36 |
| Q-MAIN | Couverture ≥ 80 %, complexité ≤ 10, 0 erreur lint | couches, fonctions pures | coverage, radon, Ruff | coverage.py, radon, Ruff | 92 % ; max 9 ; 0 | Fig. 45–49 |
| Q-PORT | Installation reproductible | Dockerfile, Compose, variables | build `--no-cache`, volume vide | Docker | réussi | Fig. 41–44 |

# 13. Limites et problèmes rencontrés

| Élément | Situation réelle | Pourquoi | Comment le relancer / le compléter |
|---|---|---|---|
| **Firefox** | **Non exécuté** (9 erreurs au lancement) | Le Firefox de Playwright ne démarre pas sur Windows 11 build 26300 (« configuration côte-à-côte incorrecte ») | Sur une autre machine : `playwright install firefox` puis `pytest tests/e2e/test_parcours.py -m e2e --browser firefox` |
| **pip-audit sur le poste** | **Non disponible** (erreur SSL) | Certificat d'un intermédiaire réseau non reconnu par `requests` | Résultat obtenu par la méthode alternative (conteneur Linux, fig. 25–26). Sur un réseau sans interception : `pip-audit -r requirements.txt` |
| **Questionnaire SUS** | **Non réalisé** | Nécessite de vrais utilisateurs ; aucun score ne doit être inventé | Faire passer les 3 parcours de 10.4 à 5 personnes, puis le questionnaire SUS (10 questions) ; reporter le score réel |
| **Duplication de code** | **Non mesurée par un outil** | `npx jscpd` (téléchargement + exécution d'un paquet npm) non autorisé dans l'environnement d'exécution | `npx jscpd app --min-lines 6 --ignore "**/static/swagger/**"` ou SonarQube |
| **2ᵉ machine physique** | Non faite | Un seul poste disponible ; remplacé par un environnement Docker entièrement neuf (sans cache, volume vide) | Cloner le dépôt sur un autre poste, `docker compose up --build`, chronométrer |
| **Login concurrent** | 20 logins *strictement simultanés* : max 545 ms | bcrypt (coût 12) est volontairement lent ; 2 processus | Accepté (sécurité) ; si nécessaire : plus de processus (`WORKERS`) |
| **Liste des auteurs** | Le formulaire livre affiche **tous** les auteurs (924 Ko après le scan ZAP, qui en a créé des milliers) | Liste déroulante non paginée | Remplacer par un champ de recherche/autocomplétion |
| **Limiteur de connexion** | En mémoire, par processus | Pas de stockage partagé | Redis en production multi-instances |
| **Migrations** | `create_all` au démarrage | Simplicité du projet | Alembic |
| **Scan ZAP actif** | Modifie les données (rôles, mots de passe, suppressions) | Il agit avec un compte admin | Toujours le lancer sur un environnement jetable (fait ici : `-p biblio-propre`), jamais en même temps que d'autres tests |

# 14. Corrections effectuées

Chaque correction a été **déclenchée par une exécution réelle**, puis **confirmée par une nouvelle exécution**.

| # | Constat (outil) | Cause | Correction | Confirmation |
|---|---|---|---|---|
| C1 | ZAP baseline : Absence of Anti-CSRF Tokens (Medium) | Formulaires protégés uniquement par `SameSite=Lax` | Jeton anti-CSRF (cookie `HttpOnly`/`Strict` + champ caché) sur 14 formulaires, vérification serveur | ZAP baseline après (fig. 28) ; `test_csrf.py` 10/10 |
| C2 | ZAP baseline : CSP `unsafe-inline`, SRI, script inter-domaines (Medium/Low) | Swagger UI chargé depuis un CDN avec script inline | Swagger UI servi en local + script d'init externe ; CSP unique stricte | ZAP après (fig. 28) ; fig. 36 (0 erreur console) |
| C3 | **ZAP full : `POST /prets` → 500** | Lecture d'un objet supprimé après rollback (suppression concurrente) | Identifiant du livre lu avant la transaction | Test de régression rouge → vert (fig. 30–31) ; ZAP full après (fig. 32) |
| C4 | ZAP full : Path Traversal (confiance faible) | Faux positif, mais le code d'exemplaire acceptait tout caractère | Liste blanche `^[A-Za-z0-9_-]+$` | `test_ZAP_code_exemplaire_*` (fig. 31) |
| C5 | **ZAP API : identifiants hors limites → 500** | Valeur non représentable en INTEGER PostgreSQL | Identifiants bornés partout + filet `DataError`/`OverflowError` → 422 | `test_identifiants.py` 11/11 (fig. 34) ; ZAP API après (fig. 35) |
| C6 | axe-core : `heading-order` (modéré) ×2 | h1 suivi de h3 (accueil, catalogue) | Titres h3 → h2 | axe après : 0 violation (fig. 16, fig. 55) |
| C7 | radon : 3 fichiers non analysables | Caractère BOM UTF-8 ajouté par un script PowerShell | BOM retirés | radon mi : 19 fichiers en A (fig. 48) |
| C8 | Ruff : lignes trop longues, ordre d'import | Nouveau code | Reformatage (critère inchangé : 110 caractères) | Ruff 0 erreur (fig. 45) |
| C9 | Panne de base : 500 générique | Pas de distinction de la panne | `OperationalError` → **503** + `Retry-After` | `test_base_indisponible_renvoie_503`, fig. 22 |
| C10 | Sécurité : aucune limite de tentatives | Non implémenté dans le squelette | Blocage après 5 échecs / 5 min (429), audité | `test_SEC_blocage_*` |
| C11 | Pages HTML manquantes (prêts, réservations, livres, utilisateurs, audit) | API seule dans le squelette | 6 pages et 1 gabarit CSRF ajoutés, 21 routes web | `test_pages.py`, scénarios S3–S9 |

**Corrections de TESTS (le test était faux, pas l'application) — conservées comme preuves :**

**Figure 50 — Newman, 1ʳᵉ exécution : 1 assertion en échec**

![Figure 50](../reports/screenshots/01_fonctionnel/04a_newman_api_1re_execution.png)

- **Application / test :** 1ʳᵉ exécution de la collection Newman.
- **Résultat obtenu :** 152 assertions, **1 échec** : « Accès sans token – 401 » a reçu 200.
- **Analyse :** Newman conserve le cookie de session obtenu au login précédent ; la requête n'était donc pas
  anonyme. **Ce n'est pas un défaut de l'application** (l'accès anonyme renvoie bien 401 : `test_acces_sans_token_401`).
- **Correction :** requête placée avant tout login. **Confirmation :** 0 échec (fig. 5).

**Figure 51 — E2E, 1ʳᵉ exécution : échec de S8 (données non uniques)**

![Figure 51](../reports/screenshots/01_fonctionnel/05a_e2e_playwright_edge_echec_S8.png)

- **Résultat obtenu :** 8 réussis, **1 échec** : le sélecteur trouvait 2 livres « Livre très demandé » (le test
  n'était pas rejouable). **Correction :** titre unique par exécution.

**Figure 52 — E2E, 2ᵉ exécution : S8 refusé par la règle RM1**

![Figure 52](../reports/screenshots/01_fonctionnel/05b_e2e_playwright_edge_echec_S8_RM1.png)

- **Résultat obtenu :** **1 échec** : le prêt à « Adhérent 19 » a été **refusé par RM1** (il avait déjà 3 prêts,
  accumulés par les exécutions précédentes). **La règle métier fonctionnait correctement.**
- **Correction :** le scénario fait créer un emprunteur neuf par l'admin et vérifie « Prêt enregistré. ».
  **Confirmation :** 9/9 (fig. 7).

**Figure 53 — Locust, 1ʳᵉ exécution : artefact de mesure (login à 2,3 s)**

![Figure 53](../reports/screenshots/02_performance/01a_locust_localhost_artefact_ipv6.png)

- **Résultat obtenu :** 0 échec, p95 global 30 ms, mais **login ≈ 2 300 ms**.
- **Analyse (fig. 54) :** même `GET /health` prenait 2 050 ms. Avec l'hôte `localhost`, le client tente d'abord
  IPv6 (`::1`) puis repasse en IPv4 après environ 2 s, alors que Docker ne publie le port que sur `127.0.0.1`.
  Seule la 1ʳᵉ connexion de chaque utilisateur (le login) en souffre. **Ce n'est pas l'application.**
- **Correction :** mesure avec `127.0.0.1` → login p95 340 ms (fig. 18, 20).

**Figure 54 — Diagnostic : mesure avec « localhost »**

![Figure 54](../reports/screenshots/02_performance/02a_diagnostic_login_localhost.png)

- **Résultat obtenu :** login ≈ 2 260 ms et `/health` = 2 050 ms avec `localhost` (contre 225 ms et 41 ms avec `127.0.0.1`, fig. 20).

**Figure 55 — axe-core AVANT correction (2 violations modérées)**

![Figure 55](../reports/screenshots/04_utilisabilite/01a_axe_avant_correction.png)

- **Résultat obtenu :** 10/10 pages sans violation grave (critère atteint), mais 2 violations **modérées**
  `heading-order` (accueil, catalogue). **Correction C6** → 0 violation (fig. 16).

**Exécution invalidée :** une exécution E2E lancée par erreur **pendant** le scan ZAP actif a échoué (6/9),
car ZAP modifiait les comptes de démonstration (rôles, mots de passe) avec les droits d'admin. Journaux conservés :
`reports/logs/01_fonctionnel/05c_e2e_edge_pendant_scan_zap_INVALIDE.log` et
`reports/logs/03_compatibilite/01c_e2e_chrome_pendant_scan_zap_INVALIDE.log`. L'environnement a été réinitialisé
et les scénarios relancés : 9/9 sur chaque navigateur (fig. 7 et 37).

# 15. Conclusion

L'application couvre l'ensemble des exigences fonctionnelles minimales du cahier des charges (3 rôles,
7 entités liées avec CRUD, workflow à statuts, tableau de bord, recherche paginée sur 10 000 livres,
journal d'audit, 7 règles métier). Les **8 caractéristiques ISO/IEC 25010** sont démontrées par des
exécutions réelles, reproductibles et tracées :

- 153 tests pytest (couverture 92 %), 152 assertions API, 9 scénarios E2E dans 2 navigateurs, 0 violation
  d'accessibilité ;
- p95 = 40 ms à 20 utilisateurs simultanés ;
- résistance à une panne réelle de la base sans perte de données ;
- 0 problème Bandit, 0 CVE, 0 alerte ZAP High/Medium confirmée.

Les outils ont aussi **trouvé de vrais défauts**, corrigés puis vérifiés : jeton CSRF absent, CSP permissive
sur `/docs`, deux causes d'erreur 500 trouvées par le scan actif et le scan d'API de ZAP, ordre des titres.
C'est la démarche ISTQB du cours : test → défaut → correction → test de confirmation → test de régression.

Restent à compléter par le groupe, sans que cela remette en cause les résultats obtenus : la recette SUS
avec de vrais utilisateurs, la mesure outillée de la duplication, l'installation sur une 2ᵉ machine physique
et le test Firefox sur un poste compatible (section 13).

# 16. Annexes

### A. Organisation des preuves

```
reports/
├── screenshots/01_fonctionnel … 08_portabilite/   captures (PNG) citées dans ce rapport
├── logs/…                                          sortie BRUTE complète de chaque commande (+ .json : date, code de sortie)
├── coverage/  pytest.html  junit.xml  coverage.xml couverture et résultats pytest
├── api/newman.html  newman-junit.xml               Newman
├── e2e/e2e-msedge.html  e2e-chrome.html  junit-*   Playwright
├── accessibilite/*.json  junit-axe.xml             axe-core (détail par page)
├── performance/locust.html  locust_stats.csv        Locust
├── securite/requirements-image.txt                  versions exactes auditées (pip freeze de l'image)
└── zap/zap_{baseline,full,api}_{avant,apres}.{html,json,md}   rapports OWASP ZAP
```

### B. Commandes de reproduction

Voir `README.md`, section 2. Environnement de test : `$env:SEED_LIVRES="10000"; $env:APP_PORT="8001";
docker compose -p biblio-propre up -d --build`. Toujours utiliser `127.0.0.1` (et non `localhost`) pour les mesures.

### C. Comptes de démonstration (valeurs de test, `scripts/seed.py`)

| Rôle | Email | Mot de passe |
|---|---|---|
| Admin | admin@biblio.tn | Admin1234! |
| Bibliothécaire | biblio@biblio.tn | Biblio1234! |
| Adhérent | adh1@biblio.tn … adh20@biblio.tn | Adherent1234! |

### D. Fichiers de tests

| Fichier | Nombre de tests | Couche |
|---|---:|---|
| `tests/unit/test_regles.py` | 43 | Unitaires |
| `tests/integration/test_auth_roles.py`, `test_catalogue.py`, `test_prets.py`, `test_pages.py`, `test_securite_http.py`, `test_csrf.py`, `test_identifiants.py` | 104 | Intégration |
| `tests/reliability/test_transactions.py` | 6 | Fiabilité |
| `tests/e2e/test_parcours.py` | 9 par navigateur | E2E |
| `tests/e2e/test_accessibilite.py` | 10 | Accessibilité |
| `tests/api/bibliotheque.postman_collection.json` | 32 requêtes / 152 assertions | API |
| `tests/performance/locustfile.py` | 8 types de requêtes | Performance |
| `tools/fiabilite_docker.py` | 10 vérifications | Fiabilité (réelle) |
