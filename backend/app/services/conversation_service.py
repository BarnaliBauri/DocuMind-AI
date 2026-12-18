
from uuid import uuid4

from app.repositories.conversation_repository import (
    create_conversation,
    get_conversation,
    save_message,
    get_messages_by_conversation
)


def start_conversation(user_id: str) -> dict:
    """Create a new conversation for the authenticated user."""

    if not user_id:
        raise ValueError("User ID is required.")

    conversation_id = str(uuid4())

    conversation = create_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    return conversation


def get_conversation_details(
    conversation_id: str,
    user_id: str
) -> dict | None:
    """Retrieve a conversation belonging to the authenticated user."""

    conversation = get_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    return conversation


def add_message(
    conversation_id: str,
    user_id: str,
    role: str,
    content: str
) -> dict:
    """Validate ownership and save a conversation message."""

    conversation = get_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    if conversation is None:
        raise ValueError("Conversation not found.")

    return save_message(
        conversation_id=conversation_id,
        user_id=user_id,
        role=role,
        content=content
    )


def get_conversation_history(
    conversation_id: str,
    user_id: str
) -> list[dict]:
    """Retrieve messages from the authenticated user's conversation."""

    conversation = get_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    if conversation is None:
        raise ValueError("Conversation not found.")

    return get_messages_by_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )