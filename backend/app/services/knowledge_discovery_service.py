import re
import unicodedata
from collections import defaultdict

from app.services.information_extraction_service import (
    extract_information,
)


MIN_DOCUMENTS = 2
MAX_DOCUMENTS = 5

ENTITY_CATEGORIES = {
    "people",
    "organizations",
    "locations",
    "dates_and_events",
}

CONCEPT_CATEGORIES = {
    "technical_concepts",
}

THEME_CATEGORIES = {
    "technical_concepts",
    "key_facts",
}


def _normalize_value(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _validate_document_ids(document_ids: list[str]) -> list[str]:
    if not isinstance(document_ids, list):
        raise ValueError("Document IDs must be provided as a list.")

    normalized_ids = []

    for document_id in document_ids:
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document IDs must be non-empty strings.")

        document_id = document_id.strip()

        if document_id in normalized_ids:
            raise ValueError("Duplicate document IDs are not allowed.")

        normalized_ids.append(document_id)

    if not MIN_DOCUMENTS <= len(normalized_ids) <= MAX_DOCUMENTS:
        raise ValueError(
            f"Select between {MIN_DOCUMENTS} and "
            f"{MAX_DOCUMENTS} documents."
        )

    return normalized_ids


def _aggregate_information(document_results: list[dict]) -> tuple:
    entities = defaultdict(
        lambda: {
            "value": None,
            "category": None,
            "description": "",
            "document_ids": set(),
            "document_names": set(),
            "sources": [],
            "confidence_values": [],
        }
    )

    concepts = defaultdict(
        lambda: {
            "value": None,
            "document_ids": set(),
            "document_names": set(),
            "sources": [],
            "confidence_values": [],
        }
    )

    themes = defaultdict(
        lambda: {
            "value": None,
            "document_ids": set(),
            "document_names": set(),
            "sources": [],
        }
    )

    connections = []

    for result in document_results:
        document_id = result["document_id"]
        document_name = result["document_name"]
        extracted = result["extracted_information"]

        for category, items in extracted.items():
            for item in items:
                value = item["value"]
                normalized = _normalize_value(value)

                if not normalized:
                    continue

                source = {
                    "document_id": document_id,
                    "document_name": document_name,
                    "page_number": item.get("source_page"),
                    "chunk_index": item.get("source_chunk"),
                    "value": value,
                    "description": item.get("description", ""),
                    "confidence": item.get("confidence", 0.0),
                }

                if category in ENTITY_CATEGORIES:
                    entry = entities[(category, normalized)]
                    entry["value"] = entry["value"] or value
                    entry["category"] = item["category"]

                    if not entry["description"]:
                        entry["description"] = item.get("description", "")

                    entry["document_ids"].add(document_id)
                    entry["document_names"].add(document_name)
                    entry["sources"].append(source)
                    entry["confidence_values"].append(
                        item.get("confidence", 0.0)
                    )

                if category in CONCEPT_CATEGORIES:
                    entry = concepts[normalized]
                    entry["value"] = entry["value"] or value
                    entry["document_ids"].add(document_id)
                    entry["document_names"].add(document_name)
                    entry["sources"].append(source)
                    entry["confidence_values"].append(
                        item.get("confidence", 0.0)
                    )

                if category in THEME_CATEGORIES:
                    entry = themes[normalized]
                    entry["value"] = entry["value"] or value
                    entry["document_ids"].add(document_id)
                    entry["document_names"].add(document_name)
                    entry["sources"].append(source)

    for entry in concepts.values():
        if len(entry["document_ids"]) < 2:
            continue

        for document_id in sorted(entry["document_ids"]):
            document_name = next(
                result["document_name"]
                for result in document_results
                if result["document_id"] == document_id
            )

            connections.append({
                "concept": entry["value"],
                "document_id": document_id,
                "document_name": document_name,
                "relationship": "contains_concept",
            })

    def serialize_entries(entries, include_category=False):
        serialized = []

        for entry in entries.values():
            document_ids = sorted(entry["document_ids"])

            item = {
                "value": entry["value"],
                "document_count": len(document_ids),
                "document_ids": document_ids,
                "document_names": sorted(entry["document_names"]),
                "sources": entry["sources"],
            }

            if include_category:
                item["category"] = entry["category"]
                item["description"] = entry["description"]

            if "confidence_values" in entry:
                values = entry["confidence_values"]
                item["average_confidence"] = (
                    round(sum(values) / len(values), 3)
                    if values else 0.0
                )

            serialized.append(item)

        return sorted(
            serialized,
            key=lambda item: (
                -item["document_count"],
                item["value"].casefold(),
            ),
        )

    entity_results = serialize_entries(
        entities,
        include_category=True,
    )

    recurring_concepts = [
        item
        for item in serialize_entries(concepts)
        if item["document_count"] >= 2
    ]

    shared_themes = [
        item
        for item in serialize_entries(themes)
        if item["document_count"] >= 2
    ]

    return (
        entity_results,
        recurring_concepts,
        shared_themes,
        connections,
    )


async def discover_knowledge(
    document_ids: list[str],
    user_id: str,
) -> dict:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("A valid user ID is required.")

    selected_ids = _validate_document_ids(document_ids)
    document_results = []

    for document_id in selected_ids:
        result = await extract_information(
            document_id=document_id,
            user_id=user_id,
        )
        document_results.append(result)

    (
        entities,
        recurring_concepts,
        shared_themes,
        connections,
    ) = _aggregate_information(document_results)

    total_items = sum(
        result["total_items"]
        for result in document_results
    )

    return {
        "documents": [
            {
                "document_id": result["document_id"],
                "document_name": result["document_name"],
                "total_items": result["total_items"],
            }
            for result in document_results
        ],
        "summary": {
            "document_count": len(document_results),
            "total_extracted_items": total_items,
            "entity_count": len(entities),
            "recurring_concept_count": len(recurring_concepts),
            "shared_theme_count": len(shared_themes),
            "connection_count": len(connections),
        },
        "entities": entities,
        "recurring_concepts": recurring_concepts,
        "shared_themes": shared_themes,
        "connections": connections,
    }
