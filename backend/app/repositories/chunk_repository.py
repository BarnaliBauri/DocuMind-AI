
import json
import math

from app.db.database import get_connection


def save_chunks(chunks: list[dict]) -> int:
    """Save document chunks permanently in SQLite."""

    if not chunks:
        return 0

    with get_connection() as connection:
        connection.executemany(
            """
            INSERT INTO document_chunks
            (document_id, chunk_index, page_number, text)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    chunk["document_id"],
                    chunk["chunk_index"],
                    chunk["page_number"],
                    chunk["text"]
                )
                for chunk in chunks
            ]
        )

        connection.commit()

    return len(chunks)


def get_chunks_by_document(
    document_id: str,
    limit: int | None = None,
    offset: int = 0
) -> list[dict]:
    """Retrieve document chunks from SQLite."""

    with get_connection() as connection:

        if limit is None:
            rows = connection.execute(
                """
                SELECT document_id, chunk_index, page_number, text
                FROM document_chunks
                WHERE document_id = ?
                ORDER BY chunk_index
                """,
                (document_id,)
            ).fetchall()

        else:
            rows = connection.execute(
                """
                SELECT document_id, chunk_index, page_number, text
                FROM document_chunks
                WHERE document_id = ?
                ORDER BY chunk_index
                LIMIT ? OFFSET ?
                """,
                (document_id, limit, offset)
            ).fetchall()

    return [dict(row) for row in rows]


def get_chunk_by_index(
    document_id: str,
    chunk_index: int
) -> dict | None:
    """Retrieve one exact chunk belonging to a document."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT document_id, chunk_index, page_number, text
            FROM document_chunks
            WHERE document_id = ? AND chunk_index = ?
            LIMIT 1
            """,
            (document_id, chunk_index)
        ).fetchone()

    return dict(row) if row is not None else None


def count_chunks(document_id: str) -> int:
    """Count the number of chunks stored for a document."""

    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT COUNT(*)
            FROM document_chunks
            WHERE document_id = ?
            """,
            (document_id,)
        ).fetchone()

    return result[0]


def replace_document_chunks(
    document_id: str,
    user_id: str,
    chunks: list[dict],
    embeddings: list[dict],
    total_pages: int
) -> int:
    """
    Atomically replace a document's chunks and embeddings
    and update its metadata.
    """

    if not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if not user_id.strip():
        raise ValueError("User ID cannot be empty.")

    if not chunks:
        raise ValueError("Cannot replace chunks with an empty list.")

    if total_pages <= 0:
        raise ValueError("Total pages must be greater than zero.")

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunk count and embedding count must match."
        )

    chunk_indexes = set()

    for chunk in chunks:
        if chunk["document_id"] != document_id:
            raise ValueError("Chunk document ID mismatch.")

        index = chunk["chunk_index"]

        if not isinstance(index, int) or index < 0:
            raise ValueError("Invalid chunk index.")

        if index in chunk_indexes:
            raise ValueError("Duplicate chunk index.")

        if not chunk["text"].strip():
            raise ValueError("Chunk text cannot be empty.")

        chunk_indexes.add(index)

    embedding_indexes = set()

    for item in embeddings:
        if item["document_id"] != document_id:
            raise ValueError("Embedding document ID mismatch.")

        index = item["chunk_index"]

        if not isinstance(index, int) or index < 0:
            raise ValueError("Invalid embedding index.")

        if index in embedding_indexes:
            raise ValueError("Duplicate embedding index.")

        if index not in chunk_indexes:
            raise ValueError("Embedding has no matching chunk.")

        vector = item["embedding"]

        if len(vector) != 384:
            raise ValueError(
                "Each embedding must contain 384 dimensions."
            )

        if not all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in vector
        ):
            raise ValueError("Embedding contains invalid values.")

        if not item["model_name"]:
            raise ValueError("Embedding model name cannot be empty.")

        embedding_indexes.add(index)

    if embedding_indexes != chunk_indexes:
        raise ValueError(
            "Every chunk must have exactly one embedding."
        )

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
            raise ValueError(
                "Document not found or ownership verification failed."
            )

        connection.execute(
            """
            DELETE FROM document_chunks
            WHERE document_id = ?
            """,
            (document_id,)
        )

        connection.executemany(
            """
            INSERT INTO document_chunks
            (document_id, chunk_index, page_number, text)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    chunk["document_id"],
                    chunk["chunk_index"],
                    chunk["page_number"],
                    chunk["text"]
                )
                for chunk in chunks
            ]
        )

        connection.executemany(
            """
            INSERT INTO embeddings (
                document_id,
                chunk_index,
                embedding,
                model_name
            )
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    item["document_id"],
                    item["chunk_index"],
                    json.dumps(item["embedding"]),
                    item["model_name"]
                )
                for item in embeddings
            ]
        )

        cursor = connection.execute(
            """
            UPDATE documents
            SET total_pages = ?,
                total_chunks = ?,
                processing_status = 'completed'
            WHERE id = ? AND user_id = ?
            """,
            (
                total_pages,
                len(chunks),
                document_id,
                user_id
            )
        )

        if cursor.rowcount != 1:
            raise ValueError("Document metadata update failed.")

    return len(chunks)