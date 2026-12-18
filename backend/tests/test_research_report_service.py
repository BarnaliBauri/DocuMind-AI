import asyncio
import re

import pytest

from app.services import research_report_service as service


def make_document(document_id, filename="paper.pdf"):
    return {
        "id": document_id,
        "original_filename": filename,
        "processing_status": "completed",
    }


def make_search_result(
    document_id,
    text="Relevant research evidence.",
    chunk_index=0,
    page_number=1,
):
    return {
        "document_id": document_id,
        "document_name": f"{document_id}.pdf",
        "chunk_index": chunk_index,
        "page_number": page_number,
        "text": text,
        "similarity_score": 0.85,
    }


def complete_report():
    return """
# Research Report

## 1. Executive Summary
Evidence-based summary [S1] and [S2].

## 2. Research Objectives
Documented objectives are unavailable.

## 3. Key Findings
The first document discusses its findings [S1].

## 4. Important Concepts
The supplied evidence describes relevant concepts [S2].

## 5. Methodology and Technical Analysis
The documented methodology is not available.

## 6. Comparative Analysis
The documents contain their own separate subjects.

## 7. Evidence, Contradictions, and Research Gaps
Further evidence is needed.

## 8. Conclusion
The conclusions are limited to the supplied evidence.

## 9. Recommendations
No additional recommendations can be established.
"""


def make_valid_section(heading):
    if heading == "Recommendations":
        return (
            "Based on the available evidence, review the documented "
            "findings and investigate the remaining research gaps."
        )

    return (
        f"The available evidence supports the following "
        f"observations about {heading.lower()} [S1]."
    )


def extract_requested_heading(prompt):
    match = re.search(
        r"Generate ONLY the following report section:\s*(.*?)\s*"
        r"REPORT TYPE:",
        prompt,
        re.DOTALL,
    )

    assert match is not None
    return match.group(1).strip()


def test_build_research_report_prompt_includes_sources():
    documents = [
        {
            "document_id": "doc-1",
            "filename": "paper.pdf",
            "sources": [
                {
                    "source_id": "S1",
                    "page_number": 2,
                    "chunk_index": 4,
                    "text": "Important research finding.",
                }
            ],
        }
    ]

    prompt = service.build_research_report_prompt(
        documents,
        "technical",
    )

    assert "[S1]" in prompt
    assert "Important research finding." in prompt
    assert "paper.pdf" in prompt
    assert "PAGE: 2" in prompt


def test_document_analysis_prompt_contains_only_its_evidence():
    document = {
        "document_id": "doc-1",
        "filename": "paper-one.pdf",
        "profile": "python programming",
        "sources": [
            {
                "source_id": "S1",
                "page_number": 2,
                "chunk_index": 4,
                "text": "Python programming evidence.",
            }
        ],
    }

    prompt = service.build_document_analysis_prompt(document)

    assert "paper-one.pdf" in prompt
    assert "Python programming evidence." in prompt
    assert "[S1]" in prompt
    assert "S2" not in prompt


def test_build_synthesis_prompt_uses_isolated_analyses():
    documents = [
        {
            "document_id": "doc-1",
            "filename": "paper-one.pdf",
            "analysis": "Python findings supported by [S1].",
            "sources": [
                {
                    "source_id": "S1",
                    "filename": "paper-one.pdf",
                    "page_number": 2,
                    "chunk_index": 4,
                }
            ],
        },
        {
            "document_id": "doc-2",
            "filename": "paper-two.pdf",
            "analysis": "Java findings supported by [S2].",
            "sources": [
                {
                    "source_id": "S2",
                    "filename": "paper-two.pdf",
                    "page_number": 3,
                    "chunk_index": 5,
                }
            ],
        },
    ]

    prompt = service.build_synthesis_prompt(
        documents,
        "comparative",
    )

    assert "Python findings" in prompt
    assert "Java findings" in prompt
    assert "paper-one.pdf" in prompt
    assert "paper-two.pdf" in prompt
    assert "CITATION OWNERSHIP" in prompt


def test_validate_report_citations_removes_invalid_ids():
    sources = [
        {"source_id": "S1"},
        {"source_id": "S2"},
    ]

    report = "Finding [S1]. Unsupported claim [S99]."

    result = service.validate_report_citations(
        report,
        sources,
    )

    assert "[S1]" in result
    assert "[S99]" not in result
    assert "[Unverified citation removed]" in result


def test_validate_document_analysis_rejects_other_document_sources():
    sources = [
        {"source_id": "S1"},
    ]

    analysis = "Finding [S1]. Incorrect source [S2]."

    result = service.validate_document_analysis(
        analysis,
        sources,
    )

    assert "[S1]" in result
    assert "[S2]" not in result


