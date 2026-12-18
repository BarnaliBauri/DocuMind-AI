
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
    Returns safe profile fields only.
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


def get_user_credentials_by_id(user_id: str) -> dict | None:
    """
    Retrieve a user's password hash for internal verification.
    Never return this data directly through an API response.
    """

    with get_connection() as connection:

        user = connection.execute(
            """
            SELECT id, password_hash
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        return dict(user) if user else None


def update_user_profile(
    user_id: str,
    full_name: str
) -> dict | None:
    """
    Update a user's full name and modification timestamp.
    """

    with get_connection() as connection:

        connection.execute(
            """
            UPDATE users
            SET full_name = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (full_name.strip(), user_id)
        )

        user = connection.execute(
            """
            SELECT id, full_name, email, created_at, updated_at
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        return dict(user) if user else None


def update_user_password(
    user_id: str,
    new_password_hash: str
) -> bool:
    """
    Update a user's password hash and modification timestamp.
    """

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE users
            SET password_hash = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_password_hash, user_id)
        )

        return cursor.rowcount > 0