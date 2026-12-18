from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://sonicband:sonicband@localhost:5432/sonicband"
    )

    jwt_secret: str = "a-changer-en-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    cors_origins: str = "http://localhost:8080,http://127.0.0.1:8080"

    # Envoi d'e-mails. Sans SMTP_HOST, les fonctions par e-mail sont désactivées.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Identifiant client Web de Google. Vide : le bouton Google est masqué.
    google_client_id: str = ""

    # Tâche de fond des rappels d'évènements (coupée pendant les tests).
    rappels_automatiques: bool = True

    @property
    def expediteur(self) -> str:
        return self.smtp_from or self.smtp_user

    @property
    def courriel_configure(self) -> bool:
        return bool(self.smtp_host and self.expediteur)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


LONGUEUR_MIN_SECRET = 32


def verifier_secret(settings: Settings) -> None:
    """Refuse de démarrer avec une clé trop courte : elle signe les jetons et les codes."""
    if len(settings.jwt_secret) < LONGUEUR_MIN_SECRET:
        raise RuntimeError(
            f"JWT_SECRET doit faire au moins {LONGUEUR_MIN_SECRET} caractères : "
            "openssl rand -hex 32"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
