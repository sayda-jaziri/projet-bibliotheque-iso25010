"""Intégration : workflow des prêts, pénalités, réservations, tableau de bord."""

from datetime import date, timedelta

from app.models import Pret, StatutPret
from app.services import prets as service
from tests.conftest import creer_livre


def _emprunter(client, h, adherent_id, exemplaire_id):
    return client.post("/api/prets", headers=h,
                       json={"adherent_id": adherent_id, "exemplaire_id": exemplaire_id})


def _ex(livre):
    return livre.exemplaires[0].id


def test_emprunt_ok_rend_exemplaire_indisponible_et_journalise(client, h_biblio, h_admin, adherent, livres):
    r = _emprunter(client, h_biblio, adherent.id, _ex(livres[0]))
    assert r.status_code == 201
    pret = r.json()
    assert pret["statut"] == "EN_COURS"
    duree = date.fromisoformat(pret["date_retour_prevue"]) - date.fromisoformat(pret["date_emprunt"])
    assert duree == timedelta(days=14)

    ex = client.get(f"/api/livres/{livres[0].id}/exemplaires", headers=h_biblio).json()[0]
    assert ex["disponible"] is False
    assert len(client.get("/api/audit?action=PRET_CREE", headers=h_admin).json()) == 1


def test_RM1_quatrieme_pret_refuse(client, h_biblio, adherent, livres):
    for livre in livres[:3]:
        assert _emprunter(client, h_biblio, adherent.id, _ex(livre)).status_code == 201
    r = _emprunter(client, h_biblio, adherent.id, _ex(livres[3]))
    assert r.status_code == 409 and r.json()["code"] == "RM1"


def test_RM5_exemplaire_deja_prete(client, h_biblio, db, adherent, livres):
    from tests.conftest import Role, creer_utilisateur
    autre = creer_utilisateur(db, Role.ADHERENT, "autre@test.tn")
    assert _emprunter(client, h_biblio, adherent.id, _ex(livres[0])).status_code == 201
    r = _emprunter(client, h_biblio, autre.id, _ex(livres[0]))
    assert r.status_code == 409 and r.json()["code"] == "RM5"


def test_adherent_ne_peut_pas_creer_un_pret(client, h_adherent, adherent, livres):
    assert _emprunter(client, h_adherent, adherent.id, _ex(livres[0])).status_code == 403


def test_retour_dans_les_temps_sans_penalite(client, h_biblio, adherent, livres):
    pret = _emprunter(client, h_biblio, adherent.id, _ex(livres[0])).json()
    r = client.post(f"/api/prets/{pret['id']}/retour", headers=h_biblio)
    assert r.status_code == 200
    assert r.json()["statut"] == "RENDU" and r.json()["penalite"] is None


def test_RM2_RM3_RM4_retard_penalite_puis_blocage(db, client, h_biblio, biblio, adherent, livres):
    # Emprunt il y a 20 jours -> 6 jours de retard -> 3 DT
    il_y_a_20j = date.today() - timedelta(days=20)
    pret = service.emprunter(db, adherent.id, _ex(livres[0]), biblio, aujourd_hui=il_y_a_20j)

    r = client.post("/api/prets/retards", headers=h_biblio)
    assert r.json()["prets_passes_en_retard"] == 1
    assert client.get(f"/api/prets/{pret.id}", headers=h_biblio).json()["statut"] == "EN_RETARD"

    r = client.post(f"/api/prets/{pret.id}/retour", headers=h_biblio).json()
    assert r["statut"] == "RENDU"
    assert r["penalite"]["montant"] == 3.0 and r["penalite"]["payee"] is False

    # RM4 : nouvel emprunt bloqué tant que la pénalité n'est pas payée
    r = _emprunter(client, h_biblio, adherent.id, _ex(livres[1]))
    assert r.status_code == 409 and r.json()["code"] == "RM4"

    # WF2 : clôture impossible avant paiement
    assert client.post(f"/api/prets/{pret.id}/cloture", headers=h_biblio).json()["code"] == "WF2"

    penalite_id = client.get(f"/api/prets/{pret.id}", headers=h_biblio).json()["penalite"]["id"]
    assert client.post(f"/api/penalites/{penalite_id}/payer", headers=h_biblio).status_code == 200
    assert client.post(f"/api/prets/{pret.id}/cloture", headers=h_biblio).json()["statut"] == "CLOTURE"
    assert _emprunter(client, h_biblio, adherent.id, _ex(livres[1])).status_code == 201


