"""Point d'entrée de l'application FastAPI."""

import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import DataError, OperationalError

from app.config import settings
from app.database import Base, engine
from app.routes import auth, catalogue, dashboard, pages, prets, utilisateurs
from app.security import CSRF_COOKIE
from app.services.erreurs import (
    CsrfInvalideError,
    IntrouvableError,
    RegleMetierError,
    TropDeTentativesError,
)

logger = logging.getLogger("bibliotheque")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Création des tables au démarrage (évolution possible : migrations Alembic).
    Base.metadata.create_all(engine)
    yield


# docs_url=None : la page Swagger par défaut charge ses fichiers depuis un CDN et contient un script
# inline (alertes ZAP). Elle est remplacée par /docs ci-dessous, servie entièrement en local.
app = FastAPI(title="Bibliothèque – Projet ISO 25010", version="1.0.0", lifespan=lifespan,
              docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

for module in (auth, utilisateurs, catalogue, prets, dashboard, pages):
    app.include_router(module.router)


# --- Sécurité : en-têtes HTTP (cf. TP3, test D01) — une seule CSP stricte pour TOUTES les pages ------
CSP = "default-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"


@app.middleware("http")
async def jeton_csrf(request: Request, call_next):
    """Jeton anti-CSRF (double soumission) : cookie HttpOnly + champ caché dans chaque formulaire.

    La vérification est faite par la dépendance `verifier_csrf` des pages HTML (app/routes/pages.py).
    """
    jeton = request.cookies.get(CSRF_COOKIE)
    nouveau = not jeton
    request.state.csrf = jeton or secrets.token_urlsafe(32)
    reponse = await call_next(request)
    if nouveau:
        reponse.set_cookie(CSRF_COOKIE, request.state.csrf, httponly=True, samesite="strict",
                           secure=settings.COOKIE_SECURE)
    return reponse


@app.middleware("http")
async def entetes_securite(request: Request, call_next):
    reponse = await call_next(request)
    reponse.headers["Content-Security-Policy"] = CSP
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["Referrer-Policy"] = "same-origin"
    reponse.headers["Cache-Control"] = "no-store"
    return reponse


# --- Documentation de l'API servie en local (Swagger UI hébergé dans app/static/swagger) -----------
@app.get("/docs", include_in_schema=False, response_class=HTMLResponse)
def documentation_api():
    return """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bibliothèque – documentation de l'API</title>
<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/static/swagger/swagger-ui.css"></head>
<body><div id="swagger-ui"></div>
<script src="/static/swagger/swagger-ui-bundle.js"></script>
<script src="/static/swagger/init.js"></script></body></html>"""


# --- Erreurs : jamais de trace technique renvoyée au client (TP3, test D06) -----------------
@app.exception_handler(RegleMetierError)
async def erreur_regle(_: Request, exc: RegleMetierError):
    return JSONResponse(status_code=409, content={"detail": str(exc), "code": exc.code})


@app.exception_handler(IntrouvableError)
async def erreur_introuvable(_: Request, exc: IntrouvableError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(TropDeTentativesError)
async def erreur_tentatives(_: Request, exc: TropDeTentativesError):
    return JSONResponse(status_code=429, content={"detail": str(exc)})


@app.exception_handler(CsrfInvalideError)
async def erreur_csrf(_: Request, exc: CsrfInvalideError):
    return HTMLResponse(
        "<!doctype html><html lang='fr'><head><meta charset='utf-8'><title>Requête refusée</title></head>"
        "<body><h1>Requête refusée</h1><p>Jeton de sécurité (CSRF) absent ou invalide. "
        "<a href='/'>Revenir à l'accueil</a> et réessayer.</p></body></html>",
        status_code=403,
    )


@app.exception_handler(DataError)
@app.exception_handler(OverflowError)
async def erreur_valeur_hors_limites(_: Request, exc: Exception):
    """Filet de sécurité : une valeur que la base ne peut pas représenter -> 422 (jamais 500)."""
    logger.warning("Valeur hors limites refusée : %s", exc.__class__.__name__)
    return JSONResponse(status_code=422, content={"detail": "Paramètre hors des limites autorisées"})


@app.exception_handler(OperationalError)
async def erreur_base_indisponible(_: Request, exc: OperationalError):
    """Base de données injoignable (panne, redémarrage) : 503 explicite, sans détail technique."""
    logger.error("Base de données indisponible : %s", exc.__class__.__name__)
    return JSONResponse(status_code=503, content={"detail": "Service temporairement indisponible"},
                        headers={"Retry-After": "5"})


@app.exception_handler(Exception)
async def erreur_inattendue(_: Request, exc: Exception):
    logger.exception("Erreur interne", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur"})


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(Path(__file__).parent / "static" / "favicon.svg", media_type="image/svg+xml")


@app.get("/health", tags=["Supervision"])
def health():
    return {"statut": "ok"}