def test_validate_document_citation_ownership_rejects_foreign_source():
    sources = [
        {"source_id": "S1"},
    ]

    with pytest.raises(RuntimeError, match="another document"):
        service.validate_document_citation_ownership(
            "Finding supported by [S2].",
            sources,
        )


def test_validate_report_structure_rejects_incomplete_report():
    with pytest.raises(
        RuntimeError,
        match="incomplete research report",
    ):
        service.validate_report_structure(
            "# Research Report\n\n## Executive Summary\nSome text."
        )


def test_validate_report_structure_accepts_complete_report():
    service.validate_report_structure(complete_report())


def test_build_source_index_contains_evidence_references():
    sources = [
        {
            "source_id": "S1",
            "filename": "paper.pdf",
            "page_number": 3,
            "chunk_index": 5,
        }
    ]

    result = service.build_source_index(sources)

    assert "Source Reference Index" in result
    assert "[S1]" in result
    assert "paper.pdf" in result
    assert "Page: 3" in result
    assert "Chunk: 5" in result


def test_build_section_prompt_contains_only_requested_section():
    document = {
        "document_id": "doc-1",
        "filename": "paper.pdf",
        "analysis": "Document findings [S1].",
        "sources": [],
    }

    sources = [
        {
            "source_id": "S1",
            "filename": "paper.pdf",
            "page_number": 2,
            "chunk_index": 1,
        }
    ]

    prompt = service.build_section_prompt(
        heading="Key Findings",
        documents=[document],
        sources=sources,
        report_type="comprehensive",
    )

    assert "Key Findings" in prompt
    assert "Document findings [S1]." in prompt
    assert "[S1]" in prompt
    assert "Generate ONLY" in prompt
    assert "Executive Summary" not in prompt


def test_generate_validated_section_retries_invalid_output(monkeypatch):
    calls = []

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        calls.append(prompt)

        if len(calls) == 1:
            return "Too short."

        return make_valid_section("Key Findings")

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    document = {
        "document_id": "doc-1",
        "filename": "paper.pdf",
        "analysis": "Research findings [S1].",
        "sources": [],
    }

    sources = [
        {
            "source_id": "S1",
            "filename": "paper.pdf",
            "page_number": 1,
            "chunk_index": 0,
        }
    ]

    result = asyncio.run(
        service._generate_validated_section(
            heading="Key Findings",
            documents=[document],
            sources=sources,
            report_type="comprehensive",
        )
    )

    assert len(calls) == 2
    assert result == make_valid_section("Key Findings")
    assert "PREVIOUS INVALID OUTPUT" in calls[1]
    assert "VALIDATION FAILURE" in calls[1]


def test_generate_validated_section_fails_after_retry(monkeypatch):
    calls = []

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        calls.append(prompt)
        return "Too short."

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    with pytest.raises(
        RuntimeError,
        match="failed validation",
    ):
        asyncio.run(
            service._generate_validated_section(
                heading="Key Findings",
                documents=[
                    {
                        "document_id": "doc-1",
                        "filename": "paper.pdf",
                        "analysis": "Findings [S1].",
                    }
                ],
                sources=[
                    {
                        "source_id": "S1",
                        "filename": "paper.pdf",
                        "page_number": 1,
                        "chunk_index": 0,
                    }
                ],
                report_type="comprehensive",
            )
        )

    assert len(calls) == 2


