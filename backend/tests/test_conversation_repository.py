
from uuid import uuid4

from app.db.database import initialize_database
from app.repositories.user_repository import get_user_by_email

from app.repositories.conversation_repository import (
    create_conversation,
    get_conversation,
    save_message,
    get_messages_by_conversation
)


def test_conversation_repository():

    initialize_database()

    user = get_user_by_email("documind.test@example.com")

    assert user is not None, "Register the test account first."

    user_id = user["id"]
    conversation_id = str(uuid4())

    # Test 1: Create a conversation.
    conversation = create_conversation(
        conversation_id,
        user_id
    )

    assert conversation["id"] == conversation_id
    assert conversation["user_id"] == user_id

    print("1. Conversation created successfully!")

    # Test 2: Retrieve the conversation.
    retrieved = get_conversation(
        conversation_id,
        user_id
    )

    assert retrieved is not None
    assert retrieved["id"] == conversation_id

    print("2. Conversation retrieved successfully!")

    # Test 3: Save a user message.
    user_message = save_message(
        conversation_id,
        user_id,
        "user",
        "What skills are required for the PwC role?"
    )

    assert user_message["role"] == "user"

    print("3. User message saved successfully!")

    # Test 4: Save an assistant response.
    assistant_message = save_message(
        conversation_id,
        user_id,
        "assistant",
        "The role requires AI, ML, Python and SQL skills."
    )

    assert assistant_message["role"] == "assistant"

    print("4. Assistant response saved successfully!")

    # Test 5: Retrieve conversation history.
    messages = get_messages_by_conversation(
        conversation_id,
        user_id
    )

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"

    print("5. Conversation history retrieved successfully!")

    # Test 6: Check nonexistent conversation.
    missing = get_conversation(
        "nonexistent-conversation",
        user_id
    )

    assert missing is None

    print("6. Nonexistent conversation handled correctly!")

    print("\nConversation repository test passed!")


if __name__ == "__main__":
    test_conversation_repository()