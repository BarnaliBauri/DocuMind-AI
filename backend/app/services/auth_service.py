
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
    get_user_by_email,
    get_user_by_id,
    get_user_credentials_by_id,
    update_user_profile,
    update_user_password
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

    user.pop("password_hash", None)

    return user


# ------------------------------------------
# UPDATE USER PROFILE
# ------------------------------------------

def update_profile(
    user_id: str,
    full_name: str
) -> dict:
    """Update the authenticated user's profile."""

    normalized_name = full_name.strip()

    if len(normalized_name) < 2:
        raise ValueError("Full name must contain at least 2 characters.")

    if len(normalized_name) > 100:
        raise ValueError("Full name cannot exceed 100 characters.")

    user = update_user_profile(
        user_id=user_id,
        full_name=normalized_name
    )

    if not user:
        raise ValueError("User account was not found.")

    return user


# ------------------------------------------
# CHANGE USER PASSWORD
# ------------------------------------------

def change_user_password(
    user_id: str,
    current_password: str,
    new_password: str
) -> None:
    """Verify the current password and securely update it."""

    user = get_user_credentials_by_id(user_id)

    if not user:
        raise ValueError("User account was not found.")

    if not verify_password(
        current_password,
        user["password_hash"]
    ):
        raise ValueError("Current password is incorrect.")

    if current_password == new_password:
        raise ValueError("New password must be different from the current password.")

    new_password_hash = hash_password(new_password)

    updated = update_user_password(
        user_id=user_id,
        new_password_hash=new_password_hash
    )

    if not updated:
        raise ValueError("Unable to update password. Please try again.")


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