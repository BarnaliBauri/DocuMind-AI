
import json

from app.db.database import get_connection


def save_embeddings(embeddings: list[dict]) -> int:
    """
    Save document embeddings into the database.

    Each item must contain:
    document_id, chunk_index, embedding, model_name.
    """

    if not embeddings:
        return 0

    with get_connection() as connection:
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

        connection.commit()

    return len(embeddings)




def get_embeddings_by_document(document_id: str) -> list[dict]:
    """
    Retrieve all embeddings belonging to a document.
    Convert stored JSON strings back into Python lists.
    """

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                document_id,
                chunk_index,
                embedding,
                model_name
            FROM embeddings
            WHERE document_id = ?
            ORDER BY chunk_index
            """,
            (document_id,)
        ).fetchall()

    return [
        {
            "document_id": row["document_id"],
            "chunk_index": row["chunk_index"],
            "embedding": json.loads(row["embedding"]),
            "model_name": row["model_name"]
        }
        for row in rows
    ]



def count_embeddings(document_id: str) -> int:
    """
    Count the number of embeddings stored for a document.
    """

    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT COUNT(*)
            FROM embeddings
            WHERE document_id = ?
            """,
            (document_id,)
        ).fetchone()

    return result[0]



def delete_embeddings_by_document(document_id: str) -> int:
    """
    Delete all embeddings belonging to a document.
    Return the number of deleted records.
    """

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM embeddings
            WHERE document_id = ?
            """,
            (document_id,)
        )

        deleted_count = cursor.rowcount

        connection.commit()

    return deleted_count