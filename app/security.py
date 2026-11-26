"""Authentification (JWT + bcrypt) et contrôle d'accès par rôle."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Role, Utilisateur

COOKIE_NAME = "access_token"


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verifier_mot_de_passe(mot_de_passe: str, hash_: str) -> bool:
    try:
        return bcrypt.checkpw(mot_de_passe.encode("utf-8"), hash_.encode("utf-8"))
    except ValueError:
        return False


def creer_token(utilisateur: Utilisateur) -> str:
    expiration = datetime.now(UTC) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {"sub": str(utilisateur.id), "role": utilisateur.role.value, "exp": expiration}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def _lire_token(request: Request) -> str | None:
    entete = request.headers.get("Authorization", "")
    if entete.lower().startswith("bearer "):
        return entete[7:]
    return request.cookies.get(COOKIE_NAME)


def utilisateur_depuis_requete(request: Request, db: Session) -> Utilisateur | None:
    """Renvoie l'utilisateur connecté, ou None (utilisé par les pages HTML)."""
    token = _lire_token(request)
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        utilisateur = db.get(Utilisateur, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    if utilisateur is None or not utilisateur.actif:
        return None
    return utilisateur


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Utilisateur:
    utilisateur = utilisateur_depuis_requete(request, db)
    if utilisateur is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentification requise")
    return utilisateur


def require_role(*roles: Role):
    """Dépendance FastAPI : autorise seulement les rôles donnés (sinon 403)."""

    def _verifier(utilisateur: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if utilisateur.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Accès refusé pour ce rôle")
        return utilisateur

    return _verifier


PERSONNEL = (Role.ADMIN, Role.BIBLIOTHECAIRE)
