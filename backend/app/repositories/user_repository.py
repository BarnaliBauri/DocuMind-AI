
import sqlite3

from app.db.database import get_connection


def create_user(
    user_id: str,
    full_name: str,
    email: str,
    password_hash: str
) -> dict:
    """
    Create a new user in the database.
    """

    normalized_email = email.strip().lower()

    try:
        with get_connection() as connection:

            connection.execute(
                """
                INSERT INTO users (
                    id,
                    full_name,
                    email,
                    password_hash
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    user_id,
                    full_name.strip(),
                    normalized_email,
                    password_hash
                )
            )

            user = connection.execute(
                """
                SELECT id, full_name, email, created_at
                FROM users
                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

            return dict(user)

    except sqlite3.IntegrityError:
        raise ValueError("A user with this email already exists.")


def get_user_by_email(email: str) -> dict | None:
    """
    Find a user using their email address.
    """

    normalized_email = email.strip().lower()

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (normalized_email,)
        ).fetchone()

        return dict(user) if user else None


def get_user_by_id(user_id: str) -> dict | None:
    """
    Find a user using their unique ID.
    """

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT id, full_name, email, created_at, updated_at
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        return dict(user) if user else None