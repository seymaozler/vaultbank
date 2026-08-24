import random
import string
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Response

from backend.app.core.config import settings

_ph = PasswordHasher()

def generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def generate_password_hash(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return _ph.verify(hashed_password, password)
    except VerifyMismatchError:
        return False

def generate_username() -> str:
    words = settings.SITE_NAME.split()
    prefix = "".join(word[0] for word in words).upper()
    remaining_length = 12 - len(prefix) - 1
    random_string = "".join(
        random.choices(string.ascii_uppercase + string.digits, k=remaining_length)
    )
    return f"{prefix}-{random_string}"


def create_activation_token(id: uuid.UUID) -> str:
    payload = {
        "id": str(id),
        "type": "activation",
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=settings.ACTIVATION_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_password_reset_token(id: uuid.UUID) -> str:
    payload = {
        "id": str(id),
        "type": "password_reset",
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_jwt_token(id: uuid.UUID, token_type: str) -> str:
    if token_type == settings.COOKIE_ACCESS_NAME:
        expire_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    else:
        expire_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    payload = {
        "id": str(id),
        "type": token_type,
        "exp": datetime.now(timezone.utc) + expire_delta,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SIGNING_KEY, algorithm=settings.JWT_ALGORITHM)


def set_auth_cookies(
    response: Response, access_token: str, refresh_token: str | None = None
) -> None:
    cookie_settings = {
        "path": settings.COOKIE_PATH,
        "secure": settings.COOKIE_SECURE,
        "httponly": True,
        "samesite": settings.COOKIE_SAMESITE,
    }

    response.set_cookie(
        settings.COOKIE_ACCESS_NAME,
        access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **cookie_settings,
    )

    if refresh_token:
        response.set_cookie(
            settings.COOKIE_REFRESH_NAME,
            refresh_token,
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            **cookie_settings,
        )

    # Deliberately NOT httponly — the frontend needs to read this without
    # ever touching the real JWTs, see NOTES.md Stage 3.3.
    logged_in_settings = {**cookie_settings, "httponly": False}
    response.set_cookie(
        settings.COOKIE_LOGGED_IN_NAME,
        "true",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **logged_in_settings,
    )


def delete_auth_cookies(response: Response) -> None:
    response.delete_cookie(settings.COOKIE_ACCESS_NAME, path=settings.COOKIE_PATH)
    response.delete_cookie(settings.COOKIE_REFRESH_NAME, path=settings.COOKIE_PATH)
    response.delete_cookie(settings.COOKIE_LOGGED_IN_NAME, path=settings.COOKIE_PATH)
