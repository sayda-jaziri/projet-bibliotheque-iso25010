"""Auteurs, livres (recherche paginée) et exemplaires."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app import schemas
from app.database import get_db
from app.models import Auteur, Exemplaire, Livre, Utilisateur
from app.security import PERSONNEL, get_current_user, require_role
from app.services import audit, regles
from app.services.erreurs import IntrouvableError, RegleMetierError

router = APIRouter(prefix="/api", tags=["Catalogue"])
personnel = require_role(*PERSONNEL)


# ======================================================================= Auteurs
@router.get("/auteurs", response_model=list[schemas.AuteurOut])
def lister_auteurs(db: Session = Depends(get_db), _: Utilisateur = Depends(get_current_user)):
    return db.scalars(select(Auteur).order_by(Auteur.nom)).all()


@router.post("/auteurs", response_model=schemas.AuteurOut, status_code=status.HTTP_201_CREATED)
def creer_auteur(donnees: schemas.AuteurIn, db: Session = Depends(get_db),
                 acteur: Utilisateur = Depends(personnel)):
    auteur = Auteur(nom=donnees.nom)
    db.add(auteur)
    db.flush()
    audit.journaliser(db, acteur, "AUTEUR_CREE", "Auteur", auteur.id)
    db.commit()
    return auteur


def _charger_auteur(db: Session, auteur_id: schemas.Identifiant) -> Auteur:
    auteur = db.get(Auteur, auteur_id)
    if auteur is None:
        raise IntrouvableError("Auteur introuvable")
    return auteur


@router.get("/auteurs/{auteur_id}", response_model=schemas.AuteurOut)
def lire_auteur(auteur_id: schemas.Identifiant, db: Session = Depends(get_db),
                _: Utilisateur = Depends(get_current_user)):
    return _charger_auteur(db, auteur_id)


@router.put("/auteurs/{auteur_id}", response_model=schemas.AuteurOut)
def modifier_auteur(auteur_id: schemas.Identifiant, donnees: schemas.AuteurIn, db: Session = Depends(get_db),
                    acteur: Utilisateur = Depends(personnel)):
    auteur = _charger_auteur(db, auteur_id)
    auteur.nom = donnees.nom
    audit.journaliser(db, acteur, "AUTEUR_MODIFIE", "Auteur", auteur.id)
    db.commit()
    return auteur


@router.delete("/auteurs/{auteur_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_auteur(auteur_id: schemas.Identifiant, db: Session = Depends(get_db),
                     acteur: Utilisateur = Depends(personnel)):
    auteur = _charger_auteur(db, auteur_id)
    db.delete(auteur)
    audit.journaliser(db, acteur, "AUTEUR_SUPPRIME", "Auteur", auteur_id)
    db.commit()


# ======================================================================= Livres
def _charger_livre(db: Session, livre_id: schemas.Identifiant) -> Livre:
    livre = db.get(Livre, livre_id)
    if livre is None:
        raise IntrouvableError("Livre introuvable")
    return livre


def _appliquer(db: Session, livre: Livre, donnees: schemas.LivreIn):
    isbn = regles.normaliser_isbn(donnees.isbn)
    if not regles.isbn13_valide(isbn):
        raise RegleMetierError("RM6", "ISBN-13 invalide (clé de contrôle incorrecte)")
    existant = db.scalar(select(Livre).where(Livre.isbn == isbn))
    if existant is not None and existant.id != livre.id:
        raise RegleMetierError("RM6", "Un livre avec cet ISBN existe déjà")
    auteurs = db.scalars(select(Auteur).where(Auteur.id.in_(donnees.auteur_ids))).all()
    if len(auteurs) != len(set(donnees.auteur_ids)):
        raise IntrouvableError("Auteur introuvable")
    livre.isbn = isbn
    livre.titre = donnees.titre
    livre.categorie = donnees.categorie
    livre.annee = donnees.annee
    livre.auteurs = list(auteurs)


@router.get("/livres", response_model=schemas.PageLivres)
def rechercher_livres(
    q: str | None = Query(default=None, max_length=100, description="Titre ou ISBN"),
    categorie: str | None = Query(default=None, max_length=80),
    auteur: str | None = Query(default=None, max_length=150),
    disponible: bool | None = None,
    page: int = Query(default=1, ge=1),
    taille: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    """Recherche paginée (entité à fort volume). Les paramètres sont toujours liés (pas d'injection SQL)."""
    requete = select(Livre)
    if q:
        motif = f"%{q}%"
        requete = requete.where(or_(Livre.titre.ilike(motif), Livre.isbn.ilike(motif)))
    if categorie:
        requete = requete.where(Livre.categorie == categorie)
    if auteur:
        requete = requete.where(Livre.auteurs.any(Auteur.nom.ilike(f"%{auteur}%")))
    if disponible is not None:
        dispo = Livre.exemplaires.any(Exemplaire.disponible.is_(True))
        requete = requete.where(dispo if disponible else ~dispo)

    total = db.scalar(select(func.count()).select_from(requete.subquery()))
    livres = db.scalars(
        requete.options(selectinload(Livre.auteurs), selectinload(Livre.exemplaires))
        .order_by(Livre.titre, Livre.id)
        .offset((page - 1) * taille)
        .limit(taille)
    ).all()
    return schemas.PageLivres(items=livres, total=total, page=page, taille=taille)


@router.get("/livres/{livre_id}", response_model=schemas.LivreOut)
def lire_livre(livre_id: schemas.Identifiant, db: Session = Depends(get_db),
               _: Utilisateur = Depends(get_current_user)):
    return _charger_livre(db, livre_id)


@router.post("/livres", response_model=schemas.LivreOut, status_code=status.HTTP_201_CREATED)
def creer_livre(donnees: schemas.LivreIn, db: Session = Depends(get_db),
                acteur: Utilisateur = Depends(personnel)):
    livre = Livre()
    _appliquer(db, livre, donnees)
    db.add(livre)
    db.flush()
    audit.journaliser(db, acteur, "LIVRE_CREE", "Livre", livre.id, f"isbn={livre.isbn}")
    db.commit()
    return livre


@router.put("/livres/{livre_id}", response_model=schemas.LivreOut)
def modifier_livre(livre_id: schemas.Identifiant, donnees: schemas.LivreIn, db: Session = Depends(get_db),
                   acteur: Utilisateur = Depends(personnel)):
    livre = _charger_livre(db, livre_id)
    _appliquer(db, livre, donnees)
    audit.journaliser(db, acteur, "LIVRE_MODIFIE", "Livre", livre.id)
    db.commit()
    return livre


@router.delete("/livres/{livre_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_livre(livre_id: schemas.Identifiant, db: Session = Depends(get_db),
                    acteur: Utilisateur = Depends(personnel)):
    livre = _charger_livre(db, livre_id)
    if any(e.prets for e in livre.exemplaires):
        raise RegleMetierError("INT1", "Livre avec historique de prêts : suppression impossible")
    db.delete(livre)
    audit.journaliser(db, acteur, "LIVRE_SUPPRIME", "Livre", livre_id)
    db.commit()


# ======================================================================= Exemplaires
@router.get("/livres/{livre_id}/exemplaires", response_model=list[schemas.ExemplaireOut])
def lister_exemplaires(livre_id: schemas.Identifiant, db: Session = Depends(get_db),
                       _: Utilisateur = Depends(get_current_user)):
    return _charger_livre(db, livre_id).exemplaires


@router.post("/livres/{livre_id}/exemplaires", response_model=schemas.ExemplaireOut,
             status_code=status.HTTP_201_CREATED)
def ajouter_exemplaire(livre_id: schemas.Identifiant, donnees: schemas.ExemplaireIn,
                       db: Session = Depends(get_db),
                       acteur: Utilisateur = Depends(personnel)):
    _charger_livre(db, livre_id)
    if db.scalar(select(Exemplaire).where(Exemplaire.code == donnees.code)):
        raise RegleMetierError("RM6", "Ce code d'exemplaire existe déjà")
    exemplaire = Exemplaire(livre_id=livre_id, code=donnees.code)
    db.add(exemplaire)
    db.flush()
    audit.journaliser(db, acteur, "EXEMPLAIRE_CREE", "Exemplaire", exemplaire.id)
    db.commit()
    return exemplaire


@router.delete("/exemplaires/{exemplaire_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_exemplaire(exemplaire_id: schemas.Identifiant, db: Session = Depends(get_db),
                         acteur: Utilisateur = Depends(personnel)):
    exemplaire = db.get(Exemplaire, exemplaire_id)
    if exemplaire is None:
        raise IntrouvableError("Exemplaire introuvable")
    if exemplaire.prets:
        raise RegleMetierError("INT1", "Exemplaire avec historique de prêts : suppression impossible")
    db.delete(exemplaire)
    audit.journaliser(db, acteur, "EXEMPLAIRE_SUPPRIME", "Exemplaire", exemplaire_id)
    db.commit()
