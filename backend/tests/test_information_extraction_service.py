
import pytest

from unittest.mock import AsyncMock, patch

from app.services import information_extraction_service as service


def make_document():
    return {
        "id": "doc-1",
        "original_filename": "research.pdf",
        "processing_status": "completed"
    }


def make_chunk(index, text, page=None):
    return {
        "document_id": "doc-1",
        "chunk_index": index,
        "page_number": page or index + 1,
        "text": text
    }


def test_select_chunks_returns_all_chunks_in_order():
    chunks = [
        make_chunk(2, "Third passage."),
        make_chunk(0, "First passage."),
        make_chunk(1, "Second passage.")
    ]

    selected = service._select_chunks(chunks)

    assert [chunk["chunk_index"] for chunk in selected] == [0, 1, 2]


def test_chunk_batches_cover_every_chunk():
    chunks = [
        make_chunk(index, f"Passage {index}.")
        for index in range(11)
    ]

    batches = list(service._chunk_batches(chunks))

    assert [len(batch) for batch in batches] == [4, 4, 3]

    processed_indices = [
        chunk["chunk_index"]
        for batch in batches
        for chunk in batch
    ]

    assert processed_indices == list(range(11))


def test_extract_json_parses_markdown_wrapped_response():
    response = """```json
    {"people": [], "organizations": []}
    ```"""

    result = service._extract_json(response)

    assert result == {
        "people": [],
        "organizations": []
    }


def test_extract_json_rejects_invalid_response():
    with pytest.raises(ValueError):
        service._extract_json("not valid JSON")


def test_validate_categories_defaults_to_all():
    assert service._validate_categories([]) == service.CATEGORY_ORDER


def test_validate_categories_removes_duplicates():
    result = service._validate_categories([
        "people",
        "people",
        "technical_concepts"
    ])

    assert result == ["people", "technical_concepts"]


def test_validate_categories_rejects_unknown_category():
    with pytest.raises(ValueError, match="Unsupported"):
        service._validate_categories(["unknown"])


def test_source_matching_finds_exact_source():
    chunks = [
        make_chunk(0, "The system uses Python and FastAPI.")
    ]

    source = service._match_source("FastAPI", chunks)

    assert source is not None
    assert source["chunk_index"] == 0


def test_source_matching_rejects_unsupported_value():
    chunks = [
        make_chunk(0, "The system uses Python.")
    ]

    assert service._match_source("JavaScript", chunks) is None


def test_validation_attaches_source_and_deduplicates():
    chunks = [
        make_chunk(0, "The system uses Python and FastAPI.", page=3),
        make_chunk(1, "Python is also used for processing.", page=4)
    ]

    seen = set()

    first = service._validate_extracted_information(
        data={
            "technical_concepts": [
                {
                    "value": "Python",
                    "description": "Programming language.",
                    "confidence": 0.9
                },
                {
                    "value": "FastAPI",
                    "description": "Web framework.",
                    "confidence": 0.8
                }
            ]
        },
        categories=["technical_concepts"],
        chunks=chunks,
        seen_items=seen
    )

    second = service._validate_extracted_information(
        data={
            "technical_concepts": [
                {
                    "value": "Python",
                    "description": "Duplicate value.",
                    "confidence": 0.7
                },
                {
                    "value": "Unsupported",
                    "description": "Not in source.",
                    "confidence": 0.9
                }
            ]
        },
        categories=["technical_concepts"],
        chunks=chunks,
        seen_items=seen
    )

    assert len(first["technical_concepts"]) == 2
    assert second["technical_concepts"] == []

    python_item = first["technical_concepts"][0]

    assert python_item["source_page"] == 3
    assert python_item["source_chunk"] == 0
    assert python_item["category"] == "technical_concept"


def test_validation_limits_items_per_category():
    chunks = [
        make_chunk(
            0,
            "Python Java JavaScript FastAPI Django Flask "
            "React Angular Vue PostgreSQL SQLite."
        )
    ]

    items = [
        {"value": value, "description": "", "confidence": 0.8}
        for value in [
            "Python",
            "Java",
            "JavaScript",
            "FastAPI",
            "Django",
            "Flask",
            "React",
            "Angular",
            "Vue",
            "PostgreSQL"
        ]
    ]

    result = service._validate_extracted_information(
        data={"technical_concepts": items},
        categories=["technical_concepts"],
        chunks=chunks
    )

    assert len(result["technical_concepts"]) == (
        service.MAX_ITEMS_PER_CATEGORY
    )


