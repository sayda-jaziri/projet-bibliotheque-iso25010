"""Fixtures partagées. La base de test est une base SQLite en mémoire, recréée à chaque test."""

import os

os.environ["DATABASE_URL"] = "sqlite://"  # AVANT d'importer l'application
os.environ.setdefault("SECRET_KEY", "cle-de-test-suffisamment-longue-pour-hs256")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Exemplaire, Livre, Role, Utilisateur  # noqa: E402
from app.security import creer_token, hacher_mot_de_passe  # noqa: E402

MDP_TEST = "MotDePasse123!"


@pytest.fixture(autouse=True)
def base_vide():
    from app.security import limiteur_connexion

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiteur_connexion.reinitialiser()
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


class ClientNavigateur(TestClient):
    """Se comporte comme un navigateur sur les formulaires HTML : il renvoie le jeton CSRF reçu
    (cookie + champ caché). Les tests de tests/integration/test_csrf.py vérifient le refus sans jeton.
    Passer `sans_csrf=True` pour envoyer un formulaire brut."""

    def post(self, url, *args, sans_csrf: bool = False, **kwargs):
        formulaire = not str(url).startswith("/api") and "json" not in kwargs and "content" not in kwargs
        if formulaire and not sans_csrf:
            if "csrf_token" not in self.cookies:
                self.get("/connexion")
            donnees = dict(kwargs.get("data") or {})
            donnees.setdefault("csrf_token", self.cookies["csrf_token"])
            kwargs["data"] = donnees
        return super().post(url, *args, **kwargs)


@pytest.fixture
def client():
    with ClientNavigateur(app) as c:
        yield c


def creer_utilisateur(db, role: Role, email: str, nom: str = "Test") -> Utilisateur:
    u = Utilisateur(email=email, nom=nom, role=role,
                    mot_de_passe_hash=hacher_mot_de_passe(MDP_TEST))
    db.add(u)
    db.commit()
    return u


def entetes(utilisateur: Utilisateur) -> dict:
    return {"Authorization": f"Bearer {creer_token(utilisateur)}"}


@pytest.fixture
def admin(db):
    return creer_utilisateur(db, Role.ADMIN, "admin@test.tn", "Admin")


@pytest.fixture
def biblio(db):
    return creer_utilisateur(db, Role.BIBLIOTHECAIRE, "biblio@test.tn", "Biblio")


@pytest.fixture
def adherent(db):
    return creer_utilisateur(db, Role.ADHERENT, "adh@test.tn", "Ali")


@pytest.fixture
def h_admin(admin):
    return entetes(admin)


@pytest.fixture
def h_biblio(biblio):
    return entetes(biblio)


@pytest.fixture
def h_adherent(adherent):
    return entetes(adherent)


def creer_livre(db, isbn: str, titre: str, nb_exemplaires: int = 1, categorie: str = "Info") -> Livre:
    livre = Livre(isbn=isbn, titre=titre, categorie=categorie)
    db.add(livre)
    db.flush()
    for i in range(nb_exemplaires):
        db.add(Exemplaire(livre_id=livre.id, code=f"EX-{isbn}-{i}"))
    db.commit()
    return livre


@pytest.fixture
def livres(db):
    """5 livres, 1 exemplaire chacun (ISBN-13 valides)."""
    isbns = ["9782070360024", "9782253006329", "9782070413119", "9782266111560", "9782070368228"]
    return [creer_livre(db, isbn, f"Livre {i}") for i, isbn in enumerate(isbns)]
