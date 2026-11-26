"""Tests E2E (Playwright) – parcours utilisateurs réels dans un vrai navigateur.

Couvre : Aptitude fonctionnelle, Facilité d'utilisation, Compatibilité (exécuté sur 2 navigateurs).
"""

import re

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import expect  # noqa: E402

from tests.e2e.conftest import ADHERENT, ADMIN, BASE_URL, BIBLIO, isbn_unique, se_connecter  # noqa: E402

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not BASE_URL, reason="E2E_BASE_URL non défini (application non lancée)"),
]


def test_S0_navigateur_reellement_utilise(page, browser, browser_channel, browser_name, capture):
    """Trace le navigateur réellement piloté (preuve de compatibilité)."""
    page.goto(f"{BASE_URL}/")
    ua = page.evaluate("navigator.userAgent")
    print(f"\nNAVIGATEUR : moteur={browser_name} canal={browser_channel} version={browser.version}"
          f"\nUSER-AGENT : {ua}")
    if browser_channel == "msedge":
        assert "Edg/" in ua
    elif browser_channel == "chrome":
        assert "Chrome/" in ua and "Edg/" not in ua
    elif browser_name == "firefox":
        assert "Firefox/" in ua
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    capture(page, "S0_accueil")


def test_S1_connexion_bibliothecaire_tableau_de_bord(page, capture):
    se_connecter(page, *BIBLIO)
    expect(page).to_have_url(re.compile(r"/tableau-de-bord$"))
    expect(page.get_by_role("heading", name="Tableau de bord")).to_be_visible()
    expect(page.locator(".kpi")).to_have_count(6)
    expect(page.get_by_role("heading", name="Top 5 des livres empruntés")).to_be_visible()
    capture(page, "S1_tableau_de_bord", pleine=True)


def test_S2_recherche_et_pagination(page, capture):
    se_connecter(page, *BIBLIO)
    page.goto(f"{BASE_URL}/catalogue")
    page.get_by_label("Rechercher un titre ou un ISBN").fill("Livre 12")
    page.get_by_role("button", name="Rechercher").click()
    expect(page.locator("#resume")).to_contain_text("Livre 12")
    expect(page.locator(".fiche-livre").first).to_contain_text("Livre 12")
    capture(page, "S2_recherche")
    page.get_by_role("link", name="Suivant →").click()
    expect(page).to_have_url(re.compile(r"page=2"))
    expect(page.locator(".fiche-livre").first).to_be_visible()


def test_S3_creer_et_modifier_un_livre(page, capture):
    isbn = isbn_unique()
    se_connecter(page, *BIBLIO)
    page.goto(f"{BASE_URL}/catalogue")
    page.get_by_role("link", name="+ Ajouter un livre").click()
    page.get_by_label("ISBN-13").fill(isbn)
    page.get_by_label("Titre").fill("Tests logiciels E2E")
    page.get_by_label("Catégorie").fill("Informatique")
    page.get_by_label("Année").fill("2026")
    page.get_by_label("Ou nouvel auteur").fill("Équipe Qualité")
    capture(page, "S3a_formulaire_livre")
    page.get_by_role("button", name="Créer le livre").click()
    expect(page.get_by_role("status")).to_have_text("Livre créé.")
    expect(page.get_by_role("heading", level=1)).to_have_text("Tests logiciels E2E")

    page.get_by_role("link", name="Modifier").click()
    page.get_by_label("Titre").fill("Tests logiciels E2E (2e édition)")
    page.get_by_role("button", name="Enregistrer").click()
    expect(page.get_by_role("status")).to_have_text("Livre modifié.")
    expect(page.get_by_role("heading", level=1)).to_have_text("Tests logiciels E2E (2e édition)")
    capture(page, "S3b_livre_modifie")


def test_S4_S5_pret_et_workflow_complet(page, capture):
    se_connecter(page, *BIBLIO)
    # Préparation par l'interface : un livre + un exemplaire
    page.goto(f"{BASE_URL}/livres/nouveau")
    page.get_by_label("ISBN-13").fill(isbn_unique())
    page.get_by_label("Titre").fill("Livre du workflow")
    page.get_by_label("Catégorie").fill("Roman")
    page.get_by_role("button", name="Créer le livre").click()
    code = f"EX-E2E-{isbn_unique()[-6:]}"
    page.get_by_label("Nouvel exemplaire (code)").fill(code)
    page.get_by_role("button", name="Ajouter").click()
    expect(page.get_by_role("status")).to_have_text("Exemplaire ajouté.")

    # S4 : créer un prêt pour l'adhérent 20
    choix = page.get_by_label(f"Adhérent pour l'exemplaire {code}")
    choix.select_option(label="Adhérent 20 (adh20@biblio.tn)")
    page.get_by_role("button", name="Prêter").click()
    expect(page.get_by_role("status")).to_have_text("Prêt enregistré.")
    ligne = page.locator("tr", has_text=code)
    expect(ligne).to_contain_text("EN_COURS")
    capture(page, "S4_pret_cree")

    # S5 : retour -> RENDU, puis clôture -> CLOTURE
    ligne.get_by_role("button", name="Retour").click()
    expect(page.get_by_role("status")).to_have_text("Retour enregistré.")
    expect(page.locator("tr", has_text=code)).to_contain_text("RENDU")
    page.locator("tr", has_text=code).get_by_role("button", name="Clôturer").click()
    expect(page.get_by_role("status")).to_have_text("Prêt clôturé.")
    expect(page.locator("tr", has_text=code)).to_contain_text("CLOTURE")
    capture(page, "S5_workflow_cloture")


