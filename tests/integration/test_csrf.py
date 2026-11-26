"""Protection anti-CSRF des formulaires HTML.

Correction de l'alerte ZAP 10202 « Absence of Anti-CSRF Tokens ».
"""

import pytest

from tests.conftest import MDP_TEST


def test_cookie_csrf_pose_httponly_samesite_strict(client):
    r = client.get("/connexion")
    cookie = r.headers["set-cookie"].lower()
    assert "csrf_token=" in cookie and "httponly" in cookie and "samesite=strict" in cookie


def test_formulaire_contient_le_jeton(client):
    r = client.get("/connexion")
    jeton = client.cookies["csrf_token"]
    assert f'name="csrf_token" value="{jeton}"' in r.text


def test_post_sans_jeton_refuse(client, adherent):
    client.get("/connexion")
    r = client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST}, sans_csrf=True)
    assert r.status_code == 403 and "CSRF" in r.text


def test_post_avec_faux_jeton_refuse(client, adherent):
    client.get("/connexion")
    r = client.post("/connexion", sans_csrf=True,
                    data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST, "csrf_token": "falsifie"})
    assert r.status_code == 403


def test_post_sans_cookie_refuse(client, adherent):
    """Attaque depuis un autre site : le navigateur n'envoie pas le cookie SameSite=Strict."""
    r = client.post("/connexion", sans_csrf=True,
                    data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST, "csrf_token": "x"})
    assert r.status_code == 403


@pytest.mark.parametrize("url", ["/prets/retards", "/admin/utilisateurs", "/livres/nouveau"])
def test_actions_sensibles_refusees_sans_jeton(client, biblio, url):
    client.post("/connexion", data={"email": "biblio@test.tn", "mot_de_passe": MDP_TEST})
    r = client.post(url, data={}, sans_csrf=True)
    assert r.status_code == 403


def test_post_avec_jeton_valide_accepte(client, adherent):
    r = client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST},
                    follow_redirects=False)
    assert r.status_code == 303


def test_api_json_non_concernee(client, adherent):
    """L'API JSON (jeton Bearer) n'utilise pas de formulaire : pas de jeton CSRF requis."""
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": MDP_TEST})
    assert r.status_code == 200
