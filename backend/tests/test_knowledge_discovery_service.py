import asyncio

import pytest

from app.services.knowledge_discovery_service import (
    _aggregate_information,
    _normalize_value,
    _validate_document_ids,
    discover_knowledge,
)


def make_result(document_id, document_name, concepts, people=None):
    extracted = {
        "people": [],
        "organizations": [],
        "locations": [],
        "dates_and_events": [],
        "technical_concepts": [],
        "key_facts": [],
        "numerical_values": [],
    }

    for value in concepts:
        extracted["technical_concepts"].append({
            "value": value,
            "category": "technical_concept",
            "description": "Technical concept",
            "source_page": 1,
            "source_chunk": 0,
            "confidence": 0.9,
        })

    for value in people or []:
        extracted["people"].append({
            "value": value,
            "category": "person",
            "description": "Named person",
            "source_page": 2,
            "source_chunk": 1,
            "confidence": 0.8,
        })

    return {
        "document_id": document_id,
        "document_name": document_name,
        "total_items": sum(len(items) for items in extracted.values()),
        "extracted_information": extracted,
    }


def test_normalize_value_ignores_case_and_punctuation():
    assert _normalize_value("  Neural-Networks! ") == "neural networks"


def test_validate_document_ids_accepts_two_to_five_documents():
    assert _validate_document_ids(["doc-1", "doc-2"]) == [
        "doc-1",
        "doc-2",
    ]

    assert len(
        _validate_document_ids([
            "doc-1",
            "doc-2",
            "doc-3",
            "doc-4",
            "doc-5",
        ])
    ) == 5


@pytest.mark.parametrize(
    "document_ids",
    [
        [],
        ["doc-1"],
        ["doc-1", "doc-2", "doc-3", "doc-4", "doc-5", "doc-6"],
    ],
)
def test_validate_document_ids_rejects_invalid_count(document_ids):
    with pytest.raises(ValueError):
        _validate_document_ids(document_ids)


def test_validate_document_ids_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="Duplicate"):
        _validate_document_ids(["doc-1", "doc-1"])


def test_validate_document_ids_rejects_blank_ids():
    with pytest.raises(ValueError, match="non-empty"):
        _validate_document_ids(["doc-1", "   "])


def test_aggregation_detects_recurring_concepts_across_documents():
    results = [
        make_result("doc-1", "Paper A.pdf", ["Neural Networks"]),
        make_result("doc-2", "Paper B.pdf", ["neural networks"]),
    ]

    entities, concepts, themes, connections = _aggregate_information(results)

    assert len(concepts) == 1
    assert concepts[0]["document_count"] == 2
    assert len(connections) == 2


def test_repeated_concept_in_one_document_is_not_recurring():
    results = [
        make_result(
            "doc-1",
            "Paper A.pdf",
            ["Neural Networks", "Neural Networks"],
        ),
        make_result("doc-2", "Paper B.pdf", ["Machine Learning"]),
    ]

    _, concepts, _, connections = _aggregate_information(results)

    assert concepts == []
    assert connections == []


def test_aggregation_preserves_source_references():
    results = [
        make_result("doc-1", "Paper A.pdf", ["RAG"]),
        make_result("doc-2", "Paper B.pdf", ["RAG"]),
    ]

    _, concepts, _, _ = _aggregate_information(results)

    assert concepts[0]["sources"][0]["document_name"] == "Paper A.pdf"
    assert concepts[0]["sources"][0]["page_number"] == 1
    assert concepts[0]["sources"][0]["chunk_index"] == 0


def test_entities_are_aggregated_across_documents():
    results = [
        make_result("doc-1", "Paper A.pdf", [], ["Alice Smith"]),
        make_result("doc-2", "Paper B.pdf", [], ["Alice Smith"]),
    ]

    entities, _, _, _ = _aggregate_information(results)

    assert len(entities) == 1
    assert entities[0]["value"] == "Alice Smith"
    assert entities[0]["document_count"] == 2


def test_shared_themes_are_detected_from_key_facts():
    first = make_result("doc-1", "Paper A.pdf", [])
    second = make_result("doc-2", "Paper B.pdf", [])

    first["extracted_information"]["key_facts"] = [{
        "value": "Retrieval improves answer grounding",
        "category": "key_fact",
        "description": "Research finding",
        "source_page": 1,
        "source_chunk": 0,
        "confidence": 0.9,
    }]

    second["extracted_information"]["key_facts"] = [{
        "value": "Retrieval improves answer grounding",
        "category": "key_fact",
        "description": "Research finding",
        "source_page": 3,
        "source_chunk": 2,
        "confidence": 0.8,
    }]

    _, _, themes, _ = _aggregate_information([first, second])

    assert len(themes) == 1
    assert themes[0]["document_count"] == 2


def test_discover_knowledge_calls_existing_extractor(monkeypatch):
    async def mock_extract_information(document_id, user_id):
        return make_result(
            document_id,
            f"{document_id}.pdf",
            ["RAG"],
        )

    monkeypatch.setattr(
        "app.services.knowledge_discovery_service.extract_information",
        mock_extract_information,
    )

    result = asyncio.run(
        discover_knowledge(
            document_ids=["doc-1", "doc-2"],
            user_id="test-user",
        )
    )

    assert result["summary"]["document_count"] == 2
    assert result["summary"]["recurring_concept_count"] == 1
    assert len(result["connections"]) == 2


def test_discover_knowledge_rejects_missing_user():
    with pytest.raises(ValueError, match="user ID"):
        asyncio.run(
            discover_knowledge(
                document_ids=["doc-1", "doc-2"],
                user_id="",
            )
        )


def test_discover_knowledge_does_not_call_extractor_for_invalid_ids(
    monkeypatch,
):
    async def mock_extract_information(document_id, user_id):
        raise AssertionError("Extractor should not be called.")

    monkeypatch.setattr(
        "app.services.knowledge_discovery_service.extract_information",
        mock_extract_information,
    )

    with pytest.raises(ValueError):
        asyncio.run(
            discover_knowledge(
                document_ids=["doc-1", "doc-1"],
                user_id="test-user",
            )
        )
