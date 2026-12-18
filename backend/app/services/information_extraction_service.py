
import json
import re
import unicodedata

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


# CPU-friendly full-document extraction settings.
CHUNKS_PER_BATCH = 4
MAX_CHARS_PER_CHUNK = 1200
MAX_RESPONSE_TOKENS = 600
MAX_ITEMS_PER_CATEGORY = 8
CATEGORY_BATCH_SIZE = 2

CATEGORY_ORDER = [
    "people",
    "organizations",
    "locations",
    "dates_and_events",
    "technical_concepts",
    "key_facts",
    "numerical_values",
]

ALLOWED_CATEGORIES = set(CATEGORY_ORDER)

CATEGORY_ITEM_TYPES = {
    "people": "person",
    "organizations": "organization",
    "locations": "location",
    "dates_and_events": "date_or_event",
    "technical_concepts": "technical_concept",
    "key_facts": "key_fact",
    "numerical_values": "numerical_value",
}

CATEGORY_INSTRUCTIONS = {
    "people": (
        "Only actual human names explicitly mentioned in the text, "
        "such as authors, researchers, developers and individuals. "
        "Never include unnamed roles, concepts or organizations."
    ),
    "organizations": (
        "Only explicitly named companies, universities, government "
        "bodies or institutions. Never classify technologies, "
        "software products or programming concepts as organizations "
        "unless the text explicitly identifies them as an organization."
    ),
    "locations": (
        "Only geographical places such as countries, states, cities, "
        "towns, addresses or physical geographical regions. "
        "Never include programming concepts, technologies, methods, "
        "organizations or people."
    ),
    "dates_and_events": (
        "Only explicitly stated dates, years, milestones or "
        "real-world events. Never include technical concepts."
    ),
    "technical_concepts": (
        "Include programming concepts, software technologies, "
        "algorithms, methods, frameworks, libraries, protocols, "
        "technical terminology and software engineering concepts. "
        "Preserve the terminology used in the source."
    ),
    "key_facts": (
        "Only meaningful complete statements, definitions, findings "
        "or factual claims explicitly stated in the document. "
        "Do not return isolated words or unsupported interpretations."
    ),
    "numerical_values": (
        "Only actual numbers, percentages, statistics, measurements, "
        "quantities or numerical results explicitly stated in the text. "
        "Preserve their units and context."
    ),
}


def _select_chunks(chunks: list[dict]) -> list[dict]:
    """Return all chunks in document order."""

    return sorted(
        chunks or [],
        key=lambda item: item["chunk_index"]
    )


def _chunk_batches(chunks: list[dict]):
    """Yield controlled batches without skipping document content."""

    for start in range(0, len(chunks), CHUNKS_PER_BATCH):
        yield chunks[start:start + CHUNKS_PER_BATCH]


def _extract_json(response: str) -> dict:
    """Parse JSON objects, including Markdown-wrapped responses."""

    if not isinstance(response, str) or not response.strip():
        raise ValueError("The AI model returned an empty response.")

    cleaned = response.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    try:
        result = json.loads(cleaned)

    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end <= start:
            raise ValueError(
                "The AI model did not return a complete JSON object."
            )

        try:
            result = json.loads(cleaned[start:end + 1])

        except json.JSONDecodeError as error:
            raise ValueError(
                "The AI model returned malformed extraction data."
            ) from error

    if isinstance(result, list):
        if len(result) == 1 and isinstance(result[0], dict):
            result = result[0]
        else:
            raise ValueError(
                "The AI model returned an unsupported JSON array."
            )

    if not isinstance(result, dict):
        raise ValueError("Invalid extraction response format.")

    return result


