
import json
import math
from collections.abc import Iterable

from app.db.database import get_connection


EMBEDDING_DIMENSIONS = 384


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
                    chunk["text"],
                )
                for chunk in chunks
            ],
        )

        connection.commit()

    return len(chunks)


def get_chunks_by_document(
    document_id: str,
    limit: int | None = None,
    offset: int = 0,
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
                (document_id,),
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
                (document_id, limit, offset),
            ).fetchall()

    return [dict(row) for row in rows]


def get_chunk_by_index(
    document_id: str,
    chunk_index: int,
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
            (document_id, chunk_index),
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
            (document_id,),
        ).fetchone()

    return result[0]


def _validate_chunks(
    document_id: str,
    chunks: list[dict],
) -> set[int]:
    """Validate replacement chunks and return their indexes."""

    if not chunks:
        raise ValueError("Cannot replace chunks with an empty list.")

    chunk_indexes = set()

    for chunk in chunks:

        if chunk["document_id"] != document_id:
            raise ValueError("Chunk document ID mismatch.")

        index = chunk["chunk_index"]

        if not isinstance(index, int) or index < 0:
            raise ValueError("Invalid chunk index.")

        if index in chunk_indexes:
            raise ValueError("Duplicate chunk index.")

        if not isinstance(chunk["text"], str) or not chunk["text"].strip():
            raise ValueError("Chunk text cannot be empty.")

        chunk_indexes.add(index)

    return chunk_indexes


def _validate_embedding(
    document_id: str,
    item: dict,
    chunk_indexes: set[int],
    embedding_indexes: set[int],
) -> None:
    """Validate one embedding before inserting it."""

    if item["document_id"] != document_id:
        raise ValueError("Embedding document ID mismatch.")

    index = item["chunk_index"]

    if not isinstance(index, int) or index < 0:
        raise ValueError("Invalid embedding index.")

    if index not in chunk_indexes:
        raise ValueError("Embedding has no matching chunk.")

    if index in embedding_indexes:
        raise ValueError("Duplicate embedding index.")

    vector = item["embedding"]

    if not isinstance(vector, (list, tuple)):
        raise ValueError("Embedding must be a list of numbers.")

    if len(vector) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Each embedding must contain {EMBEDDING_DIMENSIONS} dimensions."
        )

    if not all(
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        for value in vector
    ):
        raise ValueError("Embedding contains invalid values.")

    if not isinstance(item["model_name"], str) or not item["model_name"].strip():
        raise ValueError("Embedding model name cannot be empty.")

    embedding_indexes.add(index)


def replace_document_chunks_in_batches(
    document_id: str,
    user_id: str,
    chunks: list[dict],
    embedding_batches: Iterable[list[dict]],
    total_pages: int,
) -> int:
    """
    Atomically replace document chunks and embeddings.

    Embedding batches are consumed and inserted incrementally
    inside one SQLite transaction.

    If validation, generation, insertion, or metadata update fails,
    the transaction rolls back and preserves the previous data.
    """

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("User ID cannot be empty.")

    if total_pages <= 0:
        raise ValueError("Total pages must be greater than zero.")

    chunk_indexes = _validate_chunks(document_id, chunks)

    embedding_indexes = set()
    embeddings_saved = 0

    with get_connection() as connection:

        # Verify document ownership before changing anything.
        document = connection.execute(
            """
            SELECT id
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id),
        ).fetchone()

        if document is None:
            raise ValueError(
                "Document not found or ownership verification failed."
            )

        # Delete old chunks. Existing embeddings are removed
        # automatically through the ON DELETE CASCADE constraint.
        connection.execute(
            """
            DELETE FROM document_chunks
            WHERE document_id = ?
            """,
            (document_id,),
        )

        # Insert replacement chunks.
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
                    chunk["text"],
                )
                for chunk in chunks
            ],
        )

        # Generate and insert embeddings one batch at a time.
        for batch in embedding_batches:

            if not batch:
                continue

            records = []

            for item in batch:

                _validate_embedding(
                    document_id=document_id,
                    item=item,
                    chunk_indexes=chunk_indexes,
                    embedding_indexes=embedding_indexes,
                )

                records.append(
                    (
                        item["document_id"],
                        item["chunk_index"],
                        json.dumps(item["embedding"]),
                        item["model_name"],
                    )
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
                records,
            )

            embeddings_saved += len(records)

        if embedding_indexes != chunk_indexes:
            raise ValueError(
                "Every chunk must have exactly one embedding."
            )

        if embeddings_saved != len(chunks):
            raise ValueError(
                "Saved embedding count does not match chunk count."
            )

        # Update metadata only after all embeddings are inserted.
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
                user_id,
            ),
        )

        if cursor.rowcount != 1:
            raise ValueError("Document metadata update failed.")

    return len(chunks)


def replace_document_chunks(
    document_id: str,
    user_id: str,
    chunks: list[dict],
    embeddings: list[dict],
    total_pages: int,
) -> int:
    """
    Backward-compatible atomic replacement function.

    Existing callers can continue passing a complete embedding list.
    """

    return replace_document_chunks_in_batches(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
        embedding_batches=[embeddings],
        total_pages=total_pages,
    )
