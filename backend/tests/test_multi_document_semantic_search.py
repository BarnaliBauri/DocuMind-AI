import pytest

import app.services.semantic_search_service as search_service


TEST_USER_ID = "multi-search-test-user"


def make_result(document_id, chunk_index, score):
    return {
        "document_id": document_id,
        "document_name": f"{document_id}.pdf",
        "chunk_index": chunk_index,
        "page_number": chunk_index + 1,
        "text": f"Evidence from {document_id}, chunk {chunk_index}.",
        "similarity_score": score,
    }


def test_multi_document_search_balances_evidence(monkeypatch):
    document_results = {
        "doc-a": [
            make_result("doc-a", 0, 0.99),
            make_result("doc-a", 1, 0.95),
            make_result("doc-a", 2, 0.90),
        ],
        "doc-b": [
            make_result("doc-b", 0, 0.85),
            make_result("doc-b", 1, 0.80),
            make_result("doc-b", 2, 0.75),
        ],
    }

    calls = []

    def fake_semantic_search(**kwargs):
        calls.append(kwargs)
        return document_results[kwargs["document_id"]]

    monkeypatch.setattr(
        search_service,
        "semantic_search",
        fake_semantic_search,
    )

    results = search_service.multi_document_semantic_search(
        query="Compare the main findings.",
        document_ids=["doc-a", "doc-b"],
        user_id=TEST_USER_ID,
        top_k_per_document=3,
        total_top_k=4,
    )

    assert len(calls) == 2
    assert len(results) == 4

    # Both documents must contribute evidence.
    assert {item["document_id"] for item in results} == {
        "doc-a",
        "doc-b",
    }

    # Final results must be ranked by similarity.
    scores = [item["similarity_score"] for item in results]
    assert scores == sorted(scores, reverse=True)

    # Source metadata must remain available.
    for result in results:
        assert result["document_id"]
        assert result["document_name"]
        assert result["chunk_index"] >= 0
        assert result["page_number"] >= 1
        assert result["text"]


def test_multi_document_search_removes_duplicate_document_ids(
    monkeypatch,
):
    calls = []

    def fake_semantic_search(**kwargs):
        calls.append(kwargs["document_id"])
        return [make_result(kwargs["document_id"], 0, 0.9)]

    monkeypatch.setattr(
        search_service,
        "semantic_search",
        fake_semantic_search,
    )

    results = search_service.multi_document_semantic_search(
        query="Find important evidence.",
        document_ids=["doc-a", "doc-a", "doc-b"],
        user_id=TEST_USER_ID,
    )

    assert calls == ["doc-a", "doc-b"]
    assert len(results) == 2


def test_multi_document_search_removes_duplicate_chunk_references(
    monkeypatch,
):
    def fake_semantic_search(**kwargs):
        return [
            make_result(kwargs["document_id"], 0, 0.95),
            make_result(kwargs["document_id"], 0, 0.90),
            make_result(kwargs["document_id"], 1, 0.85),
        ]

    monkeypatch.setattr(
        search_service,
        "semantic_search",
        fake_semantic_search,
    )

    results = search_service.multi_document_semantic_search(
        query="Find evidence.",
        document_ids=["doc-a"],
        user_id=TEST_USER_ID,
    )

    assert len(results) == 2
    assert len({
        (item["document_id"], item["chunk_index"])
        for item in results
    }) == 2


@pytest.mark.parametrize(
    "document_ids",
    [
        [],
        [""],
        ["doc-a", None],
    ],
)
def test_multi_document_search_rejects_invalid_document_ids(
    document_ids,
):
    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query="Find evidence.",
            document_ids=document_ids,
            user_id=TEST_USER_ID,
        )


def test_multi_document_search_rejects_empty_query():
    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query=" ",
            document_ids=["doc-a"],
            user_id=TEST_USER_ID,
        )


def test_multi_document_search_rejects_invalid_limits():
    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query="Find evidence.",
            document_ids=["doc-a"],
            user_id=TEST_USER_ID,
            top_k_per_document=0,
        )

    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query="Find evidence.",
            document_ids=["doc-a"],
            user_id=TEST_USER_ID,
            total_top_k=0,
        )


def test_multi_document_search_rejects_invalid_similarity():
    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query="Find evidence.",
            document_ids=["doc-a"],
            user_id=TEST_USER_ID,
            min_similarity=1.5,
        )


def test_multi_document_search_requires_user_id():
    with pytest.raises(ValueError):
        search_service.multi_document_semantic_search(
            query="Find evidence.",
            document_ids=["doc-a"],
            user_id="",
        )