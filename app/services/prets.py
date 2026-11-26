"""Cas d'utilisation sur les prêts, pénalités et réservations.

Chaque fonction est UNE transaction : tout est validé (commit) ou tout est annulé (rollback).
C'est ce que vérifient les tests de fiabilité (tests/reliability).
"""

from contextlib import contextmanager
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Exemplaire,
    Livre,
    Penalite,
    Pret,
    Reservation,
    Role,
    StatutPret,
    StatutReservation,
    Utilisateur,
)
from app.services import audit, regles
from app.services.erreurs import IntrouvableError, RegleMetierError

STATUTS_ACTIFS = (StatutPret.EN_COURS, StatutPret.EN_RETARD)


@contextmanager
def transaction(db: Session):
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise


def nb_prets_actifs(db: Session, adherent_id: int) -> int:
    return db.scalar(
        select(func.count(Pret.id)).where(
            Pret.adherent_id == adherent_id, Pret.statut.in_(STATUTS_ACTIFS)
        )
    )


def total_penalites_impayees(db: Session, adherent_id: int) -> float:
    return float(
        db.scalar(
            select(func.coalesce(func.sum(Penalite.montant), 0.0))
            .join(Pret)
            .where(Pret.adherent_id == adherent_id, Penalite.payee.is_(False))
        )
    )


def emprunter(
    db: Session, adherent_id: int, exemplaire_id: int, acteur: Utilisateur, aujourd_hui: date | None = None
) -> Pret:
    aujourd_hui = aujourd_hui or date.today()
    with transaction(db):
        adherent = db.get(Utilisateur, adherent_id)
        if adherent is None or adherent.role != Role.ADHERENT or not adherent.actif:
            raise IntrouvableError("Adhérent introuvable")
        # FOR UPDATE : verrouille l'exemplaire (PostgreSQL) pour éviter deux prêts simultanés (RM5)
        exemplaire = db.scalar(
            select(Exemplaire).where(Exemplaire.id == exemplaire_id).with_for_update()
        )
        if exemplaire is None:
            raise IntrouvableError("Exemplaire introuvable")

        regles.verifier_emprunt(
            nb_prets_en_cours=nb_prets_actifs(db, adherent_id),
            penalite_impayee=total_penalites_impayees(db, adherent_id),
            exemplaire_disponible=exemplaire.disponible,
        )

        pret = Pret(
            adherent_id=adherent_id,
            exemplaire_id=exemplaire_id,
            date_emprunt=aujourd_hui,
            date_retour_prevue=regles.date_retour_prevue(aujourd_hui),
            statut=StatutPret.EN_COURS,
        )
        exemplaire.disponible = False
        db.add(pret)
        db.flush()

        # Si l'adhérent avait réservé ce livre, la réservation est satisfaite.
        reservation = db.scalar(
            select(Reservation).where(
                Reservation.adherent_id == adherent_id,
                Reservation.livre_id == exemplaire.livre_id,
                Reservation.statut == StatutReservation.EN_ATTENTE,
            )
        )
        if reservation:
            reservation.statut = StatutReservation.SATISFAITE

        audit.journaliser(db, acteur, "PRET_CREE", "Pret", pret.id,
                          f"adherent={adherent_id} exemplaire={exemplaire_id}")
    return pret


def _charger_pret(db: Session, pret_id: int) -> Pret:
    pret = db.get(Pret, pret_id)
    if pret is None:
        raise IntrouvableError("Prêt introuvable")
    return pret


