
from app.db.database import get_connection


def save_document(document: dict) -> None:
    """
    Save document metadata along with its owner's user ID.
    """

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO documents (
                id,
                user_id,
                original_filename,
                stored_filename,
                file_type,
                file_size,
                total_pages,
                total_chunks,
                processing_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                document["id"],
                document["user_id"],
                document["original_filename"],
                document["stored_filename"],
                document["file_type"],
                document["file_size"],
                document["total_pages"],
                document["total_chunks"],
                document["processing_status"]
            )
        )


def update_processing_status(
    document_id: str,
    user_id: str,
    status: str
) -> bool:
    """
    Update processing status only for the owner's document.
    """

    allowed_statuses = {
        "processing",
        "completed",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid processing status.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE documents
            SET processing_status = ?
            WHERE id = ? AND user_id = ?
            """,
            (status, document_id, user_id)
        )

    return cursor.rowcount > 0


def get_document_by_id(
    document_id: str,
    user_id: str
) -> dict | None:
    """
    Retrieve a document only if it belongs to the given user.
    """

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        ).fetchone()

    if row is None:
        return None

    return dict(row)


def rename_document(
    document_id: str,
    new_filename: str,
    user_id: str
) -> bool:
    """
    Rename a document only if it belongs to the given user.
    The physical stored filename remains unchanged.
    """

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE documents
            SET original_filename = ?
            WHERE id = ? AND user_id = ?
            """,
            (new_filename, document_id, user_id)
        )

        return cursor.rowcount > 0


def get_all_documents(
    user_id: str,
    search: str | None = None,
    file_type: str | None = None,
    sort_by: str = "uploaded_at",
    sort_order: str = "desc",
    limit: int | None = None,
    offset: int = 0
) -> list[dict]:
    """
    Retrieve only the given user's documents with optional
    search, filtering, sorting and pagination.
    """

    conditions = ["user_id = ?"]
    parameters = [user_id]

    # Search documents by original filename
    if search:
        conditions.append("original_filename LIKE ?")
        parameters.append(f"%{search.strip()}%")

    # Filter documents by file type
    if file_type:
        conditions.append("file_type = ?")
        parameters.append(file_type.lower())

    where_clause = "WHERE " + " AND ".join(conditions)

    # Allow only approved sorting columns
    allowed_sort_columns = {
        "uploaded_at": "uploaded_at",
        "original_filename": "original_filename COLLATE NOCASE",
        "file_size": "file_size"
    }

    if sort_by not in allowed_sort_columns:
        raise ValueError("Invalid sorting field.")

    # Allow only ASC or DESC
    sort_order = sort_order.lower()

    if sort_order not in {"asc", "desc"}:
        raise ValueError("Invalid sorting order.")

    sort_column = allowed_sort_columns[sort_by]

    query = f"""
        SELECT *
        FROM documents
        {where_clause}
        ORDER BY {sort_column} {sort_order.upper()}, id ASC
    """

    # Add pagination when requested
    if limit is not None:
        if limit <= 0 or offset < 0:
            raise ValueError("Invalid pagination values.")

        query += " LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])

    with get_connection() as connection:
        rows = connection.execute(
            query,
            parameters
        ).fetchall()

    return [dict(row) for row in rows]


def count_documents(
    user_id: str,
    search: str | None = None,
    file_type: str | None = None
) -> int:
    """
    Count only the given user's documents.
    """

    conditions = ["user_id = ?"]
    parameters = [user_id]

    if search:
        conditions.append("original_filename LIKE ?")
        parameters.append(f"%{search.strip()}%")

    if file_type:
        conditions.append("file_type = ?")
        parameters.append(file_type.lower())

    where_clause = "WHERE " + " AND ".join(conditions)

    query = f"""
        SELECT COUNT(*)
        FROM documents
        {where_clause}
    """

    with get_connection() as connection:
        result = connection.execute(
            query,
            parameters
        ).fetchone()

    return result[0]


def delete_document_metadata(
    document_id: str,
    user_id: str
) -> bool:
    """
    Delete document metadata only if it belongs to the given user.
    """

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        )

    return cursor.rowcount > 0


def delete_document_and_chunks(
    document_id: str,
    user_id: str
) -> bool:
    """
    Delete a document and its chunks only if it belongs
    to the given user.

    Embeddings are automatically deleted through the
    existing foreign-key cascade from document_chunks.
    """

    with get_connection() as connection:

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
            DELETE FROM document_chunks
            WHERE document_id = ?
            """,
            (document_id,)
        )

        connection.execute(
            """
            DELETE FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        )

    return True