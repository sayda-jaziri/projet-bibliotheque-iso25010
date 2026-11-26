"""Tests E2E (Playwright) – parcours utilisateurs réels dans le navigateur.

Pré-requis :
    pip install pytest-playwright
    playwright install chromium firefox
    docker compose up -d            (ou uvicorn app.main:app) + données de démo (scripts/seed.py)

Lancer (2 navigateurs = preuve de compatibilité ISO 25010 §6.3) :
    $env:E2E_BASE_URL="http://localhost:8000"
    pytest tests/e2e -m e2e --browser chromium --browser firefox
"""

import os

import pytest

pytest.importorskip("playwright")
BASE_URL = os.getenv("E2E_BASE_URL")
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not BASE_URL, reason="E2E_BASE_URL non défini (application non lancée)"),
]

# Comptes créés par scripts/seed.py
ADHERENT = ("adh1@biblio.tn", "Adherent1234!")
BIBLIO = ("biblio@biblio.tn", "Biblio1234!")


def _se_connecter(page, email, mdp):
    page.goto(f"{BASE_URL}/connexion")
    page.get_by_label("Adresse email").fill(email)
    page.get_by_label("Mot de passe").fill(mdp)
    page.get_by_role("button", name="Se connecter").click()


def test_adherent_recherche_un_livre(page):
    _se_connecter(page, *ADHERENT)
    page.wait_for_url("**/catalogue")
    page.get_by_label("Rechercher un titre ou un ISBN").fill("Livre 1")
    page.get_by_role("button", name="Rechercher").click()
    assert page.locator("#resume").is_visible()


def test_mauvais_mot_de_passe_affiche_erreur(page):
    _se_connecter(page, ADHERENT[0], "faux")
    assert page.get_by_role("alert").inner_text() == "Echec de connexion"


def test_adherent_refuse_sur_tableau_de_bord(page):
    _se_connecter(page, *ADHERENT)
    page.wait_for_url("**/catalogue")
    reponse = page.goto(f"{BASE_URL}/tableau-de-bord")
    assert reponse.status == 403


def test_bibliothecaire_voit_tableau_de_bord(page):
    _se_connecter(page, *BIBLIO)
    page.wait_for_url("**/catalogue")
    page.get_by_role("link", name="Tableau de bord").click()
    assert page.get_by_role("heading", name="Tableau de bord").is_visible()
