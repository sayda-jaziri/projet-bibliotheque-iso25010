"""Connexion à la base de données (SQLAlchemy 2)."""

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


def _creer_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if url in ("sqlite://", "sqlite:///:memory:"):
            # Base en mémoire partagée par toutes les connexions (utilisée par les tests).
            kwargs["poolclass"] = StaticPool
        moteur = create_engine(url, **kwargs)

        @event.listens_for(moteur, "connect")
        def _activer_cles_etrangeres(dbapi_conn, _):
            curseur = dbapi_conn.cursor()
            curseur.execute("PRAGMA foreign_keys=ON")
            curseur.close()

        return moteur
    return create_engine(url, pool_pre_ping=True)


engine = _creer_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
