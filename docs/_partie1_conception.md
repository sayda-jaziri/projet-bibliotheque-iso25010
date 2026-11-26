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
