
import app.services.semantic_search_service as search_service


TEST_USER_ID = "test-semantic-search-user"
DOCUMENT_ID = "semantic-search-test-document"


def mock_search_dependencies(monkeypatch):
    """Provide sample owned-document data without changing the real database."""

    monkeypatch.setattr(
        search_service,
        "get_document_by_id",
        lambda document_id, user_id: {
            "id": DOCUMENT_ID,
            "user_id": TEST_USER_ID,
            "original_filename": "semantic_test.pdf",
            "processing_status": "completed"
        } if document_id == DOCUMENT_ID and user_id == TEST_USER_ID else None
    )

    # Query embedding: 384-dimensional Python list.
    query_vector = [1.0] + [0.0] * 383

    monkeypatch.setattr(
        search_service,
        "generate_query_embedding",
        lambda query: query_vector
    )

    # Document embeddings: Python lists, not JSON strings.
    document_embeddings = [
        {
            "chunk_index": 0,
            "embedding": [1.0] + [0.0] * 383
        },
        {
            "chunk_index": 1,
            "embedding": [0.8, 0.6] + [0.0] * 382
        },
        {
            "chunk_index": 2,
            "embedding": [0.0, 1.0] + [0.0] * 382
        }
    ]

    monkeypatch.setattr(
        search_service,
        "get_embeddings_by_document",
        lambda document_id: document_embeddings
    )

    monkeypatch.setattr(
        search_service,
        "get_chunks_by_document",
        lambda document_id: [
            {
                "chunk_index": 0,
                "page_number": 1,
                "text": "Python programming and machine learning skills."
            },
            {
                "chunk_index": 1,
                "page_number": 2,
                "text": "Experience with artificial intelligence and data analysis."
            },
            {
                "chunk_index": 2,
                "page_number": 3,
                "text": "General business communication skills."
            }
        ]
    )


def test_semantic_search(monkeypatch):
    mock_search_dependencies(monkeypatch)

    results = search_service.semantic_search(
        query="What skills and qualifications are required?",
        document_id=DOCUMENT_ID,
        user_id=TEST_USER_ID,
        top_k=3,
        min_similarity=0.30
    )

    print("\nSemantic Search Results")
    print("=" * 60)
    print("Total results:", len(results))

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Chunk index:", result["chunk_index"])
        print("Similarity:", round(result["similarity_score"], 4))
        print("Text:", result["text"][:200])

    assert len(results) > 0
    assert len(results) <= 3

    scores = [
        result["similarity_score"]
        for result in results
    ]

    assert scores == sorted(scores, reverse=True)

    for result in results:
        assert result["similarity_score"] >= 0.30
        assert len(result["text"]) > 0

    print("\nSemantic search test passed!")


def test_invalid_query():
    try:
        search_service.semantic_search(
            query="",
            document_id=DOCUMENT_ID,
            user_id=TEST_USER_ID
        )
    except ValueError as error:
        print("\nEmpty query rejected:", error)
    else:
        raise AssertionError("Empty query was not rejected.")


def test_invalid_top_k():
    try:
        search_service.semantic_search(
            query="What skills are required?",
            document_id=DOCUMENT_ID,
            user_id=TEST_USER_ID,
            top_k=0
        )
    except ValueError as error:
        print("\nInvalid top_k rejected:", error)
    else:
        raise AssertionError("Invalid top_k was not rejected.")


def test_invalid_threshold():
    try:
        search_service.semantic_search(
            query="What skills are required?",
            document_id=DOCUMENT_ID,
            user_id=TEST_USER_ID,
            min_similarity=1.5
        )
    except ValueError as error:
        print("\nInvalid threshold rejected:", error)
    else:
        raise AssertionError("Invalid threshold was not rejected.")


def test_nonexistent_document(monkeypatch):
    mock_search_dependencies(monkeypatch)

    try:
        search_service.semantic_search(
            query="What skills are required?",
            document_id="nonexistent-document-123",
            user_id=TEST_USER_ID
        )
    except ValueError as error:
        print("\nMissing document rejected:", error)
    else:
        raise AssertionError("Missing document was not rejected.")


if __name__ == "__main__":
    print("\nAll semantic search reliability tests passed!")