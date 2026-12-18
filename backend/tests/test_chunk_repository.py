
import uuid
import pytest

from app.db.database import get_connection, initialize_database
from app.repositories.chunk_repository import (
    save_chunks,
    get_chunks_by_document,
    count_chunks,
    replace_document_chunks
)
from app.repositories.embedding_repository import (
    get_embeddings_by_document
)


def create_test_document():
    """Create a temporary user and document for repository tests."""

    user_id = f"test-user-{uuid.uuid4()}"
    document_id = f"test-document-{uuid.uuid4()}"

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO users (
                id, full_name, email, password_hash
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                user_id,
                "Test User",
                f"{user_id}@example.com",
                "test-password-hash"
            )
        )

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
                document_id,
                user_id,
                "test.pdf",
                f"{document_id}.pdf",
                "pdf",
                1024,
                1,
                1,
                "completed"
            )
        )

    return user_id, document_id


def cleanup_test_document(user_id, document_id):
    """Remove only the temporary test records."""

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM documents WHERE id = ?",
            (document_id,)
        )

        connection.execute(
            "DELETE FROM users WHERE id = ?",
            (user_id,)
        )


def make_chunks(document_id, texts):
    return [
        {
            "document_id": document_id,
            "chunk_index": index,
            "page_number": 1,
            "text": text
        }
        for index, text in enumerate(texts)
    ]


def make_embeddings(document_id, count):
    return [
        {
            "document_id": document_id,
            "chunk_index": index,
            "embedding": [0.1] * 384,
            "model_name": "test-model"
        }
        for index in range(count)
    ]


def test_chunk_repository():

    initialize_database()

    test_document_id = f"test-document-{uuid.uuid4()}"

    sample_chunks = make_chunks(
        test_document_id,
        [
            "This is the first test chunk.",
            "This is the second test chunk.",
            "This is the third test chunk."
        ]
    )

    try:
        saved_count = save_chunks(sample_chunks)
        retrieved_chunks = get_chunks_by_document(test_document_id)
        total_chunks = count_chunks(test_document_id)

        assert saved_count == 3
        assert len(retrieved_chunks) == 3
        assert total_chunks == 3

        assert retrieved_chunks[0]["text"] == "This is the first test chunk."
        assert retrieved_chunks[1]["chunk_index"] == 1
        assert retrieved_chunks[2]["page_number"] == 1

    finally:
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM document_chunks WHERE document_id = ?",
                (test_document_id,)
            )


def test_replace_document_chunks_successfully():

    initialize_database()
    user_id, document_id = create_test_document()

    try:
        old_chunks = make_chunks(
            document_id,
            ["Old chunk"]
        )

        old_embeddings = make_embeddings(document_id, 1)

        replace_document_chunks(
            document_id,
            user_id,
            old_chunks,
            old_embeddings,
            1
        )

        new_chunks = make_chunks(
            document_id,
            ["New chunk one", "New chunk two"]
        )

        new_embeddings = make_embeddings(document_id, 2)

        replaced_count = replace_document_chunks(
            document_id,
            user_id,
            new_chunks,
            new_embeddings,
            2
        )

        stored_chunks = get_chunks_by_document(document_id)
        stored_embeddings = get_embeddings_by_document(document_id)

        assert replaced_count == 2
        assert len(stored_chunks) == 2
        assert len(stored_embeddings) == 2
        assert stored_chunks[0]["text"] == "New chunk one"

        with get_connection() as connection:
            document = connection.execute(
                """
                SELECT total_pages, total_chunks, processing_status
                FROM documents
                WHERE id = ?
                """,
                (document_id,)
            ).fetchone()

        assert document["total_pages"] == 2
        assert document["total_chunks"] == 2
        assert document["processing_status"] == "completed"

    finally:
        cleanup_test_document(user_id, document_id)


def test_replace_document_chunks_rejects_wrong_owner():

    initialize_database()
    user_id, document_id = create_test_document()

    try:
        with pytest.raises(ValueError, match="ownership"):
            replace_document_chunks(
                document_id,
                "another-user",
                make_chunks(document_id, ["New chunk"]),
                make_embeddings(document_id, 1),
                1
            )

    finally:
        cleanup_test_document(user_id, document_id)


def test_replace_document_chunks_rolls_back_on_failure():

    initialize_database()
    user_id, document_id = create_test_document()

    try:
        old_chunks = make_chunks(
            document_id,
            ["Original chunk"]
        )

        old_embeddings = make_embeddings(document_id, 1)

        replace_document_chunks(
            document_id,
            user_id,
            old_chunks,
            old_embeddings,
            1
        )

        invalid_chunks = make_chunks(
            document_id,
            ["Replacement chunk"]
        )

        invalid_embeddings = make_embeddings(document_id, 1)

        # Force a database insertion failure using a duplicate index.
        invalid_chunks.append({
            "document_id": document_id,
            "chunk_index": 0,
            "page_number": 1,
            "text": "Duplicate chunk"
        })

        invalid_embeddings.append({
            "document_id": document_id,
            "chunk_index": 0,
            "embedding": [0.1] * 384,
            "model_name": "test-model"
        })

        with pytest.raises(ValueError, match="Duplicate chunk index"):
            replace_document_chunks(
                document_id,
                user_id,
                invalid_chunks,
                invalid_embeddings,
                1
            )

        stored_chunks = get_chunks_by_document(document_id)
        stored_embeddings = get_embeddings_by_document(document_id)

        assert len(stored_chunks) == 1
        assert stored_chunks[0]["text"] == "Original chunk"
        assert len(stored_embeddings) == 1

    finally:
        cleanup_test_document(user_id, document_id)