"""Tableau de bord (indicateurs agrégés + filtres) et consultation du journal d'audit."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.models import AuditLog, Exemplaire, Livre, Penalite, Pret, Role, StatutPret, Utilisateur
from app.security import PERSONNEL, require_role

router = APIRouter(prefix="/api", tags=["Tableau de bord et audit"])


def calculer_indicateurs(db: Session, debut: date | None = None, fin: date | None = None,
                         categorie: str | None = None) -> schemas.DashboardOut:
    prets_filtres = select(Pret).join(Exemplaire).join(Livre)
    if debut:
        prets_filtres = prets_filtres.where(Pret.date_emprunt >= debut)
    if fin:
        prets_filtres = prets_filtres.where(Pret.date_emprunt <= fin)
    if categorie:
        prets_filtres = prets_filtres.where(Livre.categorie == categorie)
    sous = prets_filtres.subquery()

    def compter(*conditions) -> int:
        return db.scalar(select(func.count()).select_from(sous).where(*conditions)) or 0

    total = compter()
    en_cours = compter(sous.c.statut == StatutPret.EN_COURS)
    en_retard = compter(sous.c.statut == StatutPret.EN_RETARD)
    # Taux de retard = prêts en retard (actuels ou passés avec pénalité) / prêts de la période
    avec_penalite = db.scalar(
        select(func.count()).select_from(Penalite).where(Penalite.pret_id.in_(select(sous.c.id)))
    ) or 0
    taux = round((en_retard + avec_penalite) / total, 3) if total else 0.0

    top = db.execute(
        select(Livre.id, Livre.titre, func.count(sous.c.id).label("nb"))
        .join(Exemplaire, Exemplaire.livre_id == Livre.id)
        .join(sous, sous.c.exemplaire_id == Exemplaire.id)
        .group_by(Livre.id, Livre.titre)
        .order_by(func.count(sous.c.id).desc(), Livre.titre)
        .limit(5)
    ).all()

    return schemas.DashboardOut(
        nb_livres=db.scalar(select(func.count(Livre.id))) or 0,
        nb_adherents=db.scalar(
            select(func.count(Utilisateur.id)).where(Utilisateur.role == Role.ADHERENT)
        ) or 0,
        prets_en_cours=en_cours,
        prets_en_retard=en_retard,
        taux_retard=taux,
        penalites_impayees=float(
            db.scalar(
                select(func.coalesce(func.sum(Penalite.montant), 0.0)).where(
                    Penalite.payee.is_(False)
                )
            )
        ),
        prets_periode=total,
        top_livres=[schemas.TopLivre(livre_id=i, titre=t, nb_prets=n) for i, t, n in top],
    )


@router.get("/dashboard", response_model=schemas.DashboardOut)
def dashboard(debut: date | None = None, fin: date | None = None,
              categorie: str | None = Query(default=None, max_length=80),
              db: Session = Depends(get_db), _: Utilisateur = Depends(require_role(*PERSONNEL))):
    return calculer_indicateurs(db, debut, fin, categorie)


@router.get("/audit", response_model=list[schemas.AuditOut])
def journal(action: str | None = Query(default=None, max_length=50),
            utilisateur_id: int | None = Query(default=None, ge=1, le=schemas.ID_MAX),
            page: int = Query(default=1, ge=1), taille: int = Query(default=50, ge=1, le=200),
            db: Session = Depends(get_db), _: Utilisateur = Depends(require_role(Role.ADMIN))):
    requete = select(AuditLog).order_by(AuditLog.id.desc())
    if action:
        requete = requete.where(AuditLog.action == action)
    if utilisateur_id:
        requete = requete.where(AuditLog.utilisateur_id == utilisateur_id)
    return db.scalars(requete.offset((page - 1) * taille).limit(taille)).all()