def _validate_categories(categories: list[str] | None) -> list[str]:
    """Validate requested categories. Empty selection means all."""

    if categories is None or categories == []:
        return CATEGORY_ORDER.copy()

    if not isinstance(categories, list):
        raise ValueError("Categories must be provided as a list.")

    normalized = []

    for category in categories:
        if not isinstance(category, str):
            raise ValueError("Every category must be a string.")

        category = category.strip().lower()

        if category not in ALLOWED_CATEGORIES:
            raise ValueError(
                f"Unsupported extraction category: {category}"
            )

        if category not in normalized:
            normalized.append(category)

    return normalized or CATEGORY_ORDER.copy()


def _normalize_text(value: str) -> str:
    """Normalize text for source matching and deduplication."""

    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def _match_source(value: str, chunks: list[dict]) -> dict | None:
    """Find a source chunk containing the extracted value."""

    normalized_value = _normalize_text(value)

    if not normalized_value:
        return None

    for chunk in chunks:
        chunk_text = _normalize_text(chunk.get("text", ""))

        if normalized_value in chunk_text:
            return chunk

    return None


def _validate_extracted_information(
    data: dict,
    categories: list[str],
    chunks: list[dict],
    seen_items: set | None = None
) -> dict:
    """Validate extracted values and attach real source references."""

    validated = {
        category: []
        for category in categories
    }

    if seen_items is None:
        seen_items = set()

    for category in categories:
        items = data.get(category, [])

        if not isinstance(items, list):
            continue

        for item in items:
            if isinstance(item, str):
                value = item
                description = ""
                confidence = 0.0

            elif isinstance(item, dict):
                value = item.get("value")
                description = item.get("description", "")
                confidence = item.get("confidence", 0.0)

            else:
                continue

            if not isinstance(value, str) or not value.strip():
                continue

            value = value.strip()

            if not isinstance(description, str):
                description = ""

            normalized_value = _normalize_text(value)

            if not normalized_value:
                continue

            item_key = (category, normalized_value)

            if item_key in seen_items:
                continue

            source = _match_source(value, chunks)

            if source is None:
                continue

            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                confidence = 0.0

            confidence = max(0.0, min(confidence, 1.0))

            validated[category].append({
                "value": value,
                "category": CATEGORY_ITEM_TYPES[category],
                "description": description.strip(),
                "source_page": source.get("page_number"),
                "source_chunk": source.get("chunk_index"),
                "confidence": confidence,
            })

            seen_items.add(item_key)

            if len(validated[category]) >= MAX_ITEMS_PER_CATEGORY:
                break

    return validated


def _build_batch_prompt(
    categories: list[str],
    document_content: str
) -> str:
    """Build a focused prompt for a category batch."""

    instructions = "\n".join(
        f'- "{category}": {CATEGORY_INSTRUCTIONS[category]}'
        for category in categories
    )

    response_format = {
        category: []
        for category in categories
    }

    return f"""You are a precise document information extraction system.

Extract information ONLY for these requested categories:

{instructions}

DOCUMENT PASSAGES:
{document_content}

STRICT RULES:
- Use only information explicitly present in these passages.
- Copy extracted values using their original wording.
- Preserve technical names, acronyms and terminology.
- Put every item in its correct category.
- Never classify a product or technology as an organization
  unless the source explicitly identifies it as one.
- Never invent people, organizations, locations, dates or numbers.
- Return complete factual statements for key_facts.
- Do not return isolated words as key facts.
- Do not return duplicates.
- Return at most {MAX_ITEMS_PER_CATEGORY} items per category.
- Use an empty array when no valid information exists.
- Keep descriptions concise and grounded in the source.
- Confidence is an estimate from the model, not verified accuracy.
- Return every requested category.
- Return ONLY valid JSON without Markdown or explanations.

Each item must contain:
"value", "description", "confidence".

REQUIRED JSON STRUCTURE:
{json.dumps(response_format, ensure_ascii=False)}

Return the completed JSON object now.
"""