def test_S6_adherent_acces_refuse(page, capture):
    se_connecter(page, *ADHERENT)
    reponse = page.goto(f"{BASE_URL}/tableau-de-bord")
    assert reponse.status == 403
    expect(page.get_by_role("heading", name="Accès refusé")).to_be_visible()
    capture(page, "S6_acces_refuse")
    assert page.goto(f"{BASE_URL}/admin/audit").status == 403
    expect(page.get_by_role("link", name="Tableau de bord")).to_have_count(0)


def test_S7_mauvais_mot_de_passe(page, capture):
    se_connecter(page, f"inconnu{isbn_unique()[-5:]}@biblio.tn", "faux")
    expect(page.get_by_role("alert")).to_have_text("Echec de connexion")
    capture(page, "S7_echec_connexion")


def test_S8_adherent_reserve_un_livre_indisponible(browser, capture):
    # L'admin crée un emprunteur neuf (sinon RM1 – max 3 prêts – bloquerait les exécutions répétées)
    suffixe = isbn_unique()[-6:]
    nom_emprunteur, email_emprunteur = f"Emprunteur {suffixe}", f"emprunteur{suffixe}@biblio.tn"
    ctx_adm = browser.new_context()
    pad = ctx_adm.new_page()
    se_connecter(pad, *ADMIN)
    pad.goto(f"{BASE_URL}/admin/utilisateurs")
    pad.get_by_label("Nom", exact=True).fill(nom_emprunteur)
    pad.get_by_label("Email").fill(email_emprunteur)
    pad.get_by_label("Mot de passe (8 caractères min.)").fill("Emprunteur1234!")
    pad.get_by_role("button", name="Créer le compte").click()
    expect(pad.get_by_role("status")).to_have_text("Utilisateur créé.")
    ctx_adm.close()

    # Le bibliothécaire crée un livre à 1 exemplaire et le prête à cet emprunteur
    ctx_b = browser.new_context(viewport={"width": 1366, "height": 800})
    pb = ctx_b.new_page()
    se_connecter(pb, *BIBLIO)
    pb.goto(f"{BASE_URL}/livres/nouveau")
    pb.get_by_label("ISBN-13").fill(isbn_unique())
    titre = f"Livre très demandé {isbn_unique()[-6:]}"  # unique : le test peut être rejoué
    pb.get_by_label("Titre").fill(titre)
    pb.get_by_label("Catégorie").fill("Roman")
    pb.get_by_role("button", name="Créer le livre").click()
    url_livre = pb.url.split("?")[0]
    code = f"EX-RES-{isbn_unique()[-6:]}"
    pb.get_by_label("Nouvel exemplaire (code)").fill(code)
    pb.get_by_role("button", name="Ajouter").click()
    choix = pb.get_by_label(f"Adhérent pour l'exemplaire {code}")
    choix.select_option(label=f"{nom_emprunteur} ({email_emprunteur})")
    pb.get_by_role("button", name="Prêter").click()
    expect(pb.get_by_role("status")).to_have_text("Prêt enregistré.")
    ctx_b.close()

    # L'adhérent 1 voit le livre indisponible et le réserve (RM7)
    ctx_a = browser.new_context(viewport={"width": 1366, "height": 800})
    pa = ctx_a.new_page()
    se_connecter(pa, *ADHERENT)
    pa.goto(url_livre)
    expect(pa.get_by_text("Aucun exemplaire disponible")).to_be_visible()
    pa.get_by_role("button", name="Réserver ce livre").click()
    expect(pa.get_by_role("status")).to_have_text("Réservation enregistrée.")
    expect(pa.locator("tr", has_text=titre)).to_contain_text("EN_ATTENTE")
    capture(pa, "S8_reservation")
    ctx_a.close()


def test_S9_admin_gestion_utilisateurs_et_audit(page, capture):
    se_connecter(page, *ADMIN)
    page.goto(f"{BASE_URL}/admin/utilisateurs")
    email = f"recette{isbn_unique()[-6:]}@biblio.tn"
    page.get_by_label("Nom", exact=True).fill("Compte Recette")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Mot de passe (8 caractères min.)").fill("Recette1234!")
    page.get_by_label("Rôle", exact=True).select_option("ADHERENT")
    page.get_by_role("button", name="Créer le compte").click()
    expect(page.get_by_role("status")).to_have_text("Utilisateur créé.")
    expect(page.locator("tr", has_text=email)).to_be_visible()
    capture(page, "S9a_utilisateurs")

    page.goto(f"{BASE_URL}/admin/audit")
    page.get_by_label("Filtrer par action").select_option("UTILISATEUR_CREE")
    page.get_by_role("button", name="Filtrer").click()
    expect(page.locator("tbody tr").first).to_contain_text("UTILISATEUR_CREE")
    capture(page, "S9b_audit")
