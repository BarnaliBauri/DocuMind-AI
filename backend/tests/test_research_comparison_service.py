
import asyncio

import pytest

from app.services import research_comparison_service as service


def make_document(document_id, filename):
    return {
        "id": document_id,
        "original_filename": filename,
        "processing_status": "completed",
        "total_pages": 10,
    }


def make_chunks(document_id, count=10):
    return [
        {
            "document_id": document_id,
            "chunk_index": index,
            "page_number": index + 1,
            "text": f"Research content for {document_id}, chunk {index}.",
        }
        for index in range(count)
    ]


def valid_comparison(source_id="[D1-S1]"):
    sections = [
        "# Research Comparison",
        "## 1. Overview\nBoth documents discuss research.",
        "## 2. Topic and Concept Comparison\nAI concepts are discussed.",
        "## 3. Methodology Comparison\nMethodology details are limited.",
        "## 4. Findings and Conclusions\nFindings are described.",
        "## 5. Similarities and Differences\nSome similarities exist.",
        "## 6. Contradictions and Research Gaps\nNo confirmed contradiction.",
        f"## 7. Evidence-Based Conclusion\nEvidence supports this analysis {source_id}.",
    ]
    return "\n\n".join(sections)


def test_requires_two_to_five_documents():
    with pytest.raises(ValueError, match="between two and five"):
        asyncio.run(
            service.compare_research_documents(["doc-1"], "user-1")
        )


def test_rejects_more_than_five_documents():
    with pytest.raises(ValueError, match="between two and five"):
        asyncio.run(
            service.compare_research_documents(
                [f"doc-{i}" for i in range(6)],
                "user-1",
            )
        )


def test_rejects_duplicate_document_ids():
    with pytest.raises(ValueError, match="different documents"):
        asyncio.run(
            service.compare_research_documents(
                ["doc-1", "doc-1"],
                "user-1",
            )
        )


def test_representative_chunk_selection():
    chunks = make_chunks("doc-1", 20)

    selected = service.select_representative_chunks(chunks)

    assert len(selected) == 3
    assert selected[0]["chunk_index"] == 0
    assert selected[-1]["chunk_index"] == 19


def test_representative_chunk_selection_rejects_invalid_limit():
    with pytest.raises(ValueError, match="positive"):
        service.select_representative_chunks(
            make_chunks("doc-1"),
            max_chunks=0,
        )


def test_build_sources_include_document_page_and_chunk():
    documents = [
        {
            "metadata": make_document("doc-1", "paper-one.pdf"),
            "chunks": make_chunks("doc-1", 5),
        },
        {
            "metadata": make_document("doc-2", "paper-two.pdf"),
            "chunks": make_chunks("doc-2", 5),
        },
    ]

    sources = service.build_comparison_sources(documents)

    assert len(sources) == 6
    assert sources[0]["source_id"] == "D1-S1"
    assert sources[0]["document_name"] == "paper-one.pdf"
    assert sources[0]["page_number"] == 1
    assert sources[0]["chunk_index"] == 0
    assert sources[3]["source_id"] == "D2-S1"


def test_prompt_contains_research_question_and_evidence():
    documents = [
        {
            "metadata": make_document("doc-1", "paper-one.pdf"),
            "chunks": make_chunks("doc-1", 2),
        },
        {
            "metadata": make_document("doc-2", "paper-two.pdf"),
            "chunks": make_chunks("doc-2", 2),
        },
    ]

    sources = service.build_comparison_sources(documents)

    prompt = service.build_research_comparison_prompt(
        documents,
        sources,
        "Compare the research methodologies.",
    )

    assert "Compare the research methodologies." in prompt
    assert "paper-one.pdf" in prompt
    assert "paper-two.pdf" in prompt
    assert "[D1-S1]" in prompt
    assert "Methodology Comparison" in prompt


def test_validation_accepts_complete_comparison():
    sources = [{"source_id": "D1-S1"}]

    result = service.validate_research_comparison(
        valid_comparison(),
        sources,
    )

    assert "Evidence-Based Conclusion" in result


def test_validation_rejects_missing_section():
    content = valid_comparison().replace(
        "## 3. Methodology Comparison\nMethodology details are limited.",
        "",
    )

    with pytest.raises(ValueError, match="missing required sections"):
        service.validate_research_comparison(
            content,
            [{"source_id": "D1-S1"}],
        )


def test_validation_rejects_unknown_citation():
    with pytest.raises(ValueError, match="unverified citations"):
        service.validate_research_comparison(
            valid_comparison("[D9-S9]"),
            [{"source_id": "D1-S1"}],
        )


def test_validation_rejects_missing_citations():
    with pytest.raises(ValueError, match="no evidence citations"):
        service.validate_research_comparison(
            valid_comparison().replace("[D1-S1]", ""),
            [{"source_id": "D1-S1"}],
        )


def test_comparison_generates_result_for_two_documents(monkeypatch):
    async def fake_generate_response(prompt, num_predict, num_ctx):
        assert "DOCUMENTS:" in prompt
        assert num_predict == 900
        assert num_ctx == 4096
        return valid_comparison()

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf",
        ),
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(document_id),
    )

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    result = asyncio.run(
        service.compare_research_documents(
            ["doc-1", "doc-2"],
            "user-1",
        )
    )

    assert len(result["documents"]) == 2
    assert result["analyzed_chunks"] == 6
    assert len(result["sources"]) == 6
    assert "[D1-S1]" in result["comparison"]


def test_comparison_supports_five_documents(monkeypatch):
    async def fake_generate_response(prompt, num_predict, num_ctx):
        assert "doc-5.pdf" in prompt
        return valid_comparison()

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf",
        ),
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: make_chunks(document_id),
    )

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    result = asyncio.run(
        service.compare_research_documents(
            [f"doc-{i}" for i in range(1, 6)],
            "user-1",
        )
    )

    assert len(result["documents"]) == 5
    assert result["analyzed_chunks"] == 15


def test_comparison_rejects_unavailable_document(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: None,
    )

    with pytest.raises(ValueError, match="unavailable"):
        asyncio.run(
            service.compare_research_documents(
                ["doc-1", "doc-2"],
                "user-1",
            )
        )


def test_comparison_rejects_unprocessed_document(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: {
            **make_document(document_id, "paper.pdf"),
            "processing_status": "processing",
        },
    )

    with pytest.raises(ValueError, match="finished processing"):
        asyncio.run(
            service.compare_research_documents(
                ["doc-1", "doc-2"],
                "user-1",
            )
        )


def test_comparison_rejects_documents_without_chunks(monkeypatch):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: make_document(
            document_id,
            f"{document_id}.pdf",
        ),
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: [],
    )

    with pytest.raises(ValueError, match="No extracted content"):
        asyncio.run(
            service.compare_research_documents(
                ["doc-1", "doc-2"],
                "user-1",
            )
        )


def test_comparison_rejects_long_research_question():
    with pytest.raises(ValueError, match="500 characters"):
        asyncio.run(
            service.compare_research_documents(
                ["doc-1", "doc-2"],
                "user-1",
                "x" * 501,
            )
        )