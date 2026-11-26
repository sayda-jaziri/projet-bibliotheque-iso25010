from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import schemas
from app.config import settings
from app.database import get_db
from app.models import Utilisateur
from app.security import (
    COOKIE_NAME,
    creer_token,
    get_current_user,
    limiteur_connexion,
    verifier_mot_de_passe,
)
from app.services import audit
from app.services.erreurs import TropDeTentativesError

router = APIRouter(prefix="/api/auth", tags=["Authentification"])


def authentifier(db: Session, email: str, mot_de_passe: str) -> Utilisateur | None:
    """Renvoie l'utilisateur, None si identifiants invalides.

    Lève TropDeTentativesError après 5 échecs en 5 minutes pour ce compte (anti force brute).
    """
    cle = email.lower().strip()
    if limiteur_connexion.est_bloque(cle):
        audit.journaliser(db, None, "CONNEXION_BLOQUEE", "Utilisateur", None, f"email={email}")
        db.commit()
        raise TropDeTentativesError("Trop de tentatives : réessayez dans quelques minutes")
    utilisateur = db.scalar(select(Utilisateur).where(Utilisateur.email == cle))
    if (
        utilisateur is None
        or not utilisateur.actif
        or not verifier_mot_de_passe(mot_de_passe, utilisateur.mot_de_passe_hash)
    ):
        limiteur_connexion.echec(cle)
        audit.journaliser(db, None, "CONNEXION_ECHEC", "Utilisateur", None, f"email={email}")
        db.commit()
        return None
    limiteur_connexion.reinitialiser(cle)
    audit.journaliser(db, utilisateur, "CONNEXION", "Utilisateur", utilisateur.id)
    db.commit()
    return utilisateur


def poser_cookie(response: Response, token: str):
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,  # inaccessible au JavaScript (XSS)
        samesite="lax",  # limite le CSRF
        secure=settings.COOKIE_SECURE,
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
    )


@router.post("/login", response_model=schemas.TokenOut)
def login(donnees: schemas.ConnexionIn, response: Response, db: Session = Depends(get_db)):
    utilisateur = authentifier(db, donnees.email, donnees.mot_de_passe)
    if utilisateur is None:
        # Message identique que l'email existe ou non (pas d'énumération de comptes)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants invalides")
    token = creer_token(utilisateur)
    poser_cookie(response, token)
    return schemas.TokenOut(access_token=token, role=utilisateur.role)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)


@router.get("/me", response_model=schemas.UtilisateurOut)
def moi(utilisateur: Utilisateur = Depends(get_current_user)):
    return utilisateur
