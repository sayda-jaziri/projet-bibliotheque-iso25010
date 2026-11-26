"""Schémas Pydantic : validation des entrées et format des sorties de l'API."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import Role, StatutPret, StatutReservation


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Authentification / utilisateurs -------------------------------------------------
class ConnexionIn(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=1, max_length=64)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - type de jeton, pas un secret
    role: Role


class UtilisateurIn(BaseModel):
    email: EmailStr
    nom: str = Field(min_length=2, max_length=120)
    mot_de_passe: str = Field(min_length=8, max_length=64)
    role: Role = Role.ADHERENT


class UtilisateurOut(ORM):
    id: int
    email: str
    nom: str
    role: Role
    actif: bool


class RoleIn(BaseModel):
    role: Role


# --- Catalogue ------------------------------------------------------------------------
class AuteurIn(BaseModel):
    nom: str = Field(min_length=2, max_length=150)


class AuteurOut(ORM):
    id: int
    nom: str


class LivreIn(BaseModel):
    isbn: str = Field(min_length=10, max_length=17)
    titre: str = Field(min_length=1, max_length=255)
    categorie: str = Field(min_length=2, max_length=80)
    annee: int | None = Field(default=None, ge=1400, le=2100)
    auteur_ids: list[int] = Field(default_factory=list)


class LivreOut(ORM):
    id: int
    isbn: str
    titre: str
    categorie: str
    annee: int | None
    auteurs: list[AuteurOut]
    nb_exemplaires: int
    nb_disponibles: int


class PageLivres(BaseModel):
    items: list[LivreOut]
    total: int
    page: int
    taille: int


class ExemplaireIn(BaseModel):
    code: str = Field(min_length=2, max_length=40)


class ExemplaireOut(ORM):
    id: int
    code: str
    livre_id: int
    disponible: bool


# --- Prêts / pénalités / réservations ---------------------------------------------------
class PretIn(BaseModel):
    adherent_id: int
    exemplaire_id: int


class PenaliteOut(ORM):
    id: int
    montant: float
    payee: bool


class PretOut(ORM):
    id: int
    adherent_id: int
    exemplaire_id: int
    date_emprunt: date
    date_retour_prevue: date
    date_retour: date | None
    statut: StatutPret
    penalite: PenaliteOut | None = None


class ReservationIn(BaseModel):
    livre_id: int


class ReservationOut(ORM):
    id: int
    adherent_id: int
    livre_id: int
    date_reservation: datetime
    statut: StatutReservation


# --- Tableau de bord / audit -----------------------------------------------------------
class TopLivre(BaseModel):
    livre_id: int
    titre: str
    nb_prets: int


class DashboardOut(BaseModel):
    nb_livres: int
    nb_adherents: int
    prets_en_cours: int
    prets_en_retard: int
    taux_retard: float
    penalites_impayees: float
    prets_periode: int
    top_livres: list[TopLivre]


class AuditOut(ORM):
    id: int
    utilisateur_id: int | None
    action: str
    entite: str
    entite_id: int | None
    details: str
    horodatage: datetime
