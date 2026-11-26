"""Prêts (workflow), pénalités et réservations."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.models import Pret, Reservation, Role, StatutPret, Utilisateur
from app.security import PERSONNEL, get_current_user, require_role
from app.services import prets as service
from app.services.erreurs import IntrouvableError

router = APIRouter(prefix="/api", tags=["Prêts et réservations"])
personnel = require_role(*PERSONNEL)
adherent_seulement = require_role(Role.ADHERENT)


@router.post("/prets", response_model=schemas.PretOut, status_code=status.HTTP_201_CREATED)
def creer_pret(donnees: schemas.PretIn, db: Session = Depends(get_db),
               acteur: Utilisateur = Depends(personnel)):
    return service.emprunter(db, donnees.adherent_id, donnees.exemplaire_id, acteur)


@router.get("/prets", response_model=list[schemas.PretOut])
def lister_prets(statut: StatutPret | None = None, db: Session = Depends(get_db),
                 utilisateur: Utilisateur = Depends(get_current_user)):
    requete = select(Pret).order_by(Pret.id.desc())
    if utilisateur.role == Role.ADHERENT:  # un adhérent ne voit que ses prêts
        requete = requete.where(Pret.adherent_id == utilisateur.id)
    if statut:
        requete = requete.where(Pret.statut == statut)
    return db.scalars(requete).all()


@router.get("/prets/{pret_id}", response_model=schemas.PretOut)
def lire_pret(pret_id: schemas.Identifiant, db: Session = Depends(get_db),
              utilisateur: Utilisateur = Depends(get_current_user)):
    pret = db.get(Pret, pret_id)
    if pret is None or (utilisateur.role == Role.ADHERENT and pret.adherent_id != utilisateur.id):
        raise IntrouvableError("Prêt introuvable")
    return pret


@router.post("/prets/{pret_id}/retour", response_model=schemas.PretOut)
def retourner(pret_id: schemas.Identifiant, db: Session = Depends(get_db),
              acteur: Utilisateur = Depends(personnel)):
    return service.retourner(db, pret_id, acteur)


@router.post("/prets/{pret_id}/cloture", response_model=schemas.PretOut)
def cloturer(pret_id: schemas.Identifiant, db: Session = Depends(get_db),
             acteur: Utilisateur = Depends(personnel)):
    return service.cloturer(db, pret_id, acteur)


@router.post("/prets/retards")
def mettre_a_jour_retards(db: Session = Depends(get_db), acteur: Utilisateur = Depends(personnel)):
    return {"prets_passes_en_retard": service.marquer_retards(db, acteur)}


@router.post("/penalites/{penalite_id}/payer", response_model=schemas.PenaliteOut)
def payer(penalite_id: schemas.Identifiant, db: Session = Depends(get_db),
          acteur: Utilisateur = Depends(personnel)):
    return service.payer_penalite(db, penalite_id, acteur)


@router.post("/reservations", response_model=schemas.ReservationOut,
             status_code=status.HTTP_201_CREATED)
def reserver(donnees: schemas.ReservationIn, db: Session = Depends(get_db),
             adherent: Utilisateur = Depends(adherent_seulement)):
    return service.reserver(db, adherent, donnees.livre_id)


@router.get("/reservations", response_model=list[schemas.ReservationOut])
def lister_reservations(db: Session = Depends(get_db),
                        utilisateur: Utilisateur = Depends(get_current_user)):
    requete = select(Reservation).order_by(Reservation.id.desc())
    if utilisateur.role == Role.ADHERENT:
        requete = requete.where(Reservation.adherent_id == utilisateur.id)
    return db.scalars(requete).all()


@router.delete("/reservations/{reservation_id}", response_model=schemas.ReservationOut)
def annuler(reservation_id: schemas.Identifiant, db: Session = Depends(get_db),
            utilisateur: Utilisateur = Depends(get_current_user)):
    return service.annuler_reservation(db, reservation_id, utilisateur)
