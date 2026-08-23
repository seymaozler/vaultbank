from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".envs/.env.local",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---
    ENVIRONMENT: str = "local"
    DEBUG: bool = False

    # --- Database ---
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    DATABASE_URL: str

    # --- Redis ---
    REDIS_URL: str

    # --- RabbitMQ (Celery broker) ---
    RABBITMQ_URL: str

    # --- JWT ---
    # Used only for single-use tokens: account activation, password reset.
    # Must never be usable to forge a session token.
    JWT_SECRET_KEY: str

    # Used only for session tokens: access + refresh.
    # Kept separate from JWT_SECRET_KEY so a leaked activation token
    # can never be replayed as a session token.
    SIGNING_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Email ---
    # example.com is reserved for documentation/testing (RFC 2606) and
    # passes real email validation — unlike .local, which is a reserved
    # TLD (RFC 6761) that fastapi-mail's EmailStr validator rejects outright.
    MAIL_FROM: str = "noreply@example.com"
    MAIL_FROM_NAME: str = "VaultBank"

    # Local: Mailpit (no auth needed, see core/emails/config.py)
    SMTP_HOST: str = "mailpit"
    SMTP_PORT: int = 1025

    # Production: Mailgun — required only when ENVIRONMENT == "production"
    MAILGUN_SMTP_SERVER: str = ""
    MAILGUN_SMTP_PORT: int = 587
    MAILGUN_SMTP_USERNAME: str = ""
    MAILGUN_SMTP_PASSWORD: str = ""


settings = Settings()