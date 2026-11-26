"""Test de charge (ISO 25010 §6.2) – objectif : p95 < 500 ms avec 20 utilisateurs simultanés.

Pré-requis : application lancée avec ~10 000 livres, par exemple :
    $env:SEED_LIVRES=10000; $env:APP_PORT=8001; docker compose -p biblio-propre up -d --build

Lancer (20 utilisateurs, montée 5/s, 2 minutes) :
    locust -f tests/performance/locustfile.py --host http://localhost:8001 `
        -u 20 -r 5 -t 2m --headless --html reports/performance/locust.html --csv reports/performance/locust

Répartition : 16 adhérents (recherche, catalogue, consultation de leurs prêts)
              4 bibliothécaires (tableau de bord, recherche, création de prêts)
"""

import random

from locust import HttpUser, between, task

MOTS = ["Livre", "Python", "Roman", "Histoire", "Données", "Algo", "Test", "Voyage", "Mer", "Ville"]


class Adherent(HttpUser):
    weight = 4
    wait_time = between(1, 2)

    def on_start(self):
        n = random.randint(1, 20)  # noqa: S311
        self.client.post("/api/auth/login", name="POST /api/auth/login",
                         json={"email": f"adh{n}@biblio.tn", "mot_de_passe": "Adherent1234!"})

    @task(5)
    def rechercher_api(self):
        q = random.choice(MOTS)  # noqa: S311
        page = random.randint(1, 5)  # noqa: S311
        self.client.get(f"/api/livres?q={q}&page={page}&taille=20", name="GET /api/livres?q=[mot]")

    @task(2)
    def catalogue_html(self):
        q = random.choice(MOTS)  # noqa: S311
        self.client.get(f"/catalogue?q={q}", name="GET /catalogue?q=[mot] (page HTML)")

    @task(1)
    def mes_prets(self):
        self.client.get("/api/prets", name="GET /api/prets (adhérent)")


class Bibliothecaire(HttpUser):
    weight = 1
    wait_time = between(1, 3)

    def on_start(self):
        r = self.client.post("/api/auth/login", name="POST /api/auth/login",
                             json={"email": "biblio@biblio.tn", "mot_de_passe": "Biblio1234!"})
        self.client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"

    @task(3)
    def tableau_de_bord(self):
        self.client.get("/api/dashboard", name="GET /api/dashboard")

    @task(2)
    def rechercher(self):
        q = random.choice(MOTS)  # noqa: S311
        self.client.get(f"/api/livres?q={q}&disponible=true", name="GET /api/livres?disponible=true")

    @task(1)
    def creer_pret(self):
        # Un refus métier (RM1/RM4/RM5 -> 409) est un comportement CORRECT : il ne compte pas comme échec.
        corps = {"adherent_id": random.randint(3, 22), "exemplaire_id": random.randint(1, 20000)}  # noqa: S311
        with self.client.post("/api/prets", json=corps, name="POST /api/prets",
                              catch_response=True) as r:
            if r.status_code in (201, 404, 409):
                r.success()
            else:
                r.failure(f"code inattendu {r.status_code}")

    @task(1)
    def lister_prets(self):
        self.client.get("/api/prets?statut=EN_COURS", name="GET /api/prets?statut=EN_COURS")
