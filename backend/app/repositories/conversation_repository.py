
from app.db.database import get_connection


def create_conversation(
    conversation_id: str,
    user_id: str
) -> dict:
    """Create a conversation owned by a specific user."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO conversations (id, user_id)
            VALUES (?, ?)
            """,
            (conversation_id, user_id)
        )

        conversation = connection.execute(
            """
            SELECT id, user_id, created_at, updated_at
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        ).fetchone()

    return dict(conversation)


def get_conversation(
    conversation_id: str,
    user_id: str
) -> dict | None:
    """Retrieve a conversation belonging to a specific user."""

    with get_connection() as connection:
        conversation = connection.execute(
            """
            SELECT id, user_id, created_at, updated_at
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        ).fetchone()

    if conversation is None:
        return None

    return dict(conversation)


def get_user_conversations(user_id: str) -> list[dict]:
    """List all non-empty conversations belonging to a user."""

    with get_connection() as connection:
        conversations = connection.execute(
            """
            SELECT
                c.id AS conversation_id,
                c.created_at,
                c.updated_at,

                (
                    SELECT m.content
                    FROM conversation_messages AS m
                    WHERE m.conversation_id = c.id
                      AND m.role = 'user'
                    ORDER BY m.id ASC
                    LIMIT 1
                ) AS title,

                (
                    SELECT m.content
                    FROM conversation_messages AS m
                    WHERE m.conversation_id = c.id
                    ORDER BY m.id DESC
                    LIMIT 1
                ) AS preview,

                (
                    SELECT COUNT(*)
                    FROM conversation_messages AS m
                    WHERE m.conversation_id = c.id
                ) AS message_count

            FROM conversations AS c

            WHERE c.user_id = ?
              AND EXISTS (
                  SELECT 1
                  FROM conversation_messages AS m
                  WHERE m.conversation_id = c.id
              )

            ORDER BY c.updated_at DESC, c.id DESC
            """,
            (user_id,)
        ).fetchall()

    return [
        {
            **dict(conversation),
            "title": (
                dict(conversation)["title"] or "New conversation"
            )
        }
        for conversation in conversations
    ]


def save_message(
    conversation_id: str,
    user_id: str,
    role: str,
    content: str
) -> dict:
    """Save a message only to the owner's conversation."""

    if role not in ("user", "assistant"):
        raise ValueError("Role must be 'user' or 'assistant'.")

    if not content.strip():
        raise ValueError("Message content cannot be empty.")

    with get_connection() as connection:

        # Verify conversation ownership before saving.
        conversation = connection.execute(
            """
            SELECT id
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        ).fetchone()

        if conversation is None:
            raise ValueError("Conversation not found.")

        cursor = connection.execute(
            """
            INSERT INTO conversation_messages (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        message = connection.execute(
            """
            SELECT id, conversation_id, role, content, created_at
            FROM conversation_messages
            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

    return dict(message)


def get_messages_by_conversation(
    conversation_id: str,
    user_id: str
) -> list[dict]:
    """Retrieve messages only from the owner's conversation."""

    with get_connection() as connection:

        messages = connection.execute(
            """
            SELECT
                messages.id,
                messages.conversation_id,
                messages.role,
                messages.content,
                messages.created_at
            FROM conversation_messages AS messages
            INNER JOIN conversations AS conversations
                ON messages.conversation_id = conversations.id
            WHERE conversations.id = ?
              AND conversations.user_id = ?
            ORDER BY messages.id ASC
            """,
            (conversation_id, user_id)
        ).fetchall()

    return [dict(message) for message in messages]



def delete_conversation(
    conversation_id: str,
    user_id: str
) -> bool:
    """Delete a conversation belonging to the specified user."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

    return cursor.rowcount > 0