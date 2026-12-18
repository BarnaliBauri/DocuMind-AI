from app.db.database import initialize_database
from app.repositories.user_repository import get_user_by_email
from app.repositories.document_repository import (
    save_document,
    get_document_by_id,
    delete_document_and_chunks
)
from app.repositories.chunk_repository import (
    save_chunks,
    count_chunks
)


def test_document_deletion():
    initialize_database()

    user = get_user_by_email("documind.test@example.com")
    assert user is not None, "Register the test account first."
    user_id = user["id"]

    document_id = "test-deletion-001"

    # Remove an earlier copy if this test is being rerun.
    delete_document_and_chunks(document_id, user_id)

    test_document = {
        "id": document_id,
        "user_id": user_id,
        "original_filename": "deletion_test.pdf",
        "stored_filename": "test-deletion-001.pdf",
        "file_type": ".pdf",
        "file_size": 100000,
        "total_pages": 2,
        "total_chunks": 3,
        "processing_status": "completed"
    }

    save_document(test_document)

    test_chunks = [
        {
            "document_id": document_id,
            "chunk_index": 0,
            "page_number": 1,
            "text": "This is the first test chunk."
        },
        {
            "document_id": document_id,
            "chunk_index": 1,
            "page_number": 1,
            "text": "This is the second test chunk."
        },
        {
            "document_id": document_id,
            "chunk_index": 2,
            "page_number": 2,
            "text": "This is the third test chunk."
        }
    ]

    save_chunks(test_chunks)

    assert get_document_by_id(document_id, user_id) is not None
    assert count_chunks(document_id) == 3

    deleted = delete_document_and_chunks(document_id, user_id)
    assert deleted is True

    assert get_document_by_id(document_id, user_id) is None
    assert count_chunks(document_id) == 0

    deleted_again = delete_document_and_chunks(document_id, user_id)
    assert deleted_again is False

    print("All document deletion tests passed!")


if __name__ == "__main__":
    test_document_deletion()