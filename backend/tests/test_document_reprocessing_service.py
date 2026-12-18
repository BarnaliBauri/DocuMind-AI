
from unittest.mock import patch

import pytest

from app.services.document_reprocessing_service import reprocess_document


DOCUMENT_ID = "test-document-123"
USER_ID = "test-user-123"


@pytest.fixture
def sample_document():
    return {
        "id": DOCUMENT_ID,
        "user_id": USER_ID,
        "original_filename": "test.pdf",
        "stored_filename": "test-document-123.pdf",
        "file_type": "pdf",
        "file_size": 1024,
        "total_pages": 1,
        "total_chunks": 1,
        "processing_status": "completed"
    }


@pytest.fixture
def sample_pages():
    return [
        {
            "page_number": 1,
            "text": "This is fresh extracted document text."
        },
        {
            "page_number": 2,
            "text": "This is additional document content."
        }
    ]


@pytest.fixture
def sample_chunks():
    return [
        {
            "document_id": DOCUMENT_ID,
            "chunk_index": 0,
            "page_number": 1,
            "text": "This is fresh extracted document text."
        },
        {
            "document_id": DOCUMENT_ID,
            "chunk_index": 1,
            "page_number": 2,
            "text": "This is additional document content."
        }
    ]


def test_reprocess_document_success(
    sample_document,
    sample_pages,
    sample_chunks
):
    fake_vectors = [
        [0.1] * 384,
        [0.2] * 384
    ]

    with (
        patch(
            "app.services.document_reprocessing_service.get_document_by_id",
            return_value=sample_document
        ),
        patch(
            "app.services.document_reprocessing_service.extract_pages",
            return_value=sample_pages
        ) as mock_extract,
        patch(
            "app.services.document_reprocessing_service.create_document_chunks",
            return_value=sample_chunks
        ),
        patch(
            "app.services.document_reprocessing_service.generate_embeddings",
            return_value=fake_vectors
        ) as mock_embeddings,
        patch(
            "app.services.document_reprocessing_service.replace_document_chunks",
            return_value=2
        ) as mock_replace,
        patch(
            "app.services.document_reprocessing_service.DOCUMENT_STORAGE_DIR"
        ) as mock_storage
    ):
        mock_storage.__truediv__.return_value.is_file.return_value = True

        result = reprocess_document(DOCUMENT_ID, USER_ID)

        assert result["document_id"] == DOCUMENT_ID
        assert result["filename"] == "test.pdf"
        assert result["total_pages"] == 2
        assert result["total_chunks"] == 2
        assert result["processing_status"] == "completed"

        mock_extract.assert_called_once()
        mock_embeddings.assert_called_once()
        mock_replace.assert_called_once()


def test_reprocess_document_rejects_wrong_owner():

    with patch(
        "app.services.document_reprocessing_service.get_document_by_id",
        return_value=None
    ):
        with pytest.raises(
            ValueError,
            match="Document not found or access denied"
        ):
            reprocess_document(DOCUMENT_ID, "another-user")


def test_reprocess_document_missing_file(sample_document):

    with (
        patch(
            "app.services.document_reprocessing_service.get_document_by_id",
            return_value=sample_document
        ),
        patch(
            "app.services.document_reprocessing_service.DOCUMENT_STORAGE_DIR"
        ) as mock_storage
    ):
        mock_storage.__truediv__.return_value.is_file.return_value = False

        with pytest.raises(
            FileNotFoundError,
            match="original document file"
        ):
            reprocess_document(DOCUMENT_ID, USER_ID)


def test_reprocess_document_empty_extracted_text(sample_document):

    empty_pages = [
        {
            "page_number": 1,
            "text": "   "
        }
    ]

    with (
        patch(
            "app.services.document_reprocessing_service.get_document_by_id",
            return_value=sample_document
        ),
        patch(
            "app.services.document_reprocessing_service.extract_pages",
            return_value=empty_pages
        ),
        patch(
            "app.services.document_reprocessing_service.DOCUMENT_STORAGE_DIR"
        ) as mock_storage
    ):
        mock_storage.__truediv__.return_value.is_file.return_value = True

        with pytest.raises(
            ValueError,
            match="No extractable text"
        ):
            reprocess_document(DOCUMENT_ID, USER_ID)


def test_reprocess_document_embedding_failure_preserves_existing_data(
    sample_document,
    sample_pages,
    sample_chunks
):

    with (
        patch(
            "app.services.document_reprocessing_service.get_document_by_id",
            return_value=sample_document
        ),
        patch(
            "app.services.document_reprocessing_service.extract_pages",
            return_value=sample_pages
        ),
        patch(
            "app.services.document_reprocessing_service.create_document_chunks",
            return_value=sample_chunks
        ),
        patch(
            "app.services.document_reprocessing_service.generate_embeddings",
            side_effect=RuntimeError("Embedding generation failed")
        ),
        patch(
            "app.services.document_reprocessing_service.replace_document_chunks"
        ) as mock_replace,
        patch(
            "app.services.document_reprocessing_service.DOCUMENT_STORAGE_DIR"
        ) as mock_storage
    ):
        mock_storage.__truediv__.return_value.is_file.return_value = True

        with pytest.raises(
            RuntimeError,
            match="Embedding generation failed"
        ):
            reprocess_document(DOCUMENT_ID, USER_ID)

        # Database replacement must never start after embedding failure.
        mock_replace.assert_not_called()