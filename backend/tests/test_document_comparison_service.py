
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


def test_comparison_generates_result_for_two_documents(monkeypatch):
    async def fake_generate_response(prompt, num_predict):
        assert "DOCUMENT 1:" in prompt
        assert "DOCUMENT 2:" in prompt
        assert num_predict == 900
        return "# Document Comparison\n\nBoth documents discuss AI."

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
    assert result["analyzed_chunks"] == 16
    assert "Both documents discuss AI" in result["comparison"]


def test_representative_chunk_selection():
    chunks = make_chunks("doc-1", count=20)

    selected = service._select_representative_chunks(chunks)

    assert len(selected) == 8
    assert selected[0]["chunk_index"] == 0
    assert selected[-1]["chunk_index"] == 19