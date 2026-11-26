"""Données de démonstration / de test de charge (idempotent : ne fait rien si déjà rempli).

    python -m scripts.seed                 # 200 livres
    python -m scripts.seed --livres 10000  # pour les tests de performance

Comptes créés (valeurs de TEST uniquement, à ne jamais utiliser en production) :
    admin@biblio.tn  / Admin1234!
    biblio@biblio.tn / Biblio1234!
    adh1@biblio.tn … adh20@biblio.tn / Adherent1234!
"""

import argparse
import random
from datetime import date, timedelta

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Auteur, Exemplaire, Livre, Role, Utilisateur
from app.security import hacher_mot_de_passe
from app.services import prets
from app.services.erreurs import RegleMetierError
from app.services.regles import cle_isbn13

CATEGORIES = ["Roman", "Informatique", "Histoire", "Sciences", "Jeunesse", "Philosophie"]
MOTS = ["Python", "Données", "Histoire", "Voyage", "Algo", "Test", "Roman", "Nuit", "Mer", "Ville"]


def isbn(n: int) -> str:
    base = f"978{n:09d}"
    return base + cle_isbn13(base)


def main(nb_livres: int):
    Base.metadata.create_all(engine)
    rng = random.Random(42)  # noqa: S311  # nosec B311 - données de démo
    with SessionLocal() as db:
        if db.scalar(select(Utilisateur).where(Utilisateur.email == "admin@biblio.tn")):
            print("Données déjà présentes : rien à faire.")
            return

        db.add_all([
            Utilisateur(email="admin@biblio.tn", nom="Admin", role=Role.ADMIN,
                        mot_de_passe_hash=hacher_mot_de_passe("Admin1234!")),
            Utilisateur(email="biblio@biblio.tn", nom="Bibliothécaire", role=Role.BIBLIOTHECAIRE,
                        mot_de_passe_hash=hacher_mot_de_passe("Biblio1234!")),
        ])
        hash_adh = hacher_mot_de_passe("Adherent1234!")
        db.add_all([
            Utilisateur(email=f"adh{i}@biblio.tn", nom=f"Adhérent {i}", role=Role.ADHERENT,
                        mot_de_passe_hash=hash_adh)
            for i in range(1, 21)
        ])

        auteurs = [Auteur(nom=f"Auteur {i}") for i in range(1, 101)]
        db.add_all(auteurs)
        db.flush()

        for i in range(1, nb_livres + 1):
            livre = Livre(
                isbn=isbn(i),
                titre=f"Livre {i} – {rng.choice(MOTS)} {rng.choice(MOTS)}",
                categorie=rng.choice(CATEGORIES),
                annee=rng.randint(1950, 2026),
                auteurs=rng.sample(auteurs, k=rng.randint(1, 2)),
            )
            livre.exemplaires = [Exemplaire(code=f"EX-{i}-{j}") for j in range(rng.randint(1, 3))]
            db.add(livre)
            if i % 1000 == 0:
                db.flush()
        db.commit()

        # Quelques prêts de démonstration (dont certains en retard) pour le tableau de bord
        biblio = db.scalar(select(Utilisateur).where(Utilisateur.email == "biblio@biblio.tn"))
        adherents = db.scalars(select(Utilisateur).where(Utilisateur.role == Role.ADHERENT)).all()
        exemplaires = db.scalars(select(Exemplaire).order_by(Exemplaire.id).limit(24)).all()
        nb_prets = 0
        for i, exemplaire in enumerate(exemplaires):
            adherent = adherents[i % len(adherents)]
            debut = date.today() - timedelta(days=rng.randint(0, 25))
            try:
                prets.emprunter(db, adherent.id, exemplaire.id, biblio, aujourd_hui=debut)
                nb_prets += 1
            except RegleMetierError:
                pass  # règle métier respectée (ex. limite de 3 prêts) : on passe
        prets.marquer_retards(db, biblio)
        print(f"OK : 22 utilisateurs, 100 auteurs, {nb_livres} livres, {nb_prets} prêts créés.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--livres", type=int, default=200)
    main(parser.parse_args().livres)
