"""Diagnostic de performance du login (bcrypt) : séquentiel vs concurrent.

Usage : python tools/mesure_login.py --url http://localhost:8001
"""

import argparse
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

CORPS = {"email": "biblio@biblio.tn", "mot_de_passe": "Biblio1234!"}


def un_login(url: str) -> float:
    debut = time.perf_counter()
    r = httpx.post(f"{url}/api/auth/login", json=CORPS, timeout=30)
    r.raise_for_status()
    return (time.perf_counter() - debut) * 1000


def resume(nom: str, mesures: list[float]) -> None:
    print(f"{nom:<38} n={len(mesures):<3} min={min(mesures):7.0f} ms"
          f"  médiane={statistics.median(mesures):7.0f} ms  max={max(mesures):7.0f} ms")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8001")
    url = p.parse_args().url
    un_login(url)  # échauffement
    resume("Login séquentiel (1 à la fois)", [un_login(url) for _ in range(10)])
    for n in (5, 20):
        with ThreadPoolExecutor(max_workers=n) as ex:
            resume(f"Login concurrent ({n} simultanés)", list(ex.map(lambda _: un_login(url), range(n))))
    debut = time.perf_counter()
    httpx.get(f"{url}/health")
    print(f"Référence : GET /health = {(time.perf_counter() - debut) * 1000:.0f} ms")


if __name__ == "__main__":
    main()
