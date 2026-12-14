
from app.services.multi_document_search_service import (
    multi_document_search
)


# Dedicated test identity.
TEST_USER_ID = "test-multi-search-user"


def test_multi_document_search():

    query = "What skills and qualifications are required?"

    results = multi_document_search(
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

    # Verify result count.
    assert len(results) <= 5

    # Verify descending similarity order.
    scores = [
        result["similarity_score"]
        for result in results
    ]

    assert scores == sorted(scores, reverse=True)

    # Verify result structure.
    for result in results:
        assert result["document_name"]
        assert result["document_id"]
        assert result["text"]
        assert result["similarity_score"] >= 0.30

    print("\nMulti-document search test passed!")


def test_empty_query():

    try:
        multi_document_search(
            query="",
            user_id=TEST_USER_ID
        )

    except ValueError as error:
        print("\nEmpty query correctly rejected:", error)

    else:
        raise AssertionError("Empty query was not rejected.")


if __name__ == "__main__":

    test_multi_document_search()
    test_empty_query()

    print("\nAll multi-document search tests passed!")