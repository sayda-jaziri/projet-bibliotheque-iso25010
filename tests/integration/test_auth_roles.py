"""Intégration : authentification et contrôle d'accès par rôle (ISO 25010 : Sécurité)."""

from tests.conftest import MDP_TEST


def test_login_ok_renvoie_token_et_cookie_protege(client, adherent):
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": MDP_TEST})
    assert r.status_code == 200
    assert r.json()["role"] == "ADHERENT"
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie  # TP3 test D07


def test_login_mauvais_mot_de_passe(client, adherent):
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": "faux"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Identifiants invalides"


def test_login_injection_sql_refusee(client, adherent):
    """TP3 test D04 : ' OR '1'='1 ne doit pas permettre de se connecter."""
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": "' OR '1'='1"})
    assert r.status_code == 401


def test_login_email_inconnu_meme_message(client):
    r = client.post("/api/auth/login", json={"email": "x@test.tn", "mot_de_passe": "abc"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Identifiants invalides"


def test_acces_sans_token_401(client):
    assert client.get("/api/livres").status_code == 401


def test_token_falsifie_401(client):
    r = client.get("/api/livres", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


def test_me(client, adherent, h_adherent):
    r = client.get("/api/auth/me", headers=h_adherent)
    assert r.status_code == 200 and r.json()["email"] == "adh@test.tn"


def test_adherent_ne_peut_pas_creer_de_livre(client, h_adherent):
    r = client.post("/api/livres", headers=h_adherent,
                    json={"isbn": "9782070360024", "titre": "X", "categorie": "Roman"})
    assert r.status_code == 403


def test_bibliothecaire_ne_peut_pas_gerer_les_comptes(client, h_biblio):
    assert client.get("/api/utilisateurs", headers=h_biblio).status_code == 403


def test_seul_admin_voit_audit(client, h_admin, h_biblio, h_adherent):
    assert client.get("/api/audit", headers=h_admin).status_code == 200
    assert client.get("/api/audit", headers=h_biblio).status_code == 403
    assert client.get("/api/audit", headers=h_adherent).status_code == 403


def test_adherent_pas_acces_dashboard(client, h_adherent):
    assert client.get("/api/dashboard", headers=h_adherent).status_code == 403


def test_admin_cree_utilisateur_et_email_unique(client, h_admin):
    corps = {"email": "nouveau@test.tn", "nom": "Nouveau", "mot_de_passe": "Secret123!"}
    assert client.post("/api/utilisateurs", headers=h_admin, json=corps).status_code == 201
    r = client.post("/api/utilisateurs", headers=h_admin, json=corps)
    assert r.status_code == 409 and r.json()["code"] == "RM6"


def test_changement_de_role_journalise(client, h_admin, adherent):
    r = client.patch(f"/api/utilisateurs/{adherent.id}/role", headers=h_admin,
                     json={"role": "BIBLIOTHECAIRE"})
    assert r.status_code == 200
    audit = client.get("/api/audit?action=ROLE_MODIFIE", headers=h_admin).json()
    assert len(audit) == 1 and audit[0]["entite_id"] == adherent.id


def test_utilisateur_desactive_ne_peut_plus_se_connecter(client, h_admin, adherent):
    assert client.delete(f"/api/utilisateurs/{adherent.id}", headers=h_admin).status_code == 204
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": MDP_TEST})
    assert r.status_code == 401
