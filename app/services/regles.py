"""Règles métier sous forme de fonctions PURES (sans base de données).

Elles se testent en unitaire avec pytest (partitions d'équivalence, valeurs limites).
Chaque constante correspond à une règle documentée dans docs/matrice_tracabilite.md.
"""

from datetime import date, timedelta

from app.models import StatutPret
from app.services.erreurs import RegleMetierError

MAX_PRETS_EN_COURS = 3  # RM1
DUREE_PRET_JOURS = 14  # RM2
TARIF_PENALITE_PAR_JOUR = 0.5  # RM3 (DT / jour)
PLAFOND_PENALITE = 20.0  # RM3 (DT)

# Workflow du prêt : statut actuel -> statuts autorisés
TRANSITIONS_PRET: dict[StatutPret, set[StatutPret]] = {
    StatutPret.EN_COURS: {StatutPret.EN_RETARD, StatutPret.RENDU},
    StatutPret.EN_RETARD: {StatutPret.RENDU},
    StatutPret.RENDU: {StatutPret.CLOTURE},
    StatutPret.CLOTURE: set(),
}


# --- RM1 / RM4 / RM5 : conditions d'emprunt ---------------------------------------------
def peut_emprunter(nb_prets_en_cours: int, penalite_impayee: float) -> bool:
    """RM1 (max 3 prêts) et RM4 (aucune pénalité impayée)."""
    if nb_prets_en_cours < 0 or penalite_impayee < 0:
        raise ValueError("Valeurs négatives impossibles")
    return nb_prets_en_cours < MAX_PRETS_EN_COURS and penalite_impayee == 0


def verifier_emprunt(nb_prets_en_cours: int, penalite_impayee: float, exemplaire_disponible: bool):
    """Lève RegleMetierError avec le code de la première règle violée."""
    if not exemplaire_disponible:
        raise RegleMetierError("RM5", "Cet exemplaire est déjà prêté")
    if nb_prets_en_cours >= MAX_PRETS_EN_COURS:
        raise RegleMetierError("RM1", f"Limite de {MAX_PRETS_EN_COURS} prêts en cours atteinte")
    if penalite_impayee > 0:
        raise RegleMetierError("RM4", "L'adhérent a une pénalité impayée")


# --- RM2 : durée du prêt -----------------------------------------------------------------
def date_retour_prevue(date_emprunt: date) -> date:
    return date_emprunt + timedelta(days=DUREE_PRET_JOURS)


def est_en_retard(date_prevue: date, aujourd_hui: date) -> bool:
    return aujourd_hui > date_prevue


def jours_de_retard(date_prevue: date, date_retour: date) -> int:
    return max(0, (date_retour - date_prevue).days)


# --- RM3 : pénalité ----------------------------------------------------------------------
def calculer_penalite(jours_retard: int) -> float:
    if jours_retard < 0:
        raise ValueError("Le nombre de jours de retard ne peut pas être négatif")
    return min(jours_retard * TARIF_PENALITE_PAR_JOUR, PLAFOND_PENALITE)


# --- RM6 : ISBN ----------------------------------------------------------------------------
def normaliser_isbn(isbn: str) -> str:
    """Retire les séparateurs ISBN usuels sans accepter d'autres caractères."""
    return isbn.replace("-", "").replace(" ", "")


def cle_isbn13(douze_chiffres: str) -> str:
    """Calcule le 13e chiffre (clé de contrôle) d'un ISBN-13."""
    if len(douze_chiffres) != 12 or not douze_chiffres.isdigit():
        raise ValueError("Il faut exactement 12 chiffres")
    somme = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(douze_chiffres))
    return str((10 - somme % 10) % 10)


def isbn13_valide(isbn: str) -> bool:
    isbn = normaliser_isbn(isbn)
    if len(isbn) != 13 or not isbn.isdigit():
        return False
    return cle_isbn13(isbn[:12]) == isbn[12]


# --- RM7 : réservation ---------------------------------------------------------------------
def verifier_reservation(nb_exemplaires_disponibles: int):
    if nb_exemplaires_disponibles > 0:
        raise RegleMetierError("RM7", "Un exemplaire est disponible : empruntez-le directement")


# --- Workflow ------------------------------------------------------------------------------
def verifier_transition(actuel: StatutPret, nouveau: StatutPret):
    if nouveau not in TRANSITIONS_PRET[actuel]:
        raise RegleMetierError("WF1", f"Transition interdite : {actuel.value} -> {nouveau.value}")
