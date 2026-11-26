"""Régression du défaut trouvé par le scan ZAP de l'API : identifiant hors limites -> 500.

ZAP a envoyé GET /api/auteurs/2578570347654912503 (et livres, prêts) : PostgreSQL ne peut pas
représenter cette valeur en INTEGER -> erreur de base -> 500. Attendu : 422 (entrée invalide).
"""

import pytest

from tests.conftest import MDP_TEST

ENORME = 2578570347654912503  # valeur réellement envoyée par ZAP
LIMITE = 2_147_483_647  # INTEGER max PostgreSQL


@pytest.mark.parametrize("url", [
    f"/api/auteurs/{ENORME}", f"/api/livres/{ENORME}", f"/api/prets/{ENORME}",
    f"/api/utilisateurs/{ENORME}", f"/api/livres/{ENORME}/exemplaires", "/api/livres/0", "/api/prets/-1",
])
def test_identifiant_hors_limites_refuse_422(client, h_admin, url):
    r = client.get(url, headers=h_admin)
    assert r.status_code == 422


def test_identifiant_a_la_limite_accepte_404(client, h_admin):
    assert client.get(f"/api/livres/{LIMITE}", headers=h_admin).status_code == 404
    assert client.get(f"/api/livres/{LIMITE + 1}", headers=h_admin).status_code == 422


def test_corps_json_identifiant_hors_limites_422(client, h_biblio):
    r = client.post("/api/prets", headers=h_biblio, json={"adherent_id": ENORME, "exemplaire_id": 1})
    assert r.status_code == 422


def test_formulaire_identifiant_hors_limites_422(client, biblio):
    client.post("/connexion", data={"email": "biblio@test.tn", "mot_de_passe": MDP_TEST})
    r = client.post("/prets", data={"adherent_id": ENORME, "exemplaire_id": 1})
    assert r.status_code == 422
    assert client.get(f"/livres/{ENORME}").status_code == 422


def test_filet_de_securite_overflow_renvoie_422(client, h_admin, monkeypatch):
    """Même si une valeur échappait à la validation, la réponse resterait 422 et jamais 500."""
    def trop_grand(*args, **kwargs):
        raise OverflowError("Python int too large to convert to SQLite INTEGER")

    monkeypatch.setattr("app.routes.catalogue.select", trop_grand)
    r = client.get("/api/livres", headers=h_admin)
    assert r.status_code == 422 and "SQLite" not in r.text