@pytest.mark.anyio
async def test_extract_information_processes_all_document_chunks():
    chunks = [
        make_chunk(
            index,
            f"Document passage {index} includes Python."
        )
        for index in range(9)
    ]

    calls = []

    async def fake_extract_batch(categories, document_content):
        calls.append(document_content)

        return {
            category: []
            for category in categories
        }

    with (
        patch(
            "app.services.information_extraction_service.get_document_by_id",
            return_value=make_document()
        ),
        patch(
            "app.services.information_extraction_service.get_chunks_by_document",
            return_value=chunks
        ),
        patch(
            "app.services.information_extraction_service._extract_category_batch",
            new_callable=AsyncMock,
            side_effect=fake_extract_batch
        )
    ):
        result = await service.extract_information(
            document_id="doc-1",
            user_id="user-1",
            categories=["technical_concepts"]
        )

    assert len(calls) == 3

    combined_content = "\n".join(calls)

    for index in range(9):
        assert f"Document passage {index}" in combined_content

    assert result["document_id"] == "doc-1"
    assert result["document_name"] == "research.pdf"
    assert result["total_items"] == 0
    assert result["extracted_information"] == {
        "technical_concepts": []
    }


@pytest.mark.anyio
async def test_extract_information_preserves_existing_response_contract():
    chunks = [
        make_chunk(0, "Python is used in this document.")
    ]

    async def fake_extract_batch(categories, document_content):
        return {
            "technical_concepts": [
                {
                    "value": "Python",
                    "description": "Programming language.",
                    "confidence": 0.9
                }
            ]
        }

    with (
        patch(
            "app.services.information_extraction_service.get_document_by_id",
            return_value=make_document()
        ),
        patch(
            "app.services.information_extraction_service.get_chunks_by_document",
            return_value=chunks
        ),
        patch(
            "app.services.information_extraction_service._extract_category_batch",
            new_callable=AsyncMock,
            side_effect=fake_extract_batch
        )
    ):
        result = await service.extract_information(
            document_id="doc-1",
            user_id="user-1",
            categories=["technical_concepts"]
        )

    assert set(result.keys()) == {
        "document_id",
        "document_name",
        "total_items",
        "extracted_information"
    }

    assert result["total_items"] == 1

    item = result["extracted_information"]["technical_concepts"][0]

    assert item["value"] == "Python"
    assert item["source_page"] == 1
    assert item["source_chunk"] == 0
    assert item["category"] == "technical_concept"


@pytest.mark.anyio
async def test_extract_information_rejects_unavailable_document():
    with patch(
        "app.services.information_extraction_service.get_document_by_id",
        return_value=None
    ):
        with pytest.raises(ValueError, match="Document not found"):
            await service.extract_information("doc-1", "user-1")


@pytest.mark.anyio
async def test_extract_information_rejects_unprocessed_document():
    document = {
        **make_document(),
        "processing_status": "processing"
    }

    with patch(
        "app.services.information_extraction_service.get_document_by_id",
        return_value=document
    ):
        with pytest.raises(ValueError, match="finished processing"):
            await service.extract_information("doc-1", "user-1")


@pytest.mark.anyio
async def test_extract_information_rejects_empty_chunks():
    with (
        patch(
            "app.services.information_extraction_service.get_document_by_id",
            return_value=make_document()
        ),
        patch(
            "app.services.information_extraction_service.get_chunks_by_document",
            return_value=[]
        )
    ):
        with pytest.raises(ValueError, match="No extracted content"):
            await service.extract_information("doc-1", "user-1")

@pytest.mark.anyio
async def test_extract_information_enforces_global_category_limit():
    first_values = [
        "Python", "FastAPI", "Django", "Flask",
        "Pandas", "NumPy", "React", "Angular"
    ]

    second_values = [
        "Java", "Kotlin", "Swift", "Rust",
        "Go", "Ruby", "Vue", "Svelte"
    ]

    chunks = [
        make_chunk(index, "Technologies: " + " ".join(first_values))
        for index in range(4)
    ] + [
        make_chunk(index + 4, "Technologies: " + " ".join(second_values))
        for index in range(4)
    ]

    call_count = 0

    async def fake_extract_batch(categories, document_content):
        nonlocal call_count
        call_count += 1
        values = first_values if call_count == 1 else second_values

        return {
            "technical_concepts": [
                {
                    "value": value,
                    "description": "Source-supported technology.",
                    "confidence": 0.9
                }
                for value in values
            ]
        }

    with (
        patch(
            "app.services.information_extraction_service.get_document_by_id",
            return_value=make_document()
        ),
        patch(
            "app.services.information_extraction_service.get_chunks_by_document",
            return_value=chunks
        ),
        patch(
            "app.services.information_extraction_service._extract_category_batch",
            new_callable=AsyncMock,
            side_effect=fake_extract_batch
        )
    ):
        result = await service.extract_information(
            document_id="doc-1",
            user_id="user-1",
            categories=["technical_concepts"]
        )

    assert call_count == 2
    assert len(
        result["extracted_information"]["technical_concepts"]
    ) == service.MAX_ITEMS_PER_CATEGORY
    assert result["total_items"] == service.MAX_ITEMS_PER_CATEGORY