def retourner(db: Session, pret_id: int, acteur: Utilisateur, aujourd_hui: date | None = None) -> Pret:
    aujourd_hui = aujourd_hui or date.today()
    with transaction(db):
        pret = _charger_pret(db, pret_id)
        regles.verifier_transition(pret.statut, StatutPret.RENDU)

        retard = regles.jours_de_retard(pret.date_retour_prevue, aujourd_hui)
        montant = regles.calculer_penalite(retard)
        if montant > 0:
            db.add(Penalite(pret=pret, montant=montant, payee=False))

        pret.statut = StatutPret.RENDU
        pret.date_retour = aujourd_hui
        pret.exemplaire.disponible = True
        audit.journaliser(db, acteur, "PRET_RENDU", "Pret", pret.id,
                          f"retard={retard}j penalite={montant}")
    return pret


def marquer_retards(db: Session, acteur: Utilisateur, aujourd_hui: date | None = None) -> int:
    """RM2 : passe EN_RETARD les prêts EN_COURS dont la date prévue est dépassée."""
    aujourd_hui = aujourd_hui or date.today()
    with transaction(db):
        prets = db.scalars(
            select(Pret).where(
                Pret.statut == StatutPret.EN_COURS, Pret.date_retour_prevue < aujourd_hui
            )
        ).all()
        for pret in prets:
            regles.verifier_transition(pret.statut, StatutPret.EN_RETARD)
            pret.statut = StatutPret.EN_RETARD
        if prets:
            audit.journaliser(db, acteur, "RETARDS_MAJ", "Pret", None, f"{len(prets)} prêt(s)")
    return len(prets)


def cloturer(db: Session, pret_id: int, acteur: Utilisateur) -> Pret:
    with transaction(db):
        pret = _charger_pret(db, pret_id)
        regles.verifier_transition(pret.statut, StatutPret.CLOTURE)
        if pret.penalite is not None and not pret.penalite.payee:
            raise RegleMetierError("WF2", "Impossible de clôturer : pénalité non payée")
        pret.statut = StatutPret.CLOTURE
        audit.journaliser(db, acteur, "PRET_CLOTURE", "Pret", pret.id)
    return pret


def payer_penalite(db: Session, penalite_id: int, acteur: Utilisateur) -> Penalite:
    with transaction(db):
        penalite = db.get(Penalite, penalite_id)
        if penalite is None:
            raise IntrouvableError("Pénalité introuvable")
        if penalite.payee:
            raise RegleMetierError("WF3", "Pénalité déjà payée")
        penalite.payee = True
        audit.journaliser(db, acteur, "PENALITE_PAYEE", "Penalite", penalite.id,
                          f"montant={penalite.montant}")
    return penalite


def reserver(db: Session, adherent: Utilisateur, livre_id: int) -> Reservation:
    with transaction(db):
        livre = db.get(Livre, livre_id)
        if livre is None:
            raise IntrouvableError("Livre introuvable")
        regles.verifier_reservation(livre.nb_disponibles)  # RM7
        deja = db.scalar(
            select(Reservation).where(
                Reservation.adherent_id == adherent.id,
                Reservation.livre_id == livre_id,
                Reservation.statut == StatutReservation.EN_ATTENTE,
            )
        )
        if deja:
            raise RegleMetierError("RM7", "Vous avez déjà une réservation en attente pour ce livre")
        reservation = Reservation(adherent_id=adherent.id, livre_id=livre_id)
        db.add(reservation)
        db.flush()
        audit.journaliser(db, adherent, "RESERVATION_CREEE", "Reservation", reservation.id)
    return reservation


def annuler_reservation(db: Session, reservation_id: int, acteur: Utilisateur) -> Reservation:
    with transaction(db):
        reservation = db.get(Reservation, reservation_id)
        if reservation is None or (
            acteur.role == Role.ADHERENT and reservation.adherent_id != acteur.id
        ):
            raise IntrouvableError("Réservation introuvable")
        if reservation.statut != StatutReservation.EN_ATTENTE:
            raise RegleMetierError("WF4", "Seule une réservation en attente peut être annulée")
        reservation.statut = StatutReservation.ANNULEE
        audit.journaliser(db, acteur, "RESERVATION_ANNULEE", "Reservation", reservation.id)
    return reservation
