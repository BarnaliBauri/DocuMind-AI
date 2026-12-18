
from app.db.database import get_connection

from app.repositories.embedding_repository import (
    save_embeddings,
    get_embeddings_by_document,
    count_embeddings,
    delete_embeddings_by_document
)


TEST_DOCUMENT_ID = "embedding-repository-test"


def setup_test_data():
    """Create clean test chunks before running tests."""

    with get_connection() as connection:

        # Remove previous test records.
        # Related embeddings are automatically deleted
        # because of the database foreign key cascade.
        connection.execute(
            "DELETE FROM document_chunks WHERE document_id = ?",
            (TEST_DOCUMENT_ID,)
        )

        # Create two test chunks.
        connection.executemany(
            """
            INSERT INTO document_chunks
            (document_id, chunk_index, page_number, text)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    TEST_DOCUMENT_ID,
                    0,
                    1,
                    "BHEL manufactures power equipment."
                ),
                (
                    TEST_DOCUMENT_ID,
                    1,
                    1,
                    "BHEL provides engineering services."
                )
            ]
        )


def test_save_embeddings():
    """Test saving multiple embeddings."""

    sample_embeddings = [
        {
            "document_id": TEST_DOCUMENT_ID,
            "chunk_index": 0,
            "embedding": [0.12, 0.25, -0.08, 0.45],
            "model_name": "BAAI/bge-small-en-v1.5"
        },
        {
            "document_id": TEST_DOCUMENT_ID,
            "chunk_index": 1,
            "embedding": [0.31, -0.14, 0.22, 0.67],
            "model_name": "BAAI/bge-small-en-v1.5"
        }
    ]

    saved_count = save_embeddings(sample_embeddings)

    print("\nEmbedding saving test:")
    print("Expected embeddings: 2")
    print("Saved embeddings:", saved_count)

    assert saved_count == 2

    print("Embedding saving test passed!")


def test_get_embeddings_by_document():
    """Test retrieving and restoring stored embeddings."""

    embeddings = get_embeddings_by_document(TEST_DOCUMENT_ID)

    print("\nEmbedding retrieval test:")
    print("Retrieved embeddings:", len(embeddings))

    for embedding in embeddings:
        print(
            f"Chunk {embedding['chunk_index']}: "
            f"{len(embedding['embedding'])} dimensions"
        )

    assert len(embeddings) == 2

    assert embeddings[0]["embedding"] == [
        0.12, 0.25, -0.08, 0.45
    ]

    assert embeddings[1]["embedding"] == [
        0.31, -0.14, 0.22, 0.67
    ]

    assert all(
        item["model_name"] == "BAAI/bge-small-en-v1.5"
        for item in embeddings
    )

    print("Embedding retrieval test passed!")


def test_count_embeddings():
    """Test counting embeddings for a document."""

    count = count_embeddings(TEST_DOCUMENT_ID)

    print("\nEmbedding count test:")
    print("Expected embeddings: 2")
    print("Counted embeddings:", count)

    assert count == 2

    print("Embedding count test passed!")


def test_delete_embeddings():
    """Test deleting all embeddings belonging to a document."""

    deleted_count = delete_embeddings_by_document(
        TEST_DOCUMENT_ID
    )

    print("\nEmbedding deletion test:")
    print("Expected deleted embeddings: 2")
    print("Actually deleted:", deleted_count)

    assert deleted_count == 2

    # Verify that no embeddings remain.
    remaining_count = count_embeddings(TEST_DOCUMENT_ID)

    print("Remaining embeddings:", remaining_count)

    assert remaining_count == 0

    # Verify retrieval returns an empty list.
    remaining_embeddings = get_embeddings_by_document(
        TEST_DOCUMENT_ID
    )

    assert remaining_embeddings == []

    print("Embedding deletion test passed!")


if __name__ == "__main__":

    setup_test_data()

    test_save_embeddings()
    test_get_embeddings_by_document()
    test_count_embeddings()
    test_delete_embeddings()

    print("\nAll embedding repository tests passed!")