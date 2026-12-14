
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

from app.repositories.user_repository import (
    create_user,
    get_user_by_email
)


# ------------------------------------------
# PASSWORD HASHING
# ------------------------------------------

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Securely hash a user's password."""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its stored hash."""
    return password_hash.verify(password, hashed_password)


# ------------------------------------------
# USER REGISTRATION
# ------------------------------------------

def register_user(
    full_name: str,
    email: str,
    password: str
) -> dict:
    """Register a new user."""

    if not SECRET_KEY:
        raise RuntimeError("JWT SECRET_KEY is not configured.")

    hashed_password = hash_password(password)

    user = create_user(
        user_id=str(uuid4()),
        full_name=full_name,
        email=email,
        password_hash=hashed_password
    )

    return user


# ------------------------------------------
# USER LOGIN
# ------------------------------------------

def authenticate_user(email: str, password: str) -> dict | None:
    """Verify user credentials."""

    user = get_user_by_email(email)

    if not user:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    # Never return the password hash to the caller
    user.pop("password_hash", None)

    return user


# ------------------------------------------
# JWT ACCESS TOKEN
# ------------------------------------------

def create_access_token(user_id: str) -> str:
    """Generate a signed JWT access token."""

    if not SECRET_KEY:
        raise RuntimeError("JWT SECRET_KEY is not configured.")

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": user_id,
        "exp": expires_at
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token