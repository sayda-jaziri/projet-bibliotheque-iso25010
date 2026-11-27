"""Intégration des pages HTML : chaque parcours de l'interface passe par les vraies règles métier."""

import pytest

from app.models import Auteur, Pret, Role, StatutPret
from tests.conftest import MDP_TEST, creer_livre, creer_utilisateur


def connecter(client, email):
    r = client.post("/connexion", data={"email": email, "mot_de_passe": MDP_TEST}, follow_redirects=False)
    assert r.status_code == 303
    return r


# ------------------------------------------------------------------ connexion / déconnexion
def test_connexion_redirige_selon_le_role(client, biblio, adherent):
    assert connecter(client, "biblio@test.tn").headers["location"] == "/tableau-de-bord"
    client.get("/deconnexion")
    assert connecter(client, "adh@test.tn").headers["location"] == "/catalogue"


def test_deconnexion_supprime_la_session(client, adherent):
    connecter(client, "adh@test.tn")
    assert client.get("/catalogue").status_code == 200
    r = client.get("/deconnexion", follow_redirects=False)
    assert r.status_code == 303 and 'access_token=""' in r.headers["set-cookie"]
    client.cookies.clear()
    assert client.get("/catalogue", follow_redirects=False).status_code == 303


# ------------------------------------------------------------------ anti force brute
def test_SEC_blocage_apres_5_echecs_api(client, adherent):
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": "faux"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", json={"email": "adh@test.tn", "mot_de_passe": MDP_TEST})
    assert r.status_code == 429  # même le bon mot de passe est refusé pendant le blocage


def test_SEC_blocage_formulaire_et_audit(client, adherent, h_admin):
    for _ in range(5):
        client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": "faux"})
    r = client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": "faux"})
    assert r.status_code == 429 and "Trop de tentatives" in r.text
    audit = client.get("/api/audit?action=CONNEXION_BLOQUEE", headers=h_admin).json()
    assert len(audit) == 1


def test_SEC_succes_reinitialise_le_compteur(client, adherent):
    faux = {"email": "adh@test.tn", "mot_de_passe": "faux"}
    bon = {"email": "adh@test.tn", "mot_de_passe": MDP_TEST}
    for _ in range(4):
        client.post("/api/auth/login", json=faux)
    assert client.post("/api/auth/login", json=bon).status_code == 200
    for _ in range(4):
        client.post("/api/auth/login", json=faux)
    assert client.post("/api/auth/login", json=bon).status_code == 200


# ------------------------------------------------------------------ livres
def test_catalogue_filtre_categorie_auteur_disponibilite_et_pagination(client, db, adherent, livres):
    connecter(client, "adh@test.tn")
    auteur = Auteur(nom="Auteur Commun")
    db.add(auteur)
    for livre in livres:
        livre.categorie = "Roman"
        livre.auteurs = [auteur]
    livres[0].exemplaires[0].disponible = False
    db.commit()
    page = client.get("/catalogue", params={
        "categorie": "Roman", "auteur": "Commun", "disponible": "true",
    })
    assert page.status_code == 200
    assert "name=\"categorie\"" in page.text and "Auteur Commun" in page.text
    assert 'value="true" selected' in page.text
    assert "Livre 0" not in page.text


def test_bibliothecaire_cree_modifie_supprime_un_livre(client, biblio, db):
    connecter(client, "biblio@test.tn")
    assert client.get("/livres/nouveau").status_code == 200
    r = client.post("/livres/nouveau", data={
        "isbn": "978-2-07-036002-4", "titre": "L'Étranger", "categorie": "Roman", "annee": "1942",
        "nouvel_auteur": "Albert Camus",
    }, follow_redirects=False)
    assert r.status_code == 303 and "ok=livre_cree" in r.headers["location"]
    fiche = client.get(r.headers["location"])
    assert "L&#39;Étranger" in fiche.text and "Albert Camus" in fiche.text and "Livre créé." in fiche.text

    livre_id = int(r.headers["location"].split("/")[2].split("?")[0])
    r = client.post(f"/livres/{livre_id}/modifier", data={
        "isbn": "9782070360024", "titre": "L'Étranger (poche)", "categorie": "Roman", "annee": "",
    }, follow_redirects=True)
    assert "L&#39;Étranger (poche)" in r.text

    r = client.post(f"/livres/{livre_id}/supprimer", follow_redirects=False)
    assert r.headers["location"] == "/catalogue?ok=livre_supprime"
    assert client.get(f"/livres/{livre_id}").status_code == 404


def test_formulaire_livre_isbn_invalide_affiche_erreur(client, biblio):
    connecter(client, "biblio@test.tn")
    r = client.post("/livres/nouveau", data={"isbn": "9782070360025", "titre": "X", "categorie": "Roman"})
    assert r.status_code == 409 and "RM6" in r.text


def test_formulaire_livre_annee_invalide(client, biblio):
    connecter(client, "biblio@test.tn")
    r = client.post("/livres/nouveau", data={"isbn": "9782070360024", "titre": "X", "categorie": "Roman",
                                             "annee": "abcd"})
    assert r.status_code == 409 and "Année invalide" in r.text


