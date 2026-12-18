
from app.db.database import initialize_database

from app.services.conversation_service import (
    start_conversation,
    get_conversation_details,
    add_message,
    get_conversation_history
)

from app.repositories.user_repository import get_user_by_email


def test_conversation_service():

    initialize_database()

    # Get an existing user from the database.
    user = get_user_by_email("documind.test@example.com")

    assert user is not None, (
        "Test user does not exist. Register the test account first."
    )

    user_id = user["id"]
    another_user_id = "another-test-user"

    # Test 1: Start a conversation.
    conversation = start_conversation(user_id=user_id)

    conversation_id = conversation["id"]

    assert conversation_id is not None
    assert conversation["user_id"] == user_id

    print("1. New user-owned conversation started successfully!")

    # Test 2: Retrieve conversation details.
    retrieved = get_conversation_details(
        conversation_id=conversation_id,
        user_id=user_id
    )

    assert retrieved is not None
    assert retrieved["id"] == conversation_id
    assert retrieved["user_id"] == user_id

    print("2. Conversation details retrieved successfully!")

    # Test 3: Add user message.
    add_message(
        conversation_id=conversation_id,
        user_id=user_id,
        role="user",
        content="What skills are required for the PwC role?"
    )

    print("3. User message added successfully!")

    # Test 4: Add assistant response.
    add_message(
        conversation_id=conversation_id,
        user_id=user_id,
        role="assistant",
        content="The role requires AI, ML, Python and SQL skills."
    )

    print("4. Assistant response added successfully!")

    # Test 5: Retrieve conversation history.
    history = get_conversation_history(
        conversation_id=conversation_id,
        user_id=user_id
    )

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"

    print("5. Conversation history retrieved successfully!")

    # Test 6: Reject access from another user.
    other_user_conversation = get_conversation_details(
        conversation_id=conversation_id,
        user_id=another_user_id
    )

    assert other_user_conversation is None

    try:
        get_conversation_history(
            conversation_id=conversation_id,
            user_id=another_user_id
        )
        assert False, "Expected ValueError was not raised."
    except ValueError:
        pass

    print("6. Cross-user conversation access rejected!")

    # Test 7: Reject nonexistent conversation.
    try:
        get_conversation_history(
            conversation_id="nonexistent-conversation",
            user_id=user_id
        )
        assert False, "Expected ValueError was not raised."
    except ValueError:
        print("7. Nonexistent conversation handled correctly!")

    print("\nConversation service test passed!")


if __name__ == "__main__":
    test_conversation_service()