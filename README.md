# Bibliothèque – projet qualité ISO/IEC 25010

Application de gestion de bibliothèque (catalogue, prêts, pénalités, réservations) développée
avec une stratégie de test multi-couches. Voir `docs/matrice_tracabilite.md`.

**Stack** : FastAPI · SQLAlchemy 2 · PostgreSQL (SQLite pour les tests) · Jinja2 · JWT (cookie HttpOnly) · bcrypt · Docker Compose.

## 1. Installation

### Option A – Docker (recommandée, reproductible)
Pré-requis : Docker Desktop.
```powershell
copy .env.example .env      # puis modifier les valeurs
docker compose up --build
```
Ouvrir http://localhost:8000 (pages) et http://localhost:8000/docs (API).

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

## 2. Lancer les tests et générer les preuves (`reports/`)

| Couche | Commande |
|---|---|
| Unitaires + intégration + fiabilité + couverture | `pytest --cov=app --cov-report=html:reports/coverage --html=reports/pytest.html --self-contained-html` |
| Unitaires seulement | `pytest tests/unit -v` |
| Qualité du code | `ruff check app tests scripts` |
| Complexité | `radon cc app -a -s > reports/complexite.txt` |
| SAST (TP2) | `bandit -r app -c pyproject.toml -f html -o reports/bandit.html` |
| SCA (TP2) | `pip-audit -r requirements.txt` |
| E2E + compatibilité | voir `tests/e2e/test_parcours.py` |
| API | voir `tests/api/README.md` |
| Performance | voir `tests/performance/locustfile.py` |
| DAST (TP3) | ZAP › Automated Scan › `http://localhost:8000` › Attack › Report HTML (`reports/zap_avant.html`, `reports/zap_apres.html`) |

## 3. Architecture (en couches)

```
routes/ (API + pages)  →  services/ (règles métier, transactions)  →  models.py (SQLAlchemy)  →  BDD
          │                      │
     security.py            audit.py (journal)
```
- `app/services/regles.py` : règles RM1–RM7 et workflow, en **fonctions pures** (testables sans BDD).
- `app/services/prets.py` : cas d'utilisation transactionnels (tout ou rien).
- `app/main.py` : en-têtes de sécurité, gestion des erreurs (aucune trace technique renvoyée).

### Entités et relations
`Livre` N-N `Auteur` · `Livre` 1-N `Exemplaire` · `Utilisateur` 1-N `Pret` · `Exemplaire` 1-N `Pret` ·
`Pret` 1-1 `Penalite` · `Utilisateur` 1-N `Reservation` · `AuditLog`.

### Rôles
| Action | Admin | Bibliothécaire | Adhérent |
|---|---|---|---|
| Gérer les comptes, voir l'audit | ✔ | | |
| Gérer le catalogue, prêts, retours, pénalités, tableau de bord | ✔ | ✔ | |
| Consulter le catalogue | ✔ | ✔ | ✔ |
| Voir ses prêts, réserver | | | ✔ |

## 4. Ce qui reste à faire (squelette)
- [ ] Pages HTML pour prêts, réservations, gestion du catalogue (aujourd'hui : API complète, pages = connexion, catalogue, tableau de bord)
- [ ] Limitation des tentatives de connexion (anti force brute)
- [ ] Migrations Alembic (aujourd'hui : `create_all` au démarrage)
- [ ] Collection Postman, tests Playwright à enrichir, exécution Locust et ZAP
- [ ] Recette utilisateur (SUS) et Lighthouse
- [ ] Remplir la matrice de traçabilité avec les résultats réels
