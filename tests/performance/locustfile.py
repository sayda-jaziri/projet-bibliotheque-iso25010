"""Test de charge (ISO 25010 §6.2) – objectif : p95 < 500 ms avec 20 utilisateurs simultanés.

Pré-requis : pip install locust ; application lancée avec ~10 000 livres :
    python -m scripts.seed --livres 10000

Lancer :
    locust -f tests/performance/locustfile.py --host http://localhost:8000 \
        -u 20 -r 5 -t 2m --headless --html reports/locust.html
"""

import random

from locust import HttpUser, between, task

MOTS = ["Livre", "Python", "Roman", "Histoire", "Données", "Algo", "Test"]


class Adherent(HttpUser):
    wait_time = between(1, 2)

    def on_start(self):
        n = random.randint(1, 20)  # noqa: S311
        self.client.post("/api/auth/login",
                         json={"email": f"adh{n}@biblio.tn", "mot_de_passe": "Adherent1234!"})

    @task(4)
    def rechercher(self):
        q = random.choice(MOTS)  # noqa: S311
        self.client.get(f"/api/livres?q={q}&page=1&taille=20", name="/api/livres?q=[mot]")

    @task(1)
    def mes_prets(self):
        self.client.get("/api/prets")


class Bibliothecaire(HttpUser):
    wait_time = between(2, 4)
    weight = 1

    def on_start(self):
        self.client.post("/api/auth/login",
                         json={"email": "biblio@biblio.tn", "mot_de_passe": "Biblio1234!"})

    @task
    def tableau_de_bord(self):
        self.client.get("/api/dashboard")
