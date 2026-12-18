
from app.db.database import get_connection
from app.repositories.chunk_repository import (
    get_chunks_by_document,
    save_chunks
)
from app.repositories.embedding_repository import (
    get_embeddings_by_document,
    count_embeddings
)
from app.services.document_embedding_service import (
    generate_and_save_document_embeddings
)

# Existing BHEL document: read-only source for test data.
SOURCE_DOCUMENT_ID = "45820671-fc22-4c60-a62f-73fb56a657f3"


def test_generate_and_save_document_embeddings():

    print("\nStarting document embedding integration test...")

    # Read the existing BHEL chunks without modifying them.
    source_chunks = get_chunks_by_document(SOURCE_DOCUMENT_ID)

    assert len(source_chunks) == 36, (
        f"Expected 36 BHEL chunks, found {len(source_chunks)}"
    )

    # Create a separate document ID for this test.
    import uuid
    test_document_id = f"embedding-test-{uuid.uuid4()}"

    # Copy the source chunks under the temporary ID.
    test_chunks = [
        {
            "document_id": test_document_id,
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk["page_number"],
            "text": chunk["text"]
        }
        for chunk in source_chunks
    ]

    try:
        save_chunks(test_chunks)

        # Generate real embeddings for the temporary document.
        result = generate_and_save_document_embeddings(test_document_id)

        print("\nEmbedding generation results:")
        print("Document ID:", result["document_id"])
        print("Total chunks:", result["total_chunks"])
        print("Embeddings saved:", result["embeddings_saved"])
        print("Vector dimensions:", result["dimensions"])
        print("Model:", result["model_name"])

        saved_embeddings = get_embeddings_by_document(test_document_id)

        assert result["total_chunks"] == 36
        assert result["embeddings_saved"] == 36
        assert result["dimensions"] == 384
        assert len(saved_embeddings) == 36

        assert all(
            len(item["embedding"]) == 384
            for item in saved_embeddings
        )

        assert all(
            item["document_id"] == test_document_id
            for item in saved_embeddings
        )

        assert all(
            item["model_name"] == "BAAI/bge-small-en-v1.5"
            for item in saved_embeddings
        )

        assert count_embeddings(test_document_id) == 36

        print("\nAll 36 real embeddings verified successfully!")
        print("Document embedding integration test passed!")

    finally:
        # Deleting these chunks also deletes their embeddings
        # because the database uses ON DELETE CASCADE.
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM document_chunks WHERE document_id = ?",
                (test_document_id,)
            )


if __name__ == "__main__":
    import unittest
    unittest.main()