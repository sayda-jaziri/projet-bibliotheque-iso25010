"""Tests de fiabilité (ISO 25010 §6.5) : pas de perte ni d'incohérence de données en cas d'erreur."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import AuditLog, Exemplaire, Pret
from app.services import audit
from app.services import prets as service


def test_panne_pendant_emprunt_rollback_complet(db, biblio, adherent, livres, monkeypatch):
    """Une panne au milieu de la transaction ne doit laisser AUCUNE trace partielle."""
    exemplaire_id = livres[0].exemplaires[0].id

    def panne(*args, **kwargs):
        raise RuntimeError("Panne simulée pendant l'écriture du journal")

    monkeypatch.setattr(audit, "journaliser", panne)
    with pytest.raises(RuntimeError):
        service.emprunter(db, adherent.id, exemplaire_id, biblio)

    db.expire_all()
    assert db.scalar(select(func.count(Pret.id))) == 0
    assert db.get(Exemplaire, exemplaire_id).disponible is True
    assert db.scalar(select(func.count(AuditLog.id))) == 0


def test_reprise_apres_panne(db, biblio, adherent, livres, monkeypatch):
    """Après une panne, l'opération rejouée réussit normalement."""
    exemplaire_id = livres[0].exemplaires[0].id
    original = audit.journaliser
    monkeypatch.setattr(audit, "journaliser", lambda *a, **k: (_ for _ in ()).throw(RuntimeError()))
    with pytest.raises(RuntimeError):
        service.emprunter(db, adherent.id, exemplaire_id, biblio)
    monkeypatch.setattr(audit, "journaliser", original)

    pret = service.emprunter(db, adherent.id, exemplaire_id, biblio)
    assert pret.id is not None


def test_erreur_inattendue_renvoie_500_generique(biblio, adherent, livres, monkeypatch):
    """Une erreur interne renvoie un message neutre, sans détail technique."""
    from tests.conftest import entetes

    monkeypatch.setattr(audit, "journaliser", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("secret")))
    with TestClient(app, raise_server_exceptions=False) as client:
        r = client.post("/api/prets", headers=entetes(biblio),
                        json={"adherent_id": adherent.id, "exemplaire_id": livres[0].exemplaires[0].id})
    assert r.status_code == 500
    assert r.json() == {"detail": "Erreur interne du serveur"}


def test_base_indisponible_renvoie_503(biblio, monkeypatch):
    """Panne de la base (connexion perdue) : 503 + Retry-After, jamais de trace technique."""
    from sqlalchemy.exc import OperationalError

    from tests.conftest import entetes

    def base_en_panne(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    h = entetes(biblio)
    with TestClient(app, raise_server_exceptions=False) as client:
        # La requête SQL de la recherche échoue comme si PostgreSQL était arrêté
        monkeypatch.setattr("app.routes.catalogue.select", base_en_panne)
        r = client.get("/api/livres", headers=h)
    assert r.status_code == 503
    assert r.json() == {"detail": "Service temporairement indisponible"}
    assert r.headers["retry-after"] == "5"
    assert "connection refused" not in r.text


def test_emprunts_repetes_meme_exemplaire_un_seul_reussit(db, biblio, adherent, livres):
    """Rejeu (double clic, requête répétée) : un seul prêt créé (RM5)."""
    from app.services.erreurs import RegleMetierError

    exemplaire_id = livres[0].exemplaires[0].id
    service.emprunter(db, adherent.id, exemplaire_id, biblio)
    for _ in range(5):
        with pytest.raises(RegleMetierError):
            service.emprunter(db, adherent.id, exemplaire_id, biblio)
    assert db.scalar(select(func.count(Pret.id))) == 1


def test_entrees_invalides_jamais_500(client, h_biblio):
    for corps in ({}, {"adherent_id": "x"}, {"adherent_id": 1, "exemplaire_id": 999999}):
        r = client.post("/api/prets", headers=h_biblio, json=corps)
        assert r.status_code in (404, 422), corps
    r = client.post("/api/prets", headers={**h_biblio, "Content-Type": "application/json"},
                    content="{json cassé")
    assert r.status_code == 422
