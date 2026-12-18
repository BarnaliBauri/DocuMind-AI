
import pytest

from app.services import multi_document_search_service


# Dedicated test identity.
TEST_USER_ID = "test-multi-search-user"


def test_multi_document_search():

    query = "What skills and qualifications are required?"

    results = multi_document_search_service.multi_document_search(
        query=query,
        user_id=TEST_USER_ID,
        top_k=5,
        min_similarity=0.30
    )

    print("\nMULTI-DOCUMENT SEARCH RESULTS")
    print("=" * 65)

    print("Total results:", len(results))

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Document:", result["document_name"])
        print("Document ID:", result["document_id"])
        print("Chunk index:", result["chunk_index"])
        print("Page number:", result["page_number"])
        print(
            "Similarity:",
            round(result["similarity_score"], 4)
        )
        print("Text:", result["text"][:250])

    assert len(results) <= 5

    scores = [
        result["similarity_score"]
        for result in results
    ]

    assert scores == sorted(scores, reverse=True)

    for result in results:
        assert result["document_name"]
        assert result["document_id"]
        assert result["text"]
        assert result["similarity_score"] >= 0.30

    print("\nMulti-document search test passed!")


def test_empty_query():

    with pytest.raises(
        ValueError,
        match="Search query cannot be empty."
    ):
        multi_document_search_service.multi_document_search(
            query="",
            user_id=TEST_USER_ID
        )


def test_rejects_document_owned_by_another_user(monkeypatch):

    foreign_document_id = "user-a-private-document"

    # User B can retrieve only their own documents.
    monkeypatch.setattr(
        multi_document_search_service,
        "get_all_documents",
        lambda user_id: [
            {
                "id": "user-b-own-document",
                "original_filename": "user_b.pdf",
                "processing_status": "completed"
            }
        ]
    )

    # These functions must never run for a foreign document.
    def unexpected_call(*args, **kwargs):
        raise AssertionError(
            "Document retrieval must not happen for an unauthorized document."
        )

    monkeypatch.setattr(
        multi_document_search_service,
        "generate_query_embedding",
        unexpected_call
    )

    monkeypatch.setattr(
        multi_document_search_service,
        "get_embeddings_by_document",
        unexpected_call
    )

    monkeypatch.setattr(
        multi_document_search_service,
        "get_chunks_by_document",
        unexpected_call
    )

    with pytest.raises(
        ValueError,
        match="One or more selected documents are unavailable."
    ):
        multi_document_search_service.multi_document_search(
            query="Explain this document.",
            user_id="user-b",
            document_ids=[foreign_document_id]
        )


if __name__ == "__main__":

    test_multi_document_search()
    test_empty_query()

    print("\nAll multi-document search tests passed!")