def test_WF1_double_retour_interdit(client, h_biblio, adherent, livres):
    pret = _emprunter(client, h_biblio, adherent.id, _ex(livres[0])).json()
    client.post(f"/api/prets/{pret['id']}/retour", headers=h_biblio)
    r = client.post(f"/api/prets/{pret['id']}/retour", headers=h_biblio)
    assert r.status_code == 409 and r.json()["code"] == "WF1"


def test_WF1_cloture_directe_interdite(client, h_biblio, adherent, livres):
    pret = _emprunter(client, h_biblio, adherent.id, _ex(livres[0])).json()
    r = client.post(f"/api/prets/{pret['id']}/cloture", headers=h_biblio)
    assert r.status_code == 409 and r.json()["code"] == "WF1"


def test_adherent_ne_voit_que_ses_prets(client, db, h_biblio, h_adherent, adherent, livres):
    from tests.conftest import Role, creer_utilisateur, entetes
    autre = creer_utilisateur(db, Role.ADHERENT, "autre@test.tn")
    _emprunter(client, h_biblio, adherent.id, _ex(livres[0]))
    p2 = _emprunter(client, h_biblio, autre.id, _ex(livres[1])).json()
    mes_prets = client.get("/api/prets", headers=h_adherent).json()
    assert len(mes_prets) == 1 and mes_prets[0]["adherent_id"] == adherent.id
    assert client.get(f"/api/prets/{p2['id']}", headers=h_adherent).status_code == 404
    assert len(client.get("/api/prets", headers=entetes(autre)).json()) == 1


def test_RM7_reservation(client, db, h_biblio, h_adherent, adherent, livres):
    from tests.conftest import Role, creer_utilisateur
    # Livre disponible -> réservation refusée
    r = client.post("/api/reservations", headers=h_adherent, json={"livre_id": livres[0].id})
    assert r.status_code == 409 and r.json()["code"] == "RM7"

    # Un autre adhérent emprunte l'unique exemplaire -> réservation acceptée
    autre = creer_utilisateur(db, Role.ADHERENT, "autre@test.tn")
    _emprunter(client, h_biblio, autre.id, _ex(livres[0]))
    r = client.post("/api/reservations", headers=h_adherent, json={"livre_id": livres[0].id})
    assert r.status_code == 201 and r.json()["statut"] == "EN_ATTENTE"

    # Pas deux réservations en attente pour le même livre
    r2 = client.post("/api/reservations", headers=h_adherent, json={"livre_id": livres[0].id})
    assert r2.status_code == 409

    # Annulation
    r3 = client.delete(f"/api/reservations/{r.json()['id']}", headers=h_adherent)
    assert r3.json()["statut"] == "ANNULEE"


def test_reservation_satisfaite_a_l_emprunt(client, db, h_biblio, h_adherent, adherent):
    from tests.conftest import Role, creer_utilisateur
    livre = creer_livre(db, "9782253006329", "Unique", nb_exemplaires=1)
    autre = creer_utilisateur(db, Role.ADHERENT, "autre@test.tn")
    pret_autre = _emprunter(client, h_biblio, autre.id, livre.exemplaires[0].id).json()
    resa = client.post("/api/reservations", headers=h_adherent, json={"livre_id": livre.id}).json()
    client.post(f"/api/prets/{pret_autre['id']}/retour", headers=h_biblio)
    assert _emprunter(client, h_biblio, adherent.id, livre.exemplaires[0].id).status_code == 201
    statuts = {r["id"]: r["statut"] for r in client.get("/api/reservations", headers=h_adherent).json()}
    assert statuts[resa["id"]] == "SATISFAITE"


def test_dashboard_indicateurs(client, db, h_biblio, biblio, adherent, livres):
    service.emprunter(db, adherent.id, _ex(livres[0]), biblio,
                      aujourd_hui=date.today() - timedelta(days=30))
    _emprunter(client, h_biblio, adherent.id, _ex(livres[1]))
    client.post("/api/prets/retards", headers=h_biblio)

    d = client.get("/api/dashboard", headers=h_biblio).json()
    assert d["nb_livres"] == 5 and d["nb_adherents"] == 1
    assert d["prets_en_cours"] == 1 and d["prets_en_retard"] == 1
    assert d["taux_retard"] == 0.5
    assert len(d["top_livres"]) == 2

    # Filtre par période : seulement le prêt d'aujourd'hui
    d = client.get(f"/api/dashboard?debut={date.today().isoformat()}", headers=h_biblio).json()
    assert d["prets_periode"] == 1


def test_statut_en_base_coherent(db, biblio, adherent, livres):
    pret = service.emprunter(db, adherent.id, _ex(livres[0]), biblio)
    db.expire_all()
    assert db.get(Pret, pret.id).statut == StatutPret.EN_COURS