async def _extract_category_batch(
    categories: list[str],
    document_content: str
) -> dict:
    """Generate and parse one category batch."""

    prompt = _build_batch_prompt(
        categories=categories,
        document_content=document_content
    )

    response = await generate_response(
        prompt=prompt,
        num_predict=MAX_RESPONSE_TOKENS
    )

    try:
        data = _extract_json(response)

    except ValueError:
        retry_prompt = f"""Return a valid JSON object only.

Extract only these categories: {", ".join(categories)}.

Use only the supplied document passages.
Do not add Markdown, explanations or text outside JSON.
Use [] for categories with no results.
Return at most {MAX_ITEMS_PER_CATEGORY} items per category.
Each item must contain value, description and confidence.

Required keys:
{json.dumps({category: [] for category in categories})}

DOCUMENT PASSAGES:
{document_content}
"""

        retry_response = await generate_response(
            prompt=retry_prompt,
            num_predict=MAX_RESPONSE_TOKENS
        )

        try:
            data = _extract_json(retry_response)

        except ValueError as error:
            raise RuntimeError(
                "Information extraction failed for category batch: "
                + ", ".join(categories)
                + ". The local AI model did not return valid JSON "
                "after retrying. Please try again."
            ) from error

    normalized_data = {}

    for category in categories:
        items = data.get(category, [])
        normalized_data[category] = (
            items if isinstance(items, list) else []
        )

    return normalized_data


def _format_chunk_batch(chunks: list[dict]) -> str:
    """Format passages with their original evidence identifiers."""

    sections = []

    for chunk in chunks:
        chunk_text = chunk.get("text", "").strip()

        if not chunk_text:
            continue

        page = chunk.get("page_number")
        page_label = str(page) if page is not None else "Unavailable"

        sections.append(
            f"[PAGE: {page_label} | CHUNK: {chunk['chunk_index']}]\n"
            f"{chunk_text[:MAX_CHARS_PER_CHUNK]}"
        )

    return "\n\n".join(sections)


async def extract_information(
    document_id: str,
    user_id: str,
    categories: list[str] | None = None
) -> dict:
    """Extract structured information from every chunk of an owned document."""

    requested_categories = _validate_categories(categories)

    document = get_document_by_id(
        document_id=document_id,
        user_id=user_id
    )

    if document is None:
        raise ValueError("Document not found or unavailable.")

    if document["processing_status"] != "completed":
        raise ValueError("The document has not finished processing.")

    chunks = get_chunks_by_document(document_id)

    if not chunks:
        raise ValueError("No extracted content found in this document.")

    ordered_chunks = _select_chunks(chunks)

    usable_chunks = [
        chunk for chunk in ordered_chunks
        if chunk.get("text", "").strip()
    ]

    if not usable_chunks:
        raise ValueError("The document contains no usable text.")

    category_batches = [
        requested_categories[index:index + CATEGORY_BATCH_SIZE]
        for index in range(0, len(requested_categories), CATEGORY_BATCH_SIZE)
    ]

    extracted_information = {
        category: []
        for category in requested_categories
    }

    seen_items = set()

    # Every usable chunk is processed; no representative-chunk sampling.
    for chunk_batch in _chunk_batches(usable_chunks):
        document_content = _format_chunk_batch(chunk_batch)

        if not document_content:
            continue

        for category_batch in category_batches:
            batch_data = await _extract_category_batch(
                categories=category_batch,
                document_content=document_content
            )

            validated_batch = _validate_extracted_information(
                data=batch_data,
                categories=category_batch,
                chunks=chunk_batch,
                seen_items=seen_items
            )

            for category in category_batch:
                remaining = (
                    MAX_ITEMS_PER_CATEGORY
                    - len(extracted_information[category])
                )

                if remaining > 0:
                    extracted_information[category].extend(
                        validated_batch[category][:remaining]
                    )

    total_items = sum(
        len(items)
        for items in extracted_information.values()
    )

    return {
        "document_id": document["id"],
        "document_name": document["original_filename"],
        "total_items": total_items,
        "extracted_information": extracted_information,
    }
