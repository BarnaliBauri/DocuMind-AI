
import pytest

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user


# Test users
TEST_USER = {
    "id": "document-api-test-user",
    "full_name": "Document API Test User",
    "email": "document-api-test@example.com"
}


@pytest.fixture
def authenticated_client():
    """
    Create a test client with an authenticated test user.

    This avoids requiring a real login for every test.
    """

    app.dependency_overrides[get_current_user] = lambda: TEST_USER

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.pop(get_current_user, None)


def test_unauthenticated_document_request():
    """
    Verify that users without a JWT token cannot access documents.
    """

    with TestClient(app) as client:
        response = client.get("/api/documents/")

    assert response.status_code == 401


def test_list_documents_uses_authenticated_user(authenticated_client):
    """
    Verify that document listing is restricted to the logged-in user.
    """

    with patch(
        "app.api.documents.count_documents",
        return_value=0
    ) as mock_count, patch(
        "app.api.documents.get_all_documents",
        return_value=[]
    ) as mock_get_all:

        response = authenticated_client.get("/api/documents/")

    assert response.status_code == 200

    mock_count.assert_called_once()

    assert mock_count.call_args.kwargs["user_id"] == TEST_USER["id"]

    assert (
        mock_get_all.call_args.kwargs["user_id"]
        == TEST_USER["id"]
    )

    assert response.json()["documents"] == []


@pytest.mark.parametrize(
    "method, endpoint, request_data",
    [
        ("GET", "/api/documents/test-document-id", None),

        (
            "PATCH",
            "/api/documents/test-document-id/rename",
            {"new_filename": "renamed.pdf"}
        ),

        ("GET", "/api/documents/test-document-id/download", None),

        ("GET", "/api/documents/test-document-id/preview", None),

        ("GET", "/api/documents/test-document-id/chunks", None),

        ("DELETE", "/api/documents/test-document-id", None),
    ]
)
def test_user_cannot_access_another_users_document(
    authenticated_client,
    method,
    endpoint,
    request_data
):
    """
    Verify that inaccessible documents return 404.

    The mocked repository returns None, representing a document
    that does not belong to the authenticated user.
    """

    with patch(
        "app.api.documents.get_document_by_id",
        return_value=None
    ) as mock_get_document:

        response = authenticated_client.request(
            method,
            endpoint,
            json=request_data
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."

    mock_get_document.assert_called_once()

    assert (
        mock_get_document.call_args.args[1]
        == TEST_USER["id"]
    )


def test_upload_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("sample.txt", b"Sample document", "text/plain")}
        )

    assert response.status_code == 401


def test_upload_rejects_unsupported_file(authenticated_client):
    response = authenticated_client.post(
        "/api/documents/upload",
        files={"file": ("sample.exe", b"invalid file", "application/octet-stream")}
    )

    assert response.status_code == 400
    assert "Only PDF, DOCX and TXT" in response.json()["detail"]


def test_upload_rejects_empty_file(authenticated_client):
    response = authenticated_client.post(
        "/api/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty."


def test_upload_rejects_file_over_10_mb(authenticated_client):
    from app.api.documents import MAX_FILE_SIZE

    oversized_content = b"a" * (MAX_FILE_SIZE + 1)

    response = authenticated_client.post(
        "/api/documents/upload",
        files={"file": ("large.txt", oversized_content, "text/plain")}
    )

    assert response.status_code == 413
    assert "10 MB" in response.json()["detail"]


def test_upload_saves_authenticated_user_id(
    authenticated_client,
    tmp_path
):
    from unittest.mock import patch

    with patch(
        "app.api.documents.STORAGE_DIR",
        tmp_path
    ), patch(
        "app.api.documents.extract_pages",
        return_value=[
            {"page_number": None, "text": "This is a sample document."}
        ]
    ), patch(
        "app.api.documents.create_document_chunks",
        return_value=[
            {
                "document_id": "temporary-id",
                "chunk_index": 0,
                "page_number": None,
                "text": "This is a sample document."
            }
        ]
    ), patch(
        "app.api.documents.save_chunks",
        return_value=1
    ), patch(
        "app.api.documents.save_document"
    ) as mock_save_document, patch(
        "app.api.documents.generate_and_save_document_embeddings",
        return_value={
            "embeddings_saved": 1,
            "dimensions": 384,
            "model_name": "BAAI/bge-small-en-v1.5"
        }
    ), patch(
        "app.api.documents.update_processing_status",
        return_value=True
    ):

        response = authenticated_client.post(
            "/api/documents/upload",
            files={"file": ("sample.txt", b"Sample document", "text/plain")}
        )

    assert response.status_code == 200
    assert response.json()["processing_status"] == "completed"

    saved_metadata = mock_save_document.call_args.args[0]

    assert saved_metadata["user_id"] == TEST_USER["id"]
    assert saved_metadata["original_filename"] == "sample.txt"

