from app.db.database import initialize_database
from app.repositories.user_repository import get_user_by_email

from app.repositories.document_repository import (
    save_document,
    get_document_by_id,
    get_all_documents,
    delete_document_metadata
)


def test_document_repository():
    initialize_database()

    user = get_user_by_email("documind.test@example.com")
    assert user is not None, "Register the test account first."
    user_id = user["id"]

    document_id = "test-metadata-001"

    # Ensure the test can be run repeatedly.
    delete_document_metadata(document_id, user_id)

    test_document = {
        "id": document_id,
        "user_id": user_id,
        "original_filename": "sample_research.pdf",
        "stored_filename": "test-metadata-001.pdf",
        "file_type": ".pdf",
        "file_size": 150000,
        "total_pages": 5,
        "total_chunks": 12,
        "processing_status": "completed"
    }

    save_document(test_document)
    print("1. Document metadata saved successfully!")

    document = get_document_by_id(document_id, user_id)

    assert document is not None
    assert document["original_filename"] == "sample_research.pdf"
    assert document["total_pages"] == 5

    print("2. Document retrieved successfully!")
    print(f"   Filename: {document['original_filename']}")
    print(f"   Pages: {document['total_pages']}")
    print(f"   Chunks: {document['total_chunks']}")

    documents = get_all_documents(user_id=user_id)

    assert any(item["id"] == document_id for item in documents)

    print(f"3. Document listing successful! Total records: {len(documents)}")

    deleted = delete_document_metadata(document_id, user_id)

    assert deleted is True
    assert get_document_by_id(document_id, user_id) is None

    print("4. Document metadata deleted successfully!")
    print("All document repository tests passed!")


if __name__ == "__main__":
    test_document_repository()