def test_generate_research_report_analyzes_documents_and_sections_independently(
    monkeypatch,
):
    document_ids = ["doc-1", "doc-2"]

    documents = {
        "doc-1": make_document("doc-1", "paper-one.pdf"),
        "doc-2": make_document("doc-2", "paper-two.pdf"),
    }

    search_calls = []
    generation_calls = []

    search_results = {
        "doc-1": [
            make_search_result(
                "doc-1",
                "Finding from the first research paper.",
                2,
                3,
            )
        ],
        "doc-2": [
            make_search_result(
                "doc-2",
                "Finding from the second research paper.",
                4,
                6,
            )
        ],
    }

    saved = {}

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: documents.get(document_id),
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: [
            {"text": f"Sample content about {document_id} programming"}
        ],
    )

    def fake_semantic_search(**kwargs):
        search_calls.append(kwargs)
        return search_results[kwargs["document_id"]]

    monkeypatch.setattr(
        service,
        "semantic_search",
        fake_semantic_search,
    )

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        generation_calls.append({
            "prompt": prompt,
            "num_predict": num_predict,
            "num_ctx": num_ctx,
        })

        if "Analyze ONE document only." in prompt:
            if "paper-one.pdf" in prompt:
                return (
                    "### Document Overview\n"
                    "First document findings [S1]."
                )

            return (
                "### Document Overview\n"
                "Second document findings [S2]."
            )

        heading = extract_requested_heading(prompt)

        assert num_predict == service.SECTION_TOKENS
        assert num_ctx == service.REPORT_CONTEXT_TOKENS

        return make_valid_section(heading)

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    def fake_save_research_report(**kwargs):
        saved.update(kwargs)
        return kwargs

    monkeypatch.setattr(
        service,
        "save_research_report",
        fake_save_research_report,
    )

    result = asyncio.run(
        service.generate_research_report(
            document_ids=document_ids,
            user_id="user-1",
            report_type="comparative",
        )
    )

    assert len(search_calls) == 2

    assert {
        call["document_id"] for call in search_calls
    } == {"doc-1", "doc-2"}

    assert all(
        call["user_id"] == "user-1"
        for call in search_calls
    )

    # Two isolated document analyses plus nine report sections.
    assert len(generation_calls) == (
        2 + len(service.REQUIRED_REPORT_HEADINGS)
    )

    assert generation_calls[0]["num_predict"] == (
        service.DOCUMENT_ANALYSIS_TOKENS
    )

    assert generation_calls[1]["num_predict"] == (
        service.DOCUMENT_ANALYSIS_TOKENS
    )

    section_calls = generation_calls[2:]

    assert all(
        call["num_predict"] == service.SECTION_TOKENS
        for call in section_calls
    )

    assert all(
        "First document findings [S1]" in call["prompt"]
        and "Second document findings [S2]" in call["prompt"]
        for call in section_calls
    )

    assert result == saved
    assert saved["user_id"] == "user-1"
    assert saved["document_ids"] == document_ids
    assert saved["report_type"] == "comparative"

    for index, heading in enumerate(
        service.REQUIRED_REPORT_HEADINGS,
        start=1,
    ):
        assert f"## {index}. {heading}" in saved["content"]

    assert "[S1]" in saved["content"]
    assert "[S2]" in saved["content"]

    assert "Source Reference Index" in saved["content"]
    assert "paper-one.pdf" in saved["content"]
    assert "paper-two.pdf" in saved["content"]


def test_generate_research_report_rejects_missing_document(
    monkeypatch,
):
    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: None,
    )

    with pytest.raises(ValueError, match="not found"):
        asyncio.run(
            service.generate_research_report(
                ["missing-doc"],
                "user-1",
            )
        )


def test_generate_research_report_rejects_unprocessed_document(
    monkeypatch,
):
    document = make_document("doc-1")
    document["processing_status"] = "processing"

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    with pytest.raises(ValueError, match="finished processing"):
        asyncio.run(
            service.generate_research_report(
                ["doc-1"],
                "user-1",
            )
        )


def test_generate_research_report_rejects_missing_relevant_evidence(
    monkeypatch,
):
    document = make_document("doc-1", "unrelated.pdf")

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

    monkeypatch.setattr(
        service,
        "semantic_search",
        lambda **kwargs: [],
    )

    def unexpected_generation(*args, **kwargs):
        pytest.fail(
            "AI generation should not run without relevant evidence."
        )

    monkeypatch.setattr(
        service,
        "generate_response",
        unexpected_generation,
    )

    monkeypatch.setattr(
        service,
        "save_research_report",
        lambda **kwargs: pytest.fail(
            "A report should not be saved without relevant evidence."
        ),
    )

    with pytest.raises(
        ValueError,
        match="No sufficiently relevant evidence.*unrelated.pdf",
    ):
        asyncio.run(
            service.generate_research_report(
                ["doc-1"],
                "user-1",
            )
        )


def test_generate_research_report_does_not_save_incomplete_output(
    monkeypatch,
):
    document = make_document("doc-1", "paper.pdf")

    monkeypatch.setattr(
        service,
        "get_document_by_id",
        lambda document_id, user_id: document,
    )

    monkeypatch.setattr(
        service,
        "get_chunks_by_document",
        lambda document_id: [
            {"text": "Python programming and software development"}
        ],
    )

    monkeypatch.setattr(
        service,
        "semantic_search",
        lambda **kwargs: [
            make_search_result(
                "doc-1",
                "Python programming evidence.",
            )
        ],
    )

    async def fake_generate_response(
        prompt,
        num_predict,
        num_ctx=None,
    ):
        if "Analyze ONE document only." in prompt:
            return "Document analysis [S1]."

        return "Incomplete output."

    monkeypatch.setattr(
        service,
        "generate_response",
        fake_generate_response,
    )

    monkeypatch.setattr(
        service,
        "save_research_report",
        lambda **kwargs: pytest.fail(
            "An incomplete report must not be saved."
        ),
    )

    with pytest.raises(
        RuntimeError,
        match="failed validation",
    ):
        asyncio.run(
            service.generate_research_report(
                ["doc-1"],
                "user-1",
            )
        )
