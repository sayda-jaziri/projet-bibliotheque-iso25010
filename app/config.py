"""Configuration lue depuis les variables d'environnement (voir .env.example)."""

import os


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./bibliotheque.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-uniquement-a-changer-en-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
    # True en production (HTTPS) : le cookie n'est alors envoyé qu'en HTTPS.
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() == "true"


settings = Settings()
