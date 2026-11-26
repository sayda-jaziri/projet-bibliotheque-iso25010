"""Entités métier.

Relations :
- Livre N-N Auteur (table livre_auteur)
- Livre 1-N Exemplaire
- Utilisateur (adhérent) 1-N Pret ; Exemplaire 1-N Pret
- Pret 1-1 Penalite
- Utilisateur (adhérent) 1-N Reservation ; Livre 1-N Reservation
"""

import enum
from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def maintenant() -> datetime:
    return datetime.now(UTC)


class Role(enum.StrEnum):
    ADMIN = "ADMIN"
    BIBLIOTHECAIRE = "BIBLIOTHECAIRE"
    ADHERENT = "ADHERENT"


class StatutPret(enum.StrEnum):
    EN_COURS = "EN_COURS"
    EN_RETARD = "EN_RETARD"
    RENDU = "RENDU"
    CLOTURE = "CLOTURE"


class StatutReservation(enum.StrEnum):
    EN_ATTENTE = "EN_ATTENTE"
    ANNULEE = "ANNULEE"
    SATISFAITE = "SATISFAITE"


livre_auteur = Table(
    "livre_auteur",
    Base.metadata,
    Column("livre_id", ForeignKey("livres.id", ondelete="CASCADE"), primary_key=True),
    Column("auteur_id", ForeignKey("auteurs.id", ondelete="CASCADE"), primary_key=True),
)


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)  # RM6
    nom: Mapped[str] = mapped_column(String(120))
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.ADHERENT)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)

    prets: Mapped[list["Pret"]] = relationship(back_populates="adherent")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="adherent")


class Auteur(Base):
    __tablename__ = "auteurs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(150), index=True)

    livres: Mapped[list["Livre"]] = relationship(secondary=livre_auteur, back_populates="auteurs")


class Livre(Base):
    __tablename__ = "livres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    isbn: Mapped[str] = mapped_column(String(13), unique=True, index=True)  # RM6
    titre: Mapped[str] = mapped_column(String(255), index=True)
    categorie: Mapped[str] = mapped_column(String(80), index=True)
    annee: Mapped[int | None] = mapped_column(Integer, nullable=True)

    auteurs: Mapped[list[Auteur]] = relationship(secondary=livre_auteur, back_populates="livres")
    exemplaires: Mapped[list["Exemplaire"]] = relationship(
        back_populates="livre", cascade="all, delete-orphan"
    )

    @property
    def nb_exemplaires(self) -> int:
        return len(self.exemplaires)

    @property
    def nb_disponibles(self) -> int:
        return sum(1 for e in self.exemplaires if e.disponible)


class Exemplaire(Base):
    __tablename__ = "exemplaires"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    livre_id: Mapped[int] = mapped_column(ForeignKey("livres.id", ondelete="CASCADE"), index=True)
    disponible: Mapped[bool] = mapped_column(Boolean, default=True)

    livre: Mapped[Livre] = relationship(back_populates="exemplaires")
    prets: Mapped[list["Pret"]] = relationship(back_populates="exemplaire")


class Pret(Base):
    __tablename__ = "prets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    adherent_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    exemplaire_id: Mapped[int] = mapped_column(ForeignKey("exemplaires.id"), index=True)
    date_emprunt: Mapped[date] = mapped_column(Date)
    date_retour_prevue: Mapped[date] = mapped_column(Date)
    date_retour: Mapped[date | None] = mapped_column(Date, nullable=True)
    statut: Mapped[StatutPret] = mapped_column(
        Enum(StatutPret), default=StatutPret.EN_COURS, index=True
    )

    adherent: Mapped[Utilisateur] = relationship(back_populates="prets")
    exemplaire: Mapped[Exemplaire] = relationship(back_populates="prets")
    penalite: Mapped["Penalite | None"] = relationship(back_populates="pret", uselist=False)


class Penalite(Base):
    __tablename__ = "penalites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pret_id: Mapped[int] = mapped_column(ForeignKey("prets.id"), unique=True)
    montant: Mapped[float] = mapped_column(Float)
    payee: Mapped[bool] = mapped_column(Boolean, default=False)

    pret: Mapped[Pret] = relationship(back_populates="penalite")


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    adherent_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    livre_id: Mapped[int] = mapped_column(ForeignKey("livres.id", ondelete="CASCADE"), index=True)
    date_reservation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant)
    statut: Mapped[StatutReservation] = mapped_column(
        Enum(StatutReservation), default=StatutReservation.EN_ATTENTE
    )

    adherent: Mapped[Utilisateur] = relationship(back_populates="reservations")
    livre: Mapped[Livre] = relationship()


class AuditLog(Base):
    """Journal d'audit : qui a fait quoi, quand."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateurs.id"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(50), index=True)
    entite: Mapped[str] = mapped_column(String(50))
    entite_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str] = mapped_column(String(500), default="")
    horodatage: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, index=True
    )
