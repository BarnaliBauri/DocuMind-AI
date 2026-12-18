from app.db.database import get_connection, initialize_database
from app.repositories.user_repository import get_user_by_email

from app.repositories.document_repository import (
    get_document_by_id,
    update_processing_status
)


TEST_DOCUMENT_ID = "processing-status-test-001"


def get_test_user_id():
    user = get_user_by_email("documind.test@example.com")
    assert user is not None, "Register the test account first."
    return user["id"]


def setup_test_document():
    """Create a fresh test document owned by the test user."""

    initialize_database()
    user_id = get_test_user_id()

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM documents WHERE id = ?",
            (TEST_DOCUMENT_ID,)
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
                TEST_DOCUMENT_ID,
                user_id,
                "status_test.pdf",
                "status_test.pdf",
                ".pdf",
                1024,
                1,
                2,
                "processing"
            )
        )

    return user_id


def test_update_processing_status():
    user_id = setup_test_document()

    document = get_document_by_id(TEST_DOCUMENT_ID, user_id)
    assert document["processing_status"] == "processing"

    updated = update_processing_status(
        TEST_DOCUMENT_ID,
        user_id,
        "completed"
    )
    assert updated is True

    document = get_document_by_id(TEST_DOCUMENT_ID, user_id)
    assert document["processing_status"] == "completed"

    update_processing_status(
        TEST_DOCUMENT_ID,
        user_id,
        "failed"
    )

    document = get_document_by_id(TEST_DOCUMENT_ID, user_id)
    assert document["processing_status"] == "failed"

    print("Processing status update test passed!")


def test_invalid_processing_status():
    user_id = setup_test_document()

    try:
        update_processing_status(
            TEST_DOCUMENT_ID,
            user_id,
            "unknown"
        )
        assert False, "Invalid status should be rejected."

    except ValueError:
        print("Invalid status correctly rejected.")


def test_nonexistent_document():
    user_id = get_test_user_id()

    updated = update_processing_status(
        "nonexistent-document-123",
        user_id,
        "completed"
    )

    assert updated is False
    print("Nonexistent document test passed!")