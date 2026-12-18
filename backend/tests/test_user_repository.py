
import uuid

from app.db.database import initialize_database
from app.repositories.user_repository import (
    create_user,
    get_user_by_email,
    get_user_by_id
)


def test_user_repository():

    initialize_database()

    # Generate unique test data
    user_id = str(uuid.uuid4())
    email = f"test_{user_id}@example.com"

    # 1. Create a user
    created_user = create_user(
        user_id=user_id,
        full_name="Test User",
        email=email,
        password_hash="test_hashed_password"
    )

    assert created_user["id"] == user_id
    assert created_user["full_name"] == "Test User"
    assert created_user["email"] == email

    print("User creation passed!")

    # 2. Find user by email
    found_user = get_user_by_email(email.upper())

    assert found_user is not None
    assert found_user["id"] == user_id
    assert found_user["password_hash"] == "test_hashed_password"

    print("Find user by email passed!")

    # 3. Find user by ID
    found_user = get_user_by_id(user_id)

    assert found_user is not None
    assert found_user["email"] == email

    print("Find user by ID passed!")

    # 4. Check nonexistent user
    missing_user = get_user_by_email(
        "missing_user@example.com"
    )

    assert missing_user is None

    print("Missing user check passed!")

    # 5. Check duplicate email rejection
    try:
        create_user(
            user_id=str(uuid.uuid4()),
            full_name="Duplicate User",
            email=email,
            password_hash="another_hash"
        )
        assert False, "Duplicate email should be rejected"

    except ValueError as error:
        assert "already exists" in str(error)

    print("Duplicate email validation passed!")

    print("\nAll user repository tests passed!")


if __name__ == "__main__":
    test_user_repository()