"""Tests unitaires des règles métier (fonctions pures, aucune base de données).

Techniques ISTQB (Cours 1) : partitions d'équivalence + analyse des valeurs limites.
L'oracle vient de la spécification (docs/matrice_tracabilite.md), jamais du code.
"""

from datetime import date

import pytest

from app.models import StatutPret
from app.services import regles
from app.services.erreurs import RegleMetierError


# ----------------------------------------------------------------- RM1 : max 3 prêts
@pytest.mark.parametrize(
    "nb_prets, attendu",
    [(0, True), (2, True), (3, False), (4, False)],  # valeurs limites autour de 3
)
def test_RM1_limite_trois_prets(nb_prets, attendu):
    assert regles.peut_emprunter(nb_prets_en_cours=nb_prets, penalite_impayee=0) is attendu


def test_RM1_valeur_negative_invalide():
    with pytest.raises(ValueError):
        regles.peut_emprunter(nb_prets_en_cours=-1, penalite_impayee=0)


def test_RM1_verifier_emprunt_leve_RM1():
    with pytest.raises(RegleMetierError) as exc:
        regles.verifier_emprunt(3, 0, exemplaire_disponible=True)
    assert exc.value.code == "RM1"


# ----------------------------------------------------------------- RM2 : durée 14 jours
def test_RM2_date_retour_prevue_14_jours():
    assert regles.date_retour_prevue(date(2026, 1, 1)) == date(2026, 1, 15)


@pytest.mark.parametrize(
    "aujourd_hui, attendu",
    [(date(2026, 1, 14), False), (date(2026, 1, 15), False), (date(2026, 1, 16), True)],
)
def test_RM2_est_en_retard_limites(aujourd_hui, attendu):
    assert regles.est_en_retard(date(2026, 1, 15), aujourd_hui) is attendu


def test_RM2_jours_de_retard_jamais_negatif():
    assert regles.jours_de_retard(date(2026, 1, 15), date(2026, 1, 10)) == 0
    assert regles.jours_de_retard(date(2026, 1, 15), date(2026, 1, 18)) == 3


# ----------------------------------------------------------------- RM3 : pénalité
@pytest.mark.parametrize(
    "jours, attendu",
    [(0, 0.0), (1, 0.5), (10, 5.0), (39, 19.5), (40, 20.0), (41, 20.0), (365, 20.0)],
)
def test_RM3_penalite_et_plafond(jours, attendu):
    assert regles.calculer_penalite(jours) == attendu


def test_RM3_jours_negatifs_invalide():
    with pytest.raises(ValueError):
        regles.calculer_penalite(-1)


# ----------------------------------------------------------------- RM4 : pénalité impayée
@pytest.mark.parametrize("impaye, attendu", [(0, True), (0.5, False), (20, False)])
def test_RM4_penalite_impayee_bloque_emprunt(impaye, attendu):
    assert regles.peut_emprunter(nb_prets_en_cours=0, penalite_impayee=impaye) is attendu


def test_RM4_verifier_emprunt_leve_RM4():
    with pytest.raises(RegleMetierError) as exc:
        regles.verifier_emprunt(0, 1.5, exemplaire_disponible=True)
    assert exc.value.code == "RM4"


# ----------------------------------------------------------------- RM5 : exemplaire libre
def test_RM5_exemplaire_deja_prete():
    with pytest.raises(RegleMetierError) as exc:
        regles.verifier_emprunt(0, 0, exemplaire_disponible=False)
    assert exc.value.code == "RM5"


def test_emprunt_valide_ne_leve_rien():
    regles.verifier_emprunt(2, 0, exemplaire_disponible=True)


# ----------------------------------------------------------------- RM6 : ISBN
@pytest.mark.parametrize(
    "isbn, attendu",
    [
        ("9782070360024", True),
        ("978-2-07-036002-4", True),  # tirets acceptés
        (" 978 2070360024 ", True),  # espaces externes et internes acceptés
        ("9782070360025", False),  # mauvaise clé
        ("978207036002", False),  # 12 chiffres
        ("97820703600AB", False),  # lettres
        ("978/2070360024", False),  # séparateur inattendu
        ("978\u00a02070360024", False),  # espace insécable non autorisé
        ("", False),
    ],
)
def test_RM6_isbn13_valide(isbn, attendu):
    assert regles.isbn13_valide(isbn) is attendu


def test_RM6_cle_isbn13_entree_invalide():
    with pytest.raises(ValueError):
        regles.cle_isbn13("123")


# ----------------------------------------------------------------- RM7 : réservation
def test_RM7_reservation_refusee_si_exemplaire_disponible():
    with pytest.raises(RegleMetierError) as exc:
        regles.verifier_reservation(1)
    assert exc.value.code == "RM7"


def test_RM7_reservation_acceptee_si_aucun_disponible():
    regles.verifier_reservation(0)


# ----------------------------------------------------------------- Workflow du prêt
@pytest.mark.parametrize(
    "actuel, nouveau",
    [
        (StatutPret.EN_COURS, StatutPret.RENDU),
        (StatutPret.EN_COURS, StatutPret.EN_RETARD),
        (StatutPret.EN_RETARD, StatutPret.RENDU),
        (StatutPret.RENDU, StatutPret.CLOTURE),
    ],
)
def test_WF1_transitions_autorisees(actuel, nouveau):
    regles.verifier_transition(actuel, nouveau)


@pytest.mark.parametrize(
    "actuel, nouveau",
    [
        (StatutPret.EN_COURS, StatutPret.CLOTURE),
        (StatutPret.RENDU, StatutPret.EN_COURS),
        (StatutPret.RENDU, StatutPret.RENDU),
        (StatutPret.CLOTURE, StatutPret.EN_COURS),
        (StatutPret.EN_RETARD, StatutPret.EN_COURS),
    ],
)
def test_WF1_transitions_interdites(actuel, nouveau):
    with pytest.raises(RegleMetierError) as exc:
        regles.verifier_transition(actuel, nouveau)
    assert exc.value.code == "WF1"
