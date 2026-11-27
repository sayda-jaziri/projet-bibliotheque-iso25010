"""Configuration des tests E2E Playwright (application réellement lancée, navigateur réel).

    $env:E2E_BASE_URL="http://localhost:8001"
    pytest tests/e2e -m e2e --browser-channel msedge
    pytest tests/e2e -m e2e --browser-channel chrome      (compatibilité)
"""

import os
import time
from pathlib import Path

import pytest

BASE_URL = os.getenv("E2E_BASE_URL")
CAPTURES = Path(__file__).resolve().parents[2] / "reports" / "screenshots"

# Comptes créés par scripts/seed.py (valeurs de test)
ADMIN = ("admin@biblio.tn", "Admin1234!")
BIBLIO = ("biblio@biblio.tn", "Biblio1234!")
ADHERENT = ("adh1@biblio.tn", "Adherent1234!")


@pytest.fixture
def capture(browser_channel, browser_name):
    """capture(page, "nom") -> reports/screenshots/<dossier>/e2e_<navigateur>_<nom>.png"""
    dossier = os.getenv("E2E_DOSSIER", "01_fonctionnel")
    navigateur = browser_channel or browser_name

    def _capturer(page, nom: str, pleine: bool = False):
        chemin = CAPTURES / dossier / f"e2e_{navigateur}_{nom}.png"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        page.wait_for_timeout(900)  # fin des animations d'apparition : capture lisible
        page.screenshot(path=str(chemin), full_page=pleine)
        return chemin

    return _capturer


@pytest.fixture
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1366, "height": 800}, "locale": "fr-FR"}


def se_connecter(page, email: str, mdp: str):
    page.goto(f"{BASE_URL}/connexion")
    page.get_by_label("Adresse email").fill(email)
    page.get_by_label("Mot de passe").fill(mdp)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_load_state("networkidle")


def isbn_unique() -> str:
    from app.services.regles import cle_isbn13

    base = "979" + str(time.time_ns())[-9:]
    return base + cle_isbn13(base)
