"""Test de fiabilité RÉEL sur l'environnement Docker (ISO 25010 – Fiabilité : tolérance aux pannes,
récupérabilité, persistance des données).

Scénario :
  1. Créer une donnée témoin (un livre) via l'API.
  2. ARRÊTER PostgreSQL pendant que l'application tourne -> l'API doit répondre 503 propre (pas de crash,
     pas de trace technique) et le conteneur applicatif doit rester en marche.
  3. REDÉMARRER PostgreSQL -> l'application doit se reconnecter seule (pool_pre_ping) et la donnée témoin
     doit toujours exister (volume persistant).
  4. REDÉMARRER le conteneur applicatif -> connexion et donnée témoin toujours disponibles.

Usage : python tools/fiabilite_docker.py --url http://localhost:8001 --projet biblio-propre
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # pour importer app.services.regles

ok_global = True


def etape(nom: str, condition: bool, detail: str = "") -> None:
    global ok_global
    ok_global &= condition
    print(f"  [{'PASS' if condition else 'FAIL'}] {nom}" + (f" -> {detail}" if detail else ""))


def docker(projet: str, *args: str) -> str:
    r = subprocess.run(["docker", "compose", "-p", projet, *args],  # noqa: S603,S607
                       capture_output=True, text=True, check=False)
    return (r.stdout + r.stderr).strip()


def attendre(url: str, cond, delai: int = 90) -> float:
    debut = time.monotonic()
    while time.monotonic() - debut < delai:
        try:
            if cond(httpx.get(url, timeout=3)):
                return time.monotonic() - debut
        except httpx.HTTPError:
            pass
        time.sleep(1)
    return -1


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8001")
    p.add_argument("--projet", default="biblio-propre")
    a = p.parse_args()

    def connexion() -> httpx.Client:
        c = httpx.Client(base_url=a.url, timeout=10)
        r = c.post("/api/auth/login", json={"email": "biblio@biblio.tn", "mot_de_passe": "Biblio1234!"})
        r.raise_for_status()
        c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        return c

    print("1. Donnée témoin")
    c = connexion()
    from app.services.regles import cle_isbn13
    base = "979" + str(time.time_ns())[-9:]
    isbn = base + cle_isbn13(base)
    r = c.post("/api/livres", json={"isbn": isbn, "titre": "Témoin fiabilité", "categorie": "Test"})
    etape("livre témoin créé", r.status_code == 201, f"HTTP {r.status_code}, isbn={isbn}")
    livre_id = r.json()["id"]

    print("2. Panne : arrêt de PostgreSQL")
    print("   $ docker compose stop db ->", docker(a.projet, "stop", "db").splitlines()[-1])
    r = c.get(f"/api/livres/{livre_id}")
    etape("API répond 503 (pas de crash)", r.status_code == 503, f"HTTP {r.status_code} {r.text}")
    etape("aucune trace technique", "Traceback" not in r.text and "psycopg" not in r.text.lower())
    etape("en-tête Retry-After présent", r.headers.get("retry-after") == "5")
    h = httpx.get(f"{a.url}/health", timeout=5)
    etape("processus applicatif toujours vivant (/health)", h.status_code == 200, f"HTTP {h.status_code}")
    etat = docker(a.projet, "ps", "app", "--format", "{{.Status}}")
    etape("conteneur app toujours « Up »", etat.startswith("Up"), etat)

    print("3. Reprise : redémarrage de PostgreSQL")
    print("   $ docker compose start db ->", docker(a.projet, "start", "db").splitlines()[-1])
    delai = attendre(f"{a.url}/api/livres/{livre_id}", lambda x: x.status_code in (200, 401),
                     delai=90)
    r = c.get(f"/api/livres/{livre_id}")
    etape("reconnexion automatique à la base", r.status_code == 200,
          f"HTTP {r.status_code} après {delai:.0f} s")
    etape("donnée témoin conservée (aucune perte)", r.status_code == 200 and r.json()["isbn"] == isbn)

    print("4. Redémarrage du conteneur applicatif")
    print("   $ docker compose restart app ->", docker(a.projet, "restart", "app").splitlines()[-1])
    delai = attendre(f"{a.url}/health", lambda x: x.status_code == 200)
    etape("application de nouveau disponible", delai >= 0, f"en {delai:.0f} s")
    c = connexion()
    r = c.get(f"/api/livres/{livre_id}")
    etape("connexion + donnée témoin après redémarrage", r.status_code == 200 and r.json()["isbn"] == isbn,
          f"HTTP {r.status_code}")

    print(f"\nRÉSULTAT GLOBAL : {'RÉUSSI' if ok_global else 'ÉCHEC'}")
    return 0 if ok_global else 1


if __name__ == "__main__":
    sys.exit(main())
