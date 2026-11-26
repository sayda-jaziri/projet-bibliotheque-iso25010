"""Journal d'audit des actions sensibles."""

from sqlalchemy.orm import Session

from app.models import AuditLog, Utilisateur


def journaliser(
    db: Session,
    acteur: Utilisateur | None,
    action: str,
    entite: str,
    entite_id: int | None = None,
    details: str = "",
) -> AuditLog:
    """Ajoute une ligne d'audit dans la transaction en cours (le commit est fait par l'appelant)."""
    ligne = AuditLog(
        utilisateur_id=acteur.id if acteur else None,
        action=action,
        entite=entite,
        entite_id=entite_id,
        details=details[:500],
    )
    db.add(ligne)
    return ligne