def test_ajout_exemplaire_par_formulaire(client, biblio, livres):
    connecter(client, "biblio@test.tn")
    r = client.post(f"/livres/{livres[0].id}/exemplaires", data={"code": "EX-NOUVEAU"}, follow_redirects=True)
    assert "EX-NOUVEAU" in r.text and "Exemplaire ajouté." in r.text


def test_adherent_ne_peut_pas_creer_de_livre_par_page(client, adherent):
    connecter(client, "adh@test.tn")
    assert client.get("/livres/nouveau").status_code == 403
    r = client.post("/livres/nouveau", data={"isbn": "9782070360024", "titre": "X", "categorie": "Roman"})
    assert r.status_code == 403


# ------------------------------------------------------------------ prêts (workflow complet via l'interface)
def test_workflow_pret_complet_par_les_pages(client, db, biblio, adherent, livres):
    connecter(client, "biblio@test.tn")
    ex = livres[0].exemplaires[0]
    fiche = client.get(f"/livres/{livres[0].id}")
    assert "Prêter" in fiche.text and "Ali" in fiche.text

    r = client.post("/prets", data={"adherent_id": adherent.id, "exemplaire_id": ex.id},
                    follow_redirects=True)
    assert "Prêt enregistré." in r.text and "EN_COURS" in r.text
    pret = db.query(Pret).one()

    # Retour en retard -> pénalité, puis encaissement, puis clôture
    db.refresh(pret)
    pret.date_retour_prevue = pret.date_retour_prevue.replace(year=pret.date_retour_prevue.year - 1)
    db.commit()
    r = client.post(f"/prets/{pret.id}/retour", follow_redirects=True)
    assert "Retour enregistré." in r.text and "20.0 DT" in r.text  # plafond RM3

    r = client.post(f"/prets/{pret.id}/cloture")
    assert r.status_code == 409 and "WF2" in r.text  # pénalité non payée

    db.refresh(pret)
    client.post(f"/penalites/{pret.penalite.id}/payer")
    r = client.post(f"/prets/{pret.id}/cloture", follow_redirects=True)
    assert "Prêt clôturé." in r.text
    db.refresh(pret)
    assert pret.statut == StatutPret.CLOTURE


def test_ZAP_pret_refuse_pendant_suppression_concurrente_pas_de_500(client, db, biblio, livres, monkeypatch):
    """Régression du défaut trouvé par ZAP (full scan) : POST /prets -> 500 ObjectDeletedError.

    Reproduction : pendant la demande de prêt (adhérent invalide), l'exemplaire est supprimé par une
    autre requête (le scan supprimait des livres en parallèle). La page doit répondre proprement.
    """
    from app.database import SessionLocal
    from app.models import Exemplaire
    from app.routes import pages
    from app.services.erreurs import IntrouvableError

    ex_id = livres[0].exemplaires[0].id

    def emprunter_concurrent(session, adherent_id, exemplaire_id, acteur):
        with SessionLocal() as autre:  # suppression concurrente, validée par une autre session
            autre.delete(autre.get(Exemplaire, exemplaire_id))
            autre.commit()
        session.rollback()
        raise IntrouvableError("Adhérent introuvable")

    monkeypatch.setattr(pages.service_prets, "emprunter", emprunter_concurrent)
    connecter(client, "biblio@test.tn")
    r = client.post("/prets", data={"adherent_id": 999999, "exemplaire_id": ex_id})
    assert r.status_code == 404
    assert "Adhérent introuvable" in r.text


@pytest.mark.parametrize("code", ["/exemplaires", "\\exemplaires", "../../etc/passwd", "EX 1", "<b>x</b>"])
def test_ZAP_code_exemplaire_refuse_caracteres_dangereux(client, biblio, livres, code):
    """Durcissement suite à l'alerte ZAP « Path Traversal » : le code n'accepte que [A-Za-z0-9_-]."""
    connecter(client, "biblio@test.tn")
    r = client.post(f"/livres/{livres[0].id}/exemplaires", data={"code": code})
    assert r.status_code == 422 and "Données invalides" in r.text


def test_ZAP_statut_inconnu_sans_acces_fichier(client, biblio):
    """Alerte ZAP « Path Traversal » sur ?statut= : la valeur n'est jamais utilisée comme chemin."""
    connecter(client, "biblio@test.tn")
    r = client.get("/prets", params={"statut": "../../etc/passwd"})  # ignoré : valeur hors liste
    assert r.status_code == 200 and "root:" not in r.text
    r = client.get("/prets", params={"statut": "../../../../etc/passwd"})  # > 20 caractères : refusé
    assert r.status_code == 422 and "root:" not in r.text


def test_pret_refuse_affiche_regle_sur_la_fiche(client, db, biblio, adherent, livres):
    connecter(client, "biblio@test.tn")
    for livre in livres[:3]:
        client.post("/prets", data={"adherent_id": adherent.id, "exemplaire_id": livre.exemplaires[0].id})
    r = client.post("/prets", data={"adherent_id": adherent.id, "exemplaire_id": livres[3].exemplaires[0].id})
    assert r.status_code == 409 and "RM1" in r.text


