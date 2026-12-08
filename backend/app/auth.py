import hmac
import os
import time

import jwt
from fastapi import Header, HTTPException

DEVELOPMENT_JWT_SECRET = "krishinetra-local-development-secret-only"
DEVELOPMENT_OFFICER_USER = "officer"
DEVELOPMENT_OFFICER_PASS = "officer123"
MIN_JWT_SECRET_LENGTH = 32


class AuthenticationConfigurationError(RuntimeError):
    pass


def _is_development() -> bool:
    return os.getenv("APP_ENV", "production").strip().lower() == "development"


def _setting(name: str, development_default: str) -> str:
    value = os.getenv(name)
    if value is not None:
        value = value.strip()
        if value:
            return value
    if _is_development():
        return development_default
    raise AuthenticationConfigurationError("Officer authentication is not configured")


def _auth_settings() -> tuple[str, str, str]:
    secret = _setting("JWT_SECRET", DEVELOPMENT_JWT_SECRET)
    username = _setting("OFFICER_USER", DEVELOPMENT_OFFICER_USER)
    password = _setting("OFFICER_PASS", DEVELOPMENT_OFFICER_PASS)
    if len(secret) < MIN_JWT_SECRET_LENGTH or not username or not password:
        raise AuthenticationConfigurationError("Officer authentication is not configured")
    return secret, username, password


def make_token(user: str) -> str:
    secret, _, _ = _auth_settings()
    return jwt.encode(
        {"sub": user, "role": "officer", "exp": int(time.time()) + 8 * 3600},
        secret,
        "HS256",
    )


def check_login(u: str, p: str) -> bool:
    _, configured_user, configured_password = _auth_settings()
    return hmac.compare_digest(u, configured_user) and hmac.compare_digest(
        p, configured_password
    )


def require_officer(authorization: str = Header(default="")) -> str:
    """Dependency for officer-only routes."""
    try:
        secret, configured_user, _ = _auth_settings()
    except AuthenticationConfigurationError:
        raise HTTPException(503, "Officer authentication is not configured")

    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token:
        raise HTTPException(401, "Officer login required")

    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(401, "Officer login required")

    subject = claims.get("sub")
    if (
        claims.get("role") != "officer"
        or not isinstance(subject, str)
        or not subject
        or subject != configured_user
    ):
        raise HTTPException(401, "Officer login required")
    return subject
