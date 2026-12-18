
import uuid
import jwt

from app.db.database import initialize_database
from app.core.config import SECRET_KEY, ALGORITHM

from app.services.auth_service import (
    hash_password,
    verify_password,
    register_user,
    authenticate_user,
    create_access_token
)


def test_auth_service():

    initialize_database()

    # ------------------------------------------
    # 1. TEST PASSWORD HASHING
    # ------------------------------------------

    password = "SecureTestPassword123!"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert verify_password(password, hashed_password)

    print("Password hashing passed!")

    # Incorrect password must fail
    assert not verify_password(
        "WrongPassword123!",
        hashed_password
    )

    print("Password verification passed!")

    # ------------------------------------------
    # 2. TEST USER REGISTRATION
    # ------------------------------------------

    unique_email = f"user_{uuid.uuid4().hex}@example.com"

    user = register_user(
        full_name="Authentication Test User",
        email=unique_email,
        password=password
    )

    assert user["email"] == unique_email
    assert user["full_name"] == "Authentication Test User"
    assert "password_hash" not in user

    print("User registration passed!")

    # ------------------------------------------
    # 3. TEST SUCCESSFUL LOGIN
    # ------------------------------------------

    authenticated_user = authenticate_user(
        email=unique_email,
        password=password
    )

    assert authenticated_user is not None
    assert authenticated_user["id"] == user["id"]
    assert "password_hash" not in authenticated_user

    print("Successful login passed!")

    # ------------------------------------------
    # 4. TEST INVALID LOGIN
    # ------------------------------------------

    invalid_user = authenticate_user(
        email=unique_email,
        password="IncorrectPassword123!"
    )

    assert invalid_user is None

    print("Invalid password rejection passed!")

    # ------------------------------------------
    # 5. TEST JWT TOKEN GENERATION
    # ------------------------------------------

    token = create_access_token(user["id"])

    assert isinstance(token, str)
    assert len(token) > 0

    # Decode token to verify its signature and claims
    decoded_token = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    assert decoded_token["sub"] == user["id"]
    assert "exp" in decoded_token

    print("JWT token generation and verification passed!")

    print("\nAll authentication service tests passed!")


if __name__ == "__main__":
    test_auth_service()