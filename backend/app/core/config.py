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
    SITE_NAME: str = "VaultBank"
    SUPPORT_EMAIL: str = "support@example.com"
    # Traefik routes api.localhost -> the api service locally; overridden
    # with the real domain in .env.production.
    API_BASE_URL: str = "http://api.localhost"
    API_V1_STR: str = "/api/v1"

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
    ACTIVATION_TOKEN_EXPIRE_MINUTES: int = 60
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30
    OTP_EXPIRATION_MINUTES: int = 5

    # --- Account lockout ---
    MAX_FAILED_LOGIN_ATTEMPTS: int = 3
    LOCKOUT_DURATION_MINUTES: int = 30

    # --- Cookies ---
    COOKIE_ACCESS_NAME: str = "access_token"
    COOKIE_REFRESH_NAME: str = "refresh_token"
    COOKIE_LOGGED_IN_NAME: str = "logged_in"
    COOKIE_PATH: str = "/"
    # False locally (plain HTTP over .localhost) — MUST be True in
    # production (cookies only sent over HTTPS).
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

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

    # --- Image upload ---
    MAX_FILE_SIZE: int = 5 * 1024 * 1024  # 5MB, in bytes
    MAX_DIMENSION: int = 4000  # px, per side
    ALLOWED_MIME_TYPES: list[str] = ["image/jpeg", "image/jpg", "image/png"]

    # --- Cloudinary ---
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    # --- Bank account numbering ---
    BANK_CODE: str = "001"
    BANK_BRANCH_CODE: str = "01"
    CURRENCY_CODE_USD: str = "840"
    CURRENCY_CODE_EUR: str = "978"
    CURRENCY_CODE_GBP: str = "826"
    CURRENCY_CODE_KES: str = "404"
    MAX_BANK_ACCOUNTS: int = 5


settings = Settings()