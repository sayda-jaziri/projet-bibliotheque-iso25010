"""Intégration API <-> base : CRUD livres/auteurs/exemplaires et recherche paginée."""


def _creer_livre(client, h, isbn="9782070360024", titre="L'Étranger", auteur_ids=None):
    return client.post("/api/livres", headers=h, json={
        "isbn": isbn, "titre": titre, "categorie": "Roman", "annee": 1942,
        "auteur_ids": auteur_ids or [],
    })


def test_crud_complet_livre(client, h_biblio):
    auteur = client.post("/api/auteurs", headers=h_biblio, json={"nom": "Albert Camus"}).json()

    r = _creer_livre(client, h_biblio, auteur_ids=[auteur["id"]])
    assert r.status_code == 201
    livre = r.json()
    assert livre["auteurs"][0]["nom"] == "Albert Camus"

    assert client.get(f"/api/livres/{livre['id']}", headers=h_biblio).status_code == 200

    r = client.put(f"/api/livres/{livre['id']}", headers=h_biblio, json={
        "isbn": "9782070360024", "titre": "L'Étranger (poche)", "categorie": "Roman",
        "auteur_ids": [auteur["id"]],
    })
    assert r.status_code == 200 and r.json()["titre"] == "L'Étranger (poche)"

    assert client.delete(f"/api/livres/{livre['id']}", headers=h_biblio).status_code == 204
    assert client.get(f"/api/livres/{livre['id']}", headers=h_biblio).status_code == 404


def test_RM6_isbn_duplique_refuse(client, h_biblio):
    assert _creer_livre(client, h_biblio).status_code == 201
    r = _creer_livre(client, h_biblio, titre="Autre")
    assert r.status_code == 409 and r.json()["code"] == "RM6"


def test_RM6_isbn_invalide_refuse(client, h_biblio):
    r = _creer_livre(client, h_biblio, isbn="9782070360025")
    assert r.status_code == 409 and r.json()["code"] == "RM6"


def test_validation_entree_422(client, h_biblio):
    r = client.post("/api/livres", headers=h_biblio, json={"isbn": "1", "titre": ""})
    assert r.status_code == 422


def test_auteur_inexistant_404(client, h_biblio):
    assert _creer_livre(client, h_biblio, auteur_ids=[999]).status_code == 404


def test_crud_auteur(client, h_biblio):
    a = client.post("/api/auteurs", headers=h_biblio, json={"nom": "Victor Hugo"}).json()
    r = client.put(f"/api/auteurs/{a['id']}", headers=h_biblio, json={"nom": "V. Hugo"})
    assert r.json()["nom"] == "V. Hugo"
    assert client.delete(f"/api/auteurs/{a['id']}", headers=h_biblio).status_code == 204
    assert client.get(f"/api/auteurs/{a['id']}", headers=h_biblio).status_code == 404


def test_exemplaires(client, h_biblio):
    livre = _creer_livre(client, h_biblio).json()
    r = client.post(f"/api/livres/{livre['id']}/exemplaires", headers=h_biblio, json={"code": "EX-1"})
    assert r.status_code == 201
    liste = client.get(f"/api/livres/{livre['id']}/exemplaires", headers=h_biblio).json()
    assert len(liste) == 1 and liste[0]["disponible"] is True
    r = client.post(f"/api/livres/{livre['id']}/exemplaires", headers=h_biblio, json={"code": "EX-1"})
    assert r.status_code == 409


def test_recherche_pagination_et_filtres(client, h_adherent, livres):
    r = client.get("/api/livres?page=1&taille=2", headers=h_adherent).json()
    assert r["total"] == 5 and len(r["items"]) == 2

    r = client.get("/api/livres?q=Livre 3", headers=h_adherent).json()
    assert r["total"] == 1 and r["items"][0]["titre"] == "Livre 3"

    r = client.get("/api/livres?q=9782070360024", headers=h_adherent).json()
    assert r["total"] == 1

    r = client.get("/api/livres?disponible=true", headers=h_adherent).json()
    assert r["total"] == 5


def test_recherche_injection_sql_inoffensive(client, h_adherent, livres):
    """TP3 test D05 : le texte est traité comme du texte, pas comme du SQL."""
    r = client.get("/api/livres", params={"q": "' OR 1=1 --"}, headers=h_adherent)
    assert r.status_code == 200 and r.json()["total"] == 0


def test_taille_de_page_bornee(client, h_adherent):
    assert client.get("/api/livres?taille=1000", headers=h_adherent).status_code == 422


def test_audit_creation_livre(client, h_biblio, h_admin):
    _creer_livre(client, h_biblio)
    audit = client.get("/api/audit?action=LIVRE_CREE", headers=h_admin).json()
    assert len(audit) == 1
