"""Gestion des comptes : réservée à l'ADMIN."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.models import Role, Utilisateur
from app.security import hacher_mot_de_passe, require_role
from app.services import audit
from app.services.erreurs import IntrouvableError, RegleMetierError

router = APIRouter(prefix="/api/utilisateurs", tags=["Utilisateurs"])
admin_seulement = require_role(Role.ADMIN)


def _charger(db: Session, utilisateur_id: schemas.Identifiant) -> Utilisateur:
    utilisateur = db.get(Utilisateur, utilisateur_id)
    if utilisateur is None:
        raise IntrouvableError("Utilisateur introuvable")
    return utilisateur


@router.post("", response_model=schemas.UtilisateurOut, status_code=status.HTTP_201_CREATED)
def creer(donnees: schemas.UtilisateurIn, db: Session = Depends(get_db),
          admin: Utilisateur = Depends(admin_seulement)):
    email = donnees.email.lower()
    if db.scalar(select(Utilisateur).where(Utilisateur.email == email)):
        raise RegleMetierError("RM6", "Cet email est déjà utilisé")
    utilisateur = Utilisateur(
        email=email, nom=donnees.nom, role=donnees.role,
        mot_de_passe_hash=hacher_mot_de_passe(donnees.mot_de_passe),
    )
    db.add(utilisateur)
    db.flush()
    audit.journaliser(db, admin, "UTILISATEUR_CREE", "Utilisateur", utilisateur.id,
                      f"role={donnees.role.value}")
    db.commit()
    return utilisateur


@router.get("", response_model=list[schemas.UtilisateurOut])
def lister(role: Role | None = None, db: Session = Depends(get_db),
           _: Utilisateur = Depends(admin_seulement)):
    requete = select(Utilisateur).order_by(Utilisateur.id)
    if role:
        requete = requete.where(Utilisateur.role == role)
    return db.scalars(requete).all()


@router.get("/{utilisateur_id}", response_model=schemas.UtilisateurOut)
def lire(utilisateur_id: schemas.Identifiant, db: Session = Depends(get_db),
         _: Utilisateur = Depends(admin_seulement)):
    return _charger(db, utilisateur_id)


@router.patch("/{utilisateur_id}/role", response_model=schemas.UtilisateurOut)
def changer_role(utilisateur_id: schemas.Identifiant, donnees: schemas.RoleIn, db: Session = Depends(get_db),
                 admin: Utilisateur = Depends(admin_seulement)):
    utilisateur = _charger(db, utilisateur_id)
    ancien = utilisateur.role
    utilisateur.role = donnees.role
    audit.journaliser(db, admin, "ROLE_MODIFIE", "Utilisateur", utilisateur.id,
                      f"{ancien.value} -> {donnees.role.value}")
    db.commit()
    return utilisateur


@router.delete("/{utilisateur_id}", status_code=status.HTTP_204_NO_CONTENT)
def desactiver(utilisateur_id: schemas.Identifiant, db: Session = Depends(get_db),
               admin: Utilisateur = Depends(admin_seulement)):
    """Suppression logique : on désactive pour garder l'historique des prêts."""
    utilisateur = _charger(db, utilisateur_id)
    if utilisateur.id == admin.id:
        raise RegleMetierError("SEC1", "Un administrateur ne peut pas se désactiver lui-même")
    utilisateur.actif = False
    audit.journaliser(db, admin, "UTILISATEUR_DESACTIVE", "Utilisateur", utilisateur.id)
    db.commit()
