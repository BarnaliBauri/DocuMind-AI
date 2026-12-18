from app.db.database import initialize_database
from app.repositories.user_repository import get_user_by_email

from app.repositories.document_repository import (
    save_document,
    get_all_documents,
    count_documents,
    delete_document_metadata
)


def test_document_search():
    initialize_database()

    user = get_user_by_email("documind.test@example.com")
    assert user is not None, "Register the test account first."
    user_id = user["id"]

    test_documents = [
        {
            "id": "repo-test-001",
            "user_id": user_id,
            "original_filename": "repo_test_BHEL.pdf",
            "stored_filename": "repo-test-001.pdf",
            "file_type": ".pdf",
            "file_size": 100000,
            "total_pages": 5,
            "total_chunks": 10,
            "processing_status": "completed"
        },
        {
            "id": "repo-test-002",
            "user_id": user_id,
            "original_filename": "repo_test_Research.docx",
            "stored_filename": "repo-test-002.docx",
            "file_type": ".docx",
            "file_size": 200000,
            "total_pages": 8,
            "total_chunks": 15,
            "processing_status": "completed"
        },
        {
            "id": "repo-test-003",
            "user_id": user_id,
            "original_filename": "repo_test_Notes.txt",
            "stored_filename": "repo-test-003.txt",
            "file_type": ".txt",
            "file_size": 50000,
            "total_pages": 1,
            "total_chunks": 2,
            "processing_status": "completed"
        }
    ]

    try:
        # Remove previous copies so the test can be rerun.
        for document in test_documents:
            delete_document_metadata(document["id"], user_id)

        # Step 1: Save test documents.
        for document in test_documents:
            save_document(document)

        print("1. Three test documents saved!")

        # Step 2: Test filename search.
        results = get_all_documents(
            user_id=user_id,
            search="repo_test_BHEL"
        )

        assert len(results) == 1
        assert results[0]["original_filename"] == "repo_test_BHEL.pdf"

        print("2. Filename search passed!")

        # Step 3: Test file type filtering.
        results = get_all_documents(
            user_id=user_id,
            file_type=".pdf"
        )

        assert all(doc["file_type"] == ".pdf" for doc in results)
        assert any(doc["id"] == "repo-test-001" for doc in results)

        print("3. File type filtering passed!")

        # Step 4: Test sorting by file size.
        results = get_all_documents(
            user_id=user_id,
            search="repo_test_",
            sort_by="file_size",
            sort_order="desc"
        )

        sizes = [doc["file_size"] for doc in results]
        assert sizes == sorted(sizes, reverse=True)

        print("4. Sorting passed!")

        # Step 5: Test pagination.
        results = get_all_documents(
            user_id=user_id,
            search="repo_test_",
            limit=2,
            offset=0
        )

        assert len(results) == 2

        print("5. Pagination passed!")

        # Step 6: Test document count.
        total = count_documents(
            user_id=user_id,
            search="repo_test_"
        )

        assert total == 3

        print("6. Document counting passed!")
        print("All document search tests passed!")

    finally:
        # Delete only these test documents.
        for document in test_documents:
            delete_document_metadata(document["id"], user_id)


if __name__ == "__main__":
    test_document_search()