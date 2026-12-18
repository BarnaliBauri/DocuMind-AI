
import asyncio

import pytest

from app.services import document_insights_service as service


def make_chunks(count=12):
    return [
        {
            "document_id": "doc-1",
            "chunk_index": index,
            "page_number": index // 2 + 1,
            "text": f"Document evidence passage number {index}.",
        }
        for index in range(count)
    ]


def complete_insights():
    return """
## 1. Executive Summary
The document discusses its main subject and purpose [S1].

## 2. Key Findings
The supplied evidence establishes several findings [S2].

## 3. Important Concepts
The document explains its central concepts and terminology [S3].

## 4. Key Facts and Figures
The supplied passages contain documented information and measurements [S4].

## 5. Limitations and Missing Information
Some limitations are documented in the supplied evidence [S5].

## 6. Conclusion
The evidence supports a limited conclusion about the document's subject [S6].
"""


def test_select_representative_chunks_covers_document():
    chunks = make_chunks(20)

    selected = service.select_representative_chunks(
        chunks,
        max_chunks=5,
    )

    assert len(selected) == 5
    assert selected[0]["chunk_index"] == 0
    assert selected[-1]["chunk_index"] == 19

    indexes = [
        chunk["chunk_index"]
        for chunk in selected
    ]

    assert indexes == sorted(indexes)


def test_select_representative_chunks_returns_all_small_documents():
    chunks = make_chunks(3)

    selected = service.select_representative_chunks(chunks)

    assert selected == chunks


def test_select_representative_chunks_rejects_invalid_limit():
    with pytest.raises(ValueError):
        service.select_representative_chunks(
            make_chunks(),
            max_chunks=0,
        )


def test_build_insight_sources_preserves_page_references():
    sources = service.build_insight_sources(
        make_chunks(3)
    )

    assert len(sources) == 3
    assert sources[0]["source_id"] == "S1"
    assert sources[0]["chunk_index"] == 0
    assert sources[0]["page_number"] == 1


def test_build_insight_sources_limits_total_evidence():
    chunks = make_chunks(20)

    sources = service.build_insight_sources(chunks)

    assert len(sources) <= service.MAX_EVIDENCE_CHUNKS
    assert sum(len(source["text"]) for source in sources) <= (
        service.MAX_TOTAL_EVIDENCE_CHARS
    )


def test_build_insights_prompt_contains_only_selected_evidence():
    sources = [
        {
            "source_id": "S1",
            "page_number": 2,
            "chunk_index": 3,
            "text": "Important evidence passage.",
        }
    ]

    prompt = service.build_document_insights_prompt(
        "paper.pdf",
        sources,
    )

    assert "paper.pdf" in prompt
    assert "[S1]" in prompt
    assert "Important evidence passage." in prompt
    assert "PAGE: 2" in prompt


def test_validate_insight_citations_removes_invalid_ids():
    sources = [{"source_id": "S1"}]

    result = service.validate_insight_citations(
        "Finding [S1]. Unsupported claim [S99].",
        sources,
    )

    assert "[S1]" in result
    assert "[S99]" not in result
    assert "[Unverified citation removed]" in result


def test_extract_insight_sections():
    sections = service.extract_insight_sections(
        complete_insights()
    )

    assert len(sections) == 6
    assert "Executive Summary" in sections
    assert "Conclusion" in sections


def test_validate_document_insights_accepts_complete_content():
    sources = [
        {"source_id": f"S{index}"}
        for index in range(1, 7)
    ]

    result = service.validate_document_insights(
        complete_insights(),
        sources,
    )

    assert len(result["sections"]) == 6
    assert "[S1]" in result["content"]


def test_validate_document_insights_rejects_incomplete_content():
    with pytest.raises(
        RuntimeError,
        match="incomplete document insights",
    ):
        service.validate_document_insights(
            "## 1. Executive Summary\nShort.",
            [],
        )


def test_validate_document_insights_rejects_unverified_citations():
    with pytest.raises(
        RuntimeError,
        match="unverified citations",
    ):
        service.validate_document_insights(
            complete_insights().replace("[S6]", "[S99]"),
            [{"source_id": f"S{i}"} for i in range(1, 7)],
        )


def test_generate_document_insights_success(monkeypatch):
    document = {
        "id": "doc-1",
        "original_filename": "paper.pdf",
        "processing_status": "completed",
    }

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(6),
    )

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        assert "paper.pdf" in prompt
        assert num_predict == service.INSIGHTS_TOKENS
        assert num_ctx == service.INSIGHTS_CONTEXT_TOKENS
        return complete_insights()

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    result = asyncio.run(
        service.generate_document_insights(
            document_id="doc-1",
            user_id="user-1",
        )
    )

    assert result["document_id"] == "doc-1"
    assert result["filename"] == "paper.pdf"
    assert len(result["insights"]) == 6
    assert len(result["sources"]) == 6


def test_generate_document_insights_rejects_missing_document(
    monkeypatch,
):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: None,
    )

    with pytest.raises(ValueError, match="not found"):
        asyncio.run(
            service.generate_document_insights(
                "missing",
                "user-1",
            )
        )


def test_generate_document_insights_rejects_unprocessed_document(
    monkeypatch,
):
    document = {
        "original_filename": "paper.pdf",
        "processing_status": "processing",
    }

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    with pytest.raises(ValueError, match="finished processing"):
        asyncio.run(
            service.generate_document_insights(
                "doc-1",
                "user-1",
            )
        )


def test_generate_document_insights_rejects_empty_chunks(
    monkeypatch,
):
    document = {
        "original_filename": "paper.pdf",
        "processing_status": "completed",
    }

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: [],
    )

    with pytest.raises(ValueError, match="No readable document content"):
        asyncio.run(
            service.generate_document_insights(
                "doc-1",
                "user-1",
            )
        )


def test_generate_document_insights_rejects_invalid_ids():
    with pytest.raises(ValueError, match="Document ID"):
        asyncio.run(
            service.generate_document_insights("", "user-1")
        )

    with pytest.raises(ValueError, match="User ID"):
        asyncio.run(
            service.generate_document_insights("doc-1", "")
        )


def test_generate_document_insights_does_not_return_invalid_output(
    monkeypatch,
):
    document = {
        "original_filename": "paper.pdf",
        "processing_status": "completed",
    }

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(6),
    )

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        return "Incomplete output."

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    with pytest.raises(RuntimeError, match="incomplete document insights"):
        asyncio.run(
            service.generate_document_insights(
                "doc-1",
                "user-1",
            )
        )