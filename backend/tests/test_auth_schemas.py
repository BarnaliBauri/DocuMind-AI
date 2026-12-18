
from pydantic import ValidationError

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)


def test_auth_schemas():

    # 1. Valid registration
    user = UserRegister(
        full_name="Test User",
        email="test@example.com",
        password="SecurePass123!"
    )

    assert user.full_name == "Test User"
    print("Valid registration schema passed!")

    # 2. Invalid email
    try:
        UserRegister(
            full_name="Test User",
            email="invalid-email",
            password="SecurePass123!"
        )
        assert False, "Invalid email should be rejected"

    except ValidationError:
        print("Invalid email validation passed!")

    # 3. Short password
    try:
        UserRegister(
            full_name="Test User",
            email="test@example.com",
            password="short"
        )
        assert False, "Short password should be rejected"

    except ValidationError:
        print("Password length validation passed!")

    # 4. Valid login
    login = UserLogin(
        email="test@example.com",
        password="SecurePass123!"
    )

    assert login.email == "test@example.com"
    print("Login schema passed!")

    # 5. Safe user response
    response_user = UserResponse(
        id="test-user-id",
        full_name="Test User",
        email="test@example.com",
        created_at="2026-12-11 10:00:00"
    )

    assert response_user.id == "test-user-id"
    print("User response schema passed!")

    # 6. Token response
    token_response = TokenResponse(
        access_token="sample.jwt.token",
        user=response_user
    )

    assert token_response.token_type == "bearer"
    print("Token response schema passed!")

    print("\nAll authentication schema tests passed!")


if __name__ == "__main__":
    test_auth_schemas()