"""Authentification (JWT + bcrypt) et contrôle d'accès par rôle."""

import secrets
import threading
import time
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Role, Utilisateur

COOKIE_NAME = "access_token"
CSRF_COOKIE = "csrf_token"
CSRF_CHAMP = "csrf_token"


async def verifier_csrf(request: Request) -> None:
    """Dépendance des pages HTML : tout POST de formulaire doit porter le jeton du cookie CSRF."""
    if request.method != "POST":
        return
    formulaire = await request.form()  # mis en cache par Starlette : les Form() restent lisibles
    envoye = str(formulaire.get(CSRF_CHAMP, ""))
    attendu = request.cookies.get(CSRF_COOKIE, "")
    if not attendu or not secrets.compare_digest(envoye.encode(), attendu.encode()):
        from app.services.erreurs import CsrfInvalideError

        raise CsrfInvalideError()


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


class LimiteurConnexion:
    """Anti force brute : au plus `max_echecs` échecs par email sur une fenêtre glissante.

    Stockage en mémoire (suffisant pour une instance ; en production multi-instances : Redis).
    """

    def __init__(self, max_echecs: int = 5, fenetre_secondes: int = 300):
        self.max_echecs = max_echecs
        self.fenetre = fenetre_secondes
        self._echecs: dict[str, list[float]] = {}
        self._verrou = threading.Lock()

    def _recents(self, cle: str, maintenant: float) -> list[float]:
        return [t for t in self._echecs.get(cle, []) if maintenant - t < self.fenetre]

    def est_bloque(self, cle: str) -> bool:
        with self._verrou:
            recents = self._recents(cle, time.monotonic())
            self._echecs[cle] = recents
            return len(recents) >= self.max_echecs

    def echec(self, cle: str) -> None:
        with self._verrou:
            maintenant = time.monotonic()
            self._echecs[cle] = [*self._recents(cle, maintenant), maintenant]

    def reinitialiser(self, cle: str | None = None) -> None:
        with self._verrou:
            if cle is None:
                self._echecs.clear()
            else:
                self._echecs.pop(cle, None)


limiteur_connexion = LimiteurConnexion()
