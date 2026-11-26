"""Erreurs métier, transformées en réponses HTTP dans app/main.py."""


class RegleMetierError(Exception):
    """Une règle métier est violée -> HTTP 409. `code` = identifiant de la règle (RM1, WF1...)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class IntrouvableError(Exception):
    """Ressource inexistante -> HTTP 404."""


class TropDeTentativesError(Exception):
    """Trop d'échecs de connexion -> HTTP 429 (anti force brute)."""


class CsrfInvalideError(Exception):
    """Formulaire soumis sans jeton anti-CSRF valide -> HTTP 403."""
