
import asyncio

import pytest

from app.services import document_comparison_service as service


def make_document(document_id, filename):
    return {
        "id": document_id,
        "original_filename": filename,
        "processing_status": "completed",
        "total_pages": 10
    }


def make_chunks(document_id, count=10):
    return [
        {
            "document_id": document_id,
            "chunk_index": index,
            "page_number": index + 1,
            "text": f"Research content for chunk {index}."
        }
        for index in range(count)
    ]


def test_comparison_requires_exactly_two_documents():
    with pytest.raises(ValueError, match="Exactly two"):
        asyncio.run(
            service.compare_documents(["doc-1"], "user-1")
        )


def test_comparison_rejects_same_document_twice():
    with pytest.raises(ValueError, match="different documents"):
        asyncio.run(
            service.compare_documents(
                ["doc-1", "doc-1"],
                "user-1"
            )
        )


def test_comparison_rejects_unavailable_document(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: None
    )

    with pytest.raises(ValueError, match="unavailable"):
        asyncio.run(
            service.compare_documents(
                ["doc-1", "doc-2"],
                "user-1"
            )
        )


def test_comparison_rejects_unprocessed_document(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: {
            **make_document(document_id, "research.pdf"),
            "processing_status": "processing"
        }
    )

    with pytest.raises(ValueError, match="finished processing"):
        asyncio.run(
            service.compare_documents(
                ["doc-1", "doc-2"],
                "user-1"
            )
        )


def test_comparison_rejects_documents_without_chunks(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf"
        )
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: []
    )

    with pytest.raises(ValueError, match="No extracted content"):
        asyncio.run(
            service.compare_documents(
                ["doc-1", "doc-2"],
                "user-1"
            )
        )


def test_comparison_generates_evidence_for_both_documents(monkeypatch):
    calls = []

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx
    ):
        calls.append({
            "prompt": prompt,
            "num_predict": num_predict,
            "num_ctx": num_ctx
        })

        if "DOCUMENT 1 EVIDENCE:" in prompt:
            assert "DOCUMENT 2 EVIDENCE:" in prompt
            assert "Similarity claims must cite evidence" in prompt
            assert "Never invent a contradiction" in prompt
            return "# Document Comparison\n\nEvidence-based comparison."

        if "DOCUMENT NAME:" in prompt:
            return "## Evidence Notes\n\nSource-supported findings."

        raise AssertionError("Unexpected prompt.")

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf"
        )
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(document_id)
    )

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response
    )

    result = asyncio.run(
        service.compare_documents(
            ["doc-1", "doc-2"],
            "user-1"
        )
    )

    assert len(result["documents"]) == 2
    assert result["documents"][0]["document_id"] == "doc-1"
    assert result["documents"][1]["document_id"] == "doc-2"

    assert result["analyzed_chunks"] == 20
    assert "Evidence-based comparison" in result["comparison"]

    # Two evidence batches per document, then one final comparison call.
    assert len(calls) == 5

    assert all(
        "doc-1.pdf" in calls[index]["prompt"]
        for index in (0, 1)
    )
    assert all(
        "doc-2.pdf" in calls[index]["prompt"]
        for index in (2, 3)
    )

    assert "DOCUMENT 1 EVIDENCE:" in calls[4]["prompt"]
    assert "DOCUMENT 2 EVIDENCE:" in calls[4]["prompt"]
    assert "Similarity claims must cite evidence" in calls[4]["prompt"]

    assert all(
        call["num_predict"] == service.EVIDENCE_BATCH_TOKENS
        for call in calls[:4]
    )
    assert calls[4]["num_predict"] == service.FINAL_COMPARISON_TOKENS

    assert all(
        call["num_ctx"] == service.COMPARISON_CONTEXT_TOKENS
        for call in calls
    )


def test_all_chunks_are_selected_in_document_order():
    chunks = make_chunks("doc-1", count=20)
    chunks.reverse()

    selected = service._select_representative_chunks(chunks)

    assert len(selected) == 20
    assert selected[0]["chunk_index"] == 0
    assert selected[-1]["chunk_index"] == 19


def test_format_document_includes_evidence_identifiers():
    document = make_document("doc-1", "research.pdf")
    chunks = [
        {
            "chunk_index": 3,
            "page_number": 5,
            "text": "A finding about machine learning."
        }
    ]

    formatted = service._format_document(document, chunks)

    assert "research.pdf" in formatted
    assert "PAGE: 5" in formatted
    assert "CHUNK: 3" in formatted
    assert "A finding about machine learning." in formatted


def test_format_document_ignores_empty_chunks():
    document = make_document("doc-1", "research.pdf")
    chunks = [
        {
            "chunk_index": 0,
            "page_number": 1,
            "text": "   "
        }
    ]

    formatted = service._format_document(document, chunks)

    assert formatted == "DOCUMENT: research.pdf\n\n"


def test_all_chunks_are_selected_for_small_documents():
    chunks = make_chunks("doc-1", count=2)

    selected = service._select_representative_chunks(chunks)

    assert len(selected) == 2
    assert selected == chunks


def test_comparison_rejects_empty_model_response(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf"
        )
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(document_id, count=1)
    )

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx
    ):
        if "DOCUMENT NAME:" in prompt:
            return "Evidence notes."
        return " "

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response
    )

    with pytest.raises(ValueError, match="empty comparison"):
        asyncio.run(
            service.compare_documents(
                ["doc-1", "doc-2"],
                "user-1"
            )
        )