def test_maj_retards_par_page(client, biblio):
    connecter(client, "biblio@test.tn")
    r = client.post("/prets/retards", follow_redirects=True)
    assert "Statuts de retard mis à jour." in r.text


def test_filtre_statut_prets(client, biblio, adherent, livres):
    connecter(client, "biblio@test.tn")
    client.post("/prets", data={"adherent_id": adherent.id, "exemplaire_id": livres[0].exemplaires[0].id})
    assert "Livre 0" in client.get("/prets?statut=EN_COURS").text
    assert "Livre 0" not in client.get("/prets?statut=CLOTURE").text
    assert client.get("/prets?statut=nimporte").status_code == 200  # valeur inconnue ignorée


def test_adherent_voit_ses_prets_sans_actions(client, db, biblio, adherent, livres):
    from app.services import prets as service
    service.emprunter(db, adherent.id, livres[0].exemplaires[0].id, biblio)
    connecter(client, "adh@test.tn")
    page = client.get("/prets")
    assert "Mes prêts" in page.text and "Livre 0" in page.text
    assert "/retour" not in page.text
    assert client.post("/prets/1/retour").status_code == 403


# ------------------------------------------------------------------ réservations
def test_reservation_par_page(client, db, biblio, adherent):
    from app.services import prets as service
    livre = creer_livre(db, "9782253006329", "Unique", nb_exemplaires=1)
    autre = creer_utilisateur(db, Role.ADHERENT, "autre@test.tn")
    service.emprunter(db, autre.id, livre.exemplaires[0].id, biblio)

    connecter(client, "adh@test.tn")
    assert "Réserver ce livre" in client.get(f"/livres/{livre.id}").text
    r = client.post(f"/livres/{livre.id}/reserver", follow_redirects=True)
    assert "Réservation enregistrée." in r.text and "EN_ATTENTE" in r.text

    r = client.post(f"/livres/{livre.id}/reserver")
    assert r.status_code == 409 and "RM7" in r.text

    r = client.post("/reservations/1/annuler", follow_redirects=True)
    assert "Réservation annulée." in r.text and "ANNULEE" in r.text


def test_reservation_refusee_si_disponible(client, adherent, livres):
    connecter(client, "adh@test.tn")
    r = client.post(f"/livres/{livres[0].id}/reserver")
    assert r.status_code == 409 and "RM7" in r.text


# ------------------------------------------------------------------ administration
def test_admin_gere_les_utilisateurs_par_page(client, admin, adherent):
    connecter(client, "admin@test.tn")
    r = client.post("/admin/utilisateurs", data={
        "nom": "Nouvelle", "email": "nouvelle@test.tn", "mot_de_passe": "Secret123!",
        "role": "BIBLIOTHECAIRE",
    }, follow_redirects=True)
    assert "Utilisateur créé." in r.text and "nouvelle@test.tn" in r.text

    r = client.post("/admin/utilisateurs", data={
        "nom": "Doublon", "email": "nouvelle@test.tn", "mot_de_passe": "Secret123!", "role": "ADHERENT",
    })
    assert r.status_code == 409 and "RM6" in r.text

    r = client.post("/admin/utilisateurs", data={
        "nom": "Court", "email": "court@test.tn", "mot_de_passe": "123", "role": "ADHERENT",
    })
    assert r.status_code == 422 and "Données invalides" in r.text

    r = client.post(f"/admin/utilisateurs/{adherent.id}/role", data={"role": "BIBLIOTHECAIRE"},
                    follow_redirects=True)
    assert "Rôle modifié." in r.text
    r = client.post(f"/admin/utilisateurs/{adherent.id}/desactiver", follow_redirects=True)
    assert "Utilisateur désactivé." in r.text


def test_admin_ne_peut_pas_se_desactiver(client, admin):
    connecter(client, "admin@test.tn")
    r = client.post(f"/admin/utilisateurs/{admin.id}/desactiver")
    assert r.status_code == 409 and "SEC1" in r.text


def test_page_audit_et_filtre(client, admin, biblio):
    connecter(client, "biblio@test.tn")
    client.get("/deconnexion")
    client.cookies.clear()
    connecter(client, "admin@test.tn")
    page = client.get("/admin/audit")
    assert page.status_code == 200 and "CONNEXION" in page.text and "Biblio" in page.text
    assert "Journal d&#39;audit" in page.text or "Journal d'audit" in page.text
    filtre = client.get("/admin/audit?action=CONNEXION_ECHEC")
    assert "Aucune entrée." in filtre.text


@pytest.mark.parametrize("url", ["/admin/utilisateurs", "/admin/audit"])
def test_pages_admin_interdites_au_bibliothecaire(client, biblio, url):
    connecter(client, "biblio@test.tn")
    assert client.get(url).status_code == 403


@pytest.mark.parametrize("url", ["/prets", "/reservations", "/livres/1", "/admin/audit", "/tableau-de-bord"])
def test_pages_protegees_sans_session(client, url):
    r = client.get(url, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/connexion"


def test_livre_inexistant_404(client, adherent):
    connecter(client, "adh@test.tn")
    assert client.get("/livres/9999").status_code == 404
