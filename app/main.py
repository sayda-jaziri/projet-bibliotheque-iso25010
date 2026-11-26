"""Point d'entrée de l'application FastAPI."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routes import auth, catalogue, dashboard, pages, prets, utilisateurs
from app.services.erreurs import IntrouvableError, RegleMetierError

logger = logging.getLogger("bibliotheque")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Squelette : création des tables au démarrage. Pour un vrai projet, passer à Alembic.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Bibliothèque – Projet ISO 25010", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

for module in (auth, utilisateurs, catalogue, prets, dashboard, pages):
    app.include_router(module.router)


# --- Sécurité : en-têtes HTTP (cf. TP3, test D01) -----------------------------------------
CSP_APPLI = "default-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
# Swagger UI (/docs) charge ses fichiers depuis un CDN : CSP plus large uniquement sur ces pages.
CSP_DOCS = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; frame-ancestors 'none'")


@app.middleware("http")
async def entetes_securite(request: Request, call_next):
    reponse = await call_next(request)
    docs = request.url.path in ("/docs", "/redoc")
    reponse.headers["Content-Security-Policy"] = CSP_DOCS if docs else CSP_APPLI
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["Referrer-Policy"] = "same-origin"
    reponse.headers["Cache-Control"] = "no-store"
    return reponse


# --- Erreurs : jamais de trace technique renvoyée au client (TP3, test D06) -----------------
@app.exception_handler(RegleMetierError)
async def erreur_regle(_: Request, exc: RegleMetierError):
    return JSONResponse(status_code=409, content={"detail": str(exc), "code": exc.code})


@app.exception_handler(IntrouvableError)
async def erreur_introuvable(_: Request, exc: IntrouvableError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def erreur_inattendue(_: Request, exc: Exception):
    logger.exception("Erreur interne", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur"})


@app.get("/health", tags=["Supervision"])
def health():
    return {"statut": "ok"}
