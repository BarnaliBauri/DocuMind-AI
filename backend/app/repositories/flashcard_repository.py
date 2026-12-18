import uuid

from app.db.database import get_connection


def create_flashcard_set(
    user_id: str,
    document_id: str,
    difficulty: str,
    cards: list[dict]
) -> str:
    set_id = str(uuid.uuid4())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO flashcard_sets (
                id, user_id, document_id, difficulty, total_cards
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                set_id,
                user_id,
                document_id,
                difficulty,
                len(cards)
            )
        )

        for index, card in enumerate(cards, start=1):
            connection.execute(
                """
                INSERT INTO flashcards (
                    set_id, card_order, question, answer
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    set_id,
                    index,
                    card["question"],
                    card["answer"]
                )
            )

    return set_id


def get_flashcard_set_for_user(
    set_id: str,
    user_id: str
):
    with get_connection() as connection:
        flashcard_set = connection.execute(
            """
            SELECT
                fs.*,
                d.original_filename AS document_name
            FROM flashcard_sets fs
            JOIN documents d ON d.id = fs.document_id
            WHERE fs.id = ? AND fs.user_id = ?
            """,
            (set_id, user_id)
        ).fetchone()

        if flashcard_set is None:
            return None

        cards = connection.execute(
            """
            SELECT id, card_order, question, answer
            FROM flashcards
            WHERE set_id = ?
            ORDER BY card_order
            """,
            (set_id,)
        ).fetchall()

    return {
        "set": dict(flashcard_set),
        "cards": [dict(card) for card in cards]
    }


def get_flashcard_sets_for_user(user_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                fs.id,
                fs.document_id,
                d.original_filename AS document_name,
                fs.difficulty,
                fs.total_cards,
                fs.created_at
            FROM flashcard_sets fs
            JOIN documents d ON d.id = fs.document_id
            WHERE fs.user_id = ?
            ORDER BY fs.created_at DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]
