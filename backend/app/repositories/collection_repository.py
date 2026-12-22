from app.db.database import get_connection


def create_collection(
    collection_id: str,
    user_id: str,
    name: str,
    description: str = ""
) -> dict:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO collections (
                id, user_id, name, description
            )
            VALUES (?, ?, ?, ?)
            """,
            (collection_id, user_id, name, description)
        )

        row = connection.execute(
            """
            SELECT *
            FROM collections
            WHERE id = ? AND user_id = ?
            """,
            (collection_id, user_id)
        ).fetchone()

    return dict(row)


def get_collection_by_id(
    collection_id: str,
    user_id: str
) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT c.*,
                   COUNT(cd.document_id) AS document_count
            FROM collections c
            LEFT JOIN collection_documents cd
                ON cd.collection_id = c.id
            WHERE c.id = ? AND c.user_id = ?
            GROUP BY c.id
            """,
            (collection_id, user_id)
        ).fetchone()

    return dict(row) if row else None


def get_user_collections(user_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT c.*,
                   COUNT(cd.document_id) AS document_count
            FROM collections c
            LEFT JOIN collection_documents cd
                ON cd.collection_id = c.id
            WHERE c.user_id = ?
            GROUP BY c.id
            ORDER BY c.updated_at DESC, LOWER(c.name)
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def rename_collection(
    collection_id: str,
    user_id: str,
    name: str,
    description: str
) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE collections
            SET name = ?,
                description = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (name, description, collection_id, user_id)
        )

    return cursor.rowcount > 0


def delete_collection(
    collection_id: str,
    user_id: str
) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM collections
            WHERE id = ? AND user_id = ?
            """,
            (collection_id, user_id)
        )

    return cursor.rowcount > 0


def add_document_to_collection(
    collection_id: str,
    document_id: str,
    user_id: str
) -> bool:
    with get_connection() as connection:
        collection = connection.execute(
            """
            SELECT id
            FROM collections
            WHERE id = ? AND user_id = ?
            """,
            (collection_id, user_id)
        ).fetchone()

        if collection is None:
            return False

        document = connection.execute(
            """
            SELECT id
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        ).fetchone()

        if document is None:
            return False

        connection.execute(
            """
            INSERT INTO collection_documents (
                collection_id, document_id
            )
            VALUES (?, ?)
            ON CONFLICT (collection_id, document_id) DO NOTHING
            """,
            (collection_id, document_id)
        )

        connection.execute(
            """
            UPDATE collections
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (collection_id, user_id)
        )

    return True


def remove_document_from_collection(
    collection_id: str,
    document_id: str,
    user_id: str
) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM collection_documents
            WHERE collection_id = ?
              AND document_id = ?
              AND collection_id IN (
                  SELECT id FROM collections WHERE user_id = ?
              )
            """,
            (collection_id, document_id, user_id)
        )

        if cursor.rowcount > 0:
            connection.execute(
                """
                UPDATE collections
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
                """,
                (collection_id, user_id)
            )

    return cursor.rowcount > 0


def get_collection_documents(
    collection_id: str,
    user_id: str,
    search: str | None = None
) -> list[dict]:
    query = """
        SELECT d.*,
               cd.added_at AS collection_added_at
        FROM collection_documents cd
        JOIN collections c
            ON c.id = cd.collection_id
        JOIN documents d
            ON d.id = cd.document_id
        WHERE c.id = ? AND c.user_id = ?
          AND d.user_id = ?
    """

    parameters = [collection_id, user_id, user_id]

    if search and search.strip():
        query += " AND LOWER(d.original_filename) LIKE LOWER(?)"
        parameters.append(f"%{search.strip()}%")

    query += """
        ORDER BY cd.added_at DESC, LOWER(d.original_filename)
    """

    with get_connection() as connection:
        rows = connection.execute(
            query,
            parameters
        ).fetchall()

    return [dict(row) for row in rows]


def get_collection_document_ids(
    collection_id: str,
    user_id: str
) -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT d.id
            FROM collection_documents cd
            JOIN collections c
                ON c.id = cd.collection_id
            JOIN documents d
                ON d.id = cd.document_id
            WHERE c.id = ? AND c.user_id = ?
              AND d.user_id = ?
            ORDER BY cd.added_at DESC
            """,
            (collection_id, user_id, user_id)
        ).fetchall()

    return [row["id"] for row in rows]