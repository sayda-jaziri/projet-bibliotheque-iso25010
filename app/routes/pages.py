"""Pages HTML (rendu serveur Jinja2). Jinja2 échappe automatiquement les variables -> pas de XSS."""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Role
from app.routes.auth import authentifier, poser_cookie
from app.routes.catalogue import rechercher_livres
from app.routes.dashboard import calculer_indicateurs
from app.security import COOKIE_NAME, PERSONNEL, creer_token, utilisateur_depuis_requete

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


def _vers_connexion() -> RedirectResponse:
    return RedirectResponse("/connexion", status_code=status.HTTP_303_SEE_OTHER)


@router.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)  # HEAD : curl -I (TP3 D01)
def accueil(request: Request, db: Session = Depends(get_db)):
    utilisateur = utilisateur_depuis_requete(request, db)
    return templates.TemplateResponse(request, "index.html", {"utilisateur": utilisateur})


@router.get("/connexion", response_class=HTMLResponse)
def page_connexion(request: Request):
    return templates.TemplateResponse(request, "connexion.html", {"erreur": None})


@router.post("/connexion", response_class=HTMLResponse)
def connexion(request: Request, email: str = Form(max_length=255),
              mot_de_passe: str = Form(max_length=64), db: Session = Depends(get_db)):
    utilisateur = authentifier(db, email, mot_de_passe)
    if utilisateur is None:
        return templates.TemplateResponse(
            request, "connexion.html", {"erreur": "Echec de connexion"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    reponse = RedirectResponse("/catalogue", status_code=status.HTTP_303_SEE_OTHER)
    poser_cookie(reponse, creer_token(utilisateur))
    return reponse


@router.get("/deconnexion")
def deconnexion():
    reponse = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    reponse.delete_cookie(COOKIE_NAME)
    return reponse


@router.get("/catalogue", response_class=HTMLResponse)
def catalogue(request: Request, q: str | None = Query(default=None, max_length=100),
              page: int = Query(default=1, ge=1), db: Session = Depends(get_db)):
    utilisateur = utilisateur_depuis_requete(request, db)
    if utilisateur is None:
        return _vers_connexion()
    resultat = rechercher_livres(q=q, categorie=None, auteur=None, disponible=None,
                                 page=page, taille=20, db=db, _=utilisateur)
    return templates.TemplateResponse(
        request, "catalogue.html",
        {"utilisateur": utilisateur, "q": q or "", "resultat": resultat,
         "peut_reserver": utilisateur.role == Role.ADHERENT},
    )


@router.get("/tableau-de-bord", response_class=HTMLResponse)
def tableau_de_bord(request: Request, db: Session = Depends(get_db)):
    utilisateur = utilisateur_depuis_requete(request, db)
    if utilisateur is None:
        return _vers_connexion()
    if utilisateur.role not in PERSONNEL:
        return templates.TemplateResponse(
            request, "erreur.html", {"utilisateur": utilisateur, "message": "Accès refusé"},
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return templates.TemplateResponse(
        request, "dashboard.html",
        {"utilisateur": utilisateur, "indicateurs": calculer_indicateurs(db)},
    )
