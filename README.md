# Bibliothèque – projet qualité ISO/IEC 25010

Application de gestion de bibliothèque (catalogue, prêts, pénalités, réservations, tableau de bord,
journal d'audit) développée avec une stratégie de test multi-couches.

**Prérequis** : Docker Desktop (option A) ou Python 3.11+ (option B).

## Démarrage rapide

```powershell
copy .env.example .env
docker compose up --build
```

Puis ouvrir http://localhost:8000.

## Sommaire

- [1. Installation](#1-installation)
- [2. Lancer les tests et générer les preuves](#2-lancer-les-tests-et-générer-les-preuves)
- [3. Architecture (en couches)](#3-architecture-en-couches)
- [4. Limites connues](#4-limites-connues)
- [5. Dépannage](#5-dépannage)

- **Rapport final** : [`docs/rapport_final_ISO25010.md`](docs/rapport_final_ISO25010.md) (et `.pdf`)
- **Matrice de traçabilité** : [`docs/matrice_tracabilite.md`](docs/matrice_tracabilite.md)
- **Preuves** (captures, logs bruts, rapports HTML) : [`reports/`](reports/)

**Stack** : FastAPI · SQLAlchemy 2 · PostgreSQL 16 (SQLite pour les tests) · Jinja2 · JWT (cookie HttpOnly) ·
bcrypt · jeton anti-CSRF · Docker Compose.

## 1. Installation

### Option A – Docker (recommandée, reproductible)
Pré-requis : Docker Desktop.
```powershell
copy .env.example .env      # puis modifier les valeurs
docker compose up --build
```
Ouvrir http://localhost:8000 (application) et http://localhost:8000/docs (documentation de l'API, servie en local).

Variables utiles : `SEED_LIVRES` (nombre de livres de démonstration, 200 par défaut ; 10000 pour les tests de
charge), `APP_PORT` (port publié, 8000 par défaut), `WORKERS` (processus uvicorn, 2 par défaut).

### Option B – En local (Python 3.11+)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m scripts.seed
uvicorn app.main:app --reload --no-server-header
```
Sans `DATABASE_URL`, l'application utilise un fichier SQLite `bibliotheque.db`.

### Comptes de démonstration (créés par `scripts/seed.py`, valeurs de test uniquement)
| Rôle | Email | Mot de passe |
|---|---|---|
| Admin | admin@biblio.tn | Admin1234! |
| Bibliothécaire | biblio@biblio.tn | Biblio1234! |
| Adhérent | adh1@biblio.tn … adh20@biblio.tn | Adherent1234! |

## 2. Lancer les tests et générer les preuves

Toutes les commandes s'exécutent depuis la racine du projet, environnement virtuel activé.
`tools/preuves.py commande` exécute une commande, enregistre sa sortie brute dans `reports/logs/` et en fait
une capture dans `reports/screenshots/`.

| Couche | Commande |
|---|---|
| Unitaires + intégration + fiabilité + couverture | `pytest --cov=app --cov-branch --cov-report=html:reports/coverage --html=reports/pytest.html --self-contained-html` |
| Environnement de test Docker (10 000 livres, port 8001) | `$env:SEED_LIVRES="10000"; $env:APP_PORT="8001"; docker compose -p biblio-propre up -d --build` |
| API (Newman) | voir [`tests/api/README.md`](tests/api/README.md) |
| E2E Edge / Chrome | `$env:E2E_BASE_URL="http://localhost:8001"; pytest tests/e2e/test_parcours.py -m e2e --browser-channel msedge` (puis `chrome`) |
| Accessibilité (axe-core) | `pytest tests/e2e/test_accessibilite.py -m e2e --browser-channel msedge` puis `python tools/resume_axe.py` |
| Fiabilité réelle (panne PostgreSQL) | `python tools/fiabilite_docker.py --url http://127.0.0.1:8001 --projet biblio-propre` |
| Performance (Locust) | voir [`tests/performance/locustfile.py`](tests/performance/locustfile.py) (utiliser `127.0.0.1`, pas `localhost`) |
| Qualité du code | `ruff check .` · `radon cc app -a -s` · `radon mi app -s` |
| SAST | `bandit -r app -c pyproject.toml` |
| SCA | `docker run --rm -v "${PWD}:/src:ro" python:3.12-slim sh /src/tools/pip_audit_docker.sh` |
| DAST (OWASP ZAP) | `tools\zap_scans.cmd full` / `tools\zap_scans.cmd api` (voir le fichier) |
| Rapport PDF | `python tools/generer_pdf.py` |

## 3. Architecture (en couches)

```
Navigateur ─► routes/pages.py (HTML) ─┐
Client API ─► routes/*.py (JSON) ─────┼─► services/ (règles métier, transactions) ─► models.py ─► PostgreSQL
                                      └─ security.py (JWT, rôles, CSRF, anti force brute) · services/audit.py
```
- `app/services/regles.py` : règles RM1–RM7 et workflow, en **fonctions pures** (testables sans BDD).
- `app/services/prets.py` : cas d'utilisation transactionnels (tout ou rien).
- `app/routes/pages.py` : interface web ; réutilise les mêmes fonctions métier que l'API.
- `app/main.py` : en-têtes de sécurité (CSP stricte), jeton CSRF, gestion des erreurs (aucune trace technique).

### Entités et relations
`Livre` N-N `Auteur` · `Livre` 1-N `Exemplaire` · `Utilisateur` 1-N `Pret` · `Exemplaire` 1-N `Pret` ·
`Pret` 1-1 `Penalite` · `Utilisateur` 1-N `Reservation` · `AuditLog`.

### Rôles
| Action | Admin | Bibliothécaire | Adhérent |
|---|---|---|---|
| Gérer les comptes, consulter le journal d'audit | ✔ | | |
| Gérer le catalogue, prêts, retours, pénalités ; tableau de bord | ✔ | ✔ | |
| Consulter le catalogue et les fiches livres | ✔ | ✔ | ✔ |
| Voir ses prêts, réserver un livre indisponible | | | ✔ |

## 4. Limites connues
Voir la section « Limites » du rapport final (recette SUS avec de vrais utilisateurs à réaliser par le groupe,
migrations Alembic, limiteur de connexion en mémoire par processus, etc.).

## 5. Dépannage

- Le port 8000 est déjà utilisé : définir `APP_PORT` dans le fichier `.env` (valeur par défaut : 8000), puis relancer `docker compose up --build`.
- Les comptes de démonstration sont absents : exécuter `python -m scripts.seed`.
- Sans `DATABASE_URL`, l'application utilise le fichier SQLite `bibliotheque.db` ; pour PostgreSQL, renseigner `DATABASE_URL` dans `.env`.
- Tests de performance (Locust) : utiliser `127.0.0.1` et non `localhost`.
- Le fichier `.env` doit être créé à partir de `.env.example` avant `docker compose up` (`copy .env.example .env`).
