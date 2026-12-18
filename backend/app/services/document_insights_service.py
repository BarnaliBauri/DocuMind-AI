
import re

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


INSIGHTS_TOKENS = 700
INSIGHTS_CONTEXT_TOKENS = 3072

MAX_EVIDENCE_CHUNKS = 8
MAX_CHARS_PER_CHUNK = 900
MAX_TOTAL_EVIDENCE_CHARS = 6000

REQUIRED_SECTIONS = [
    "Executive Summary",
    "Key Findings",
    "Important Concepts",
    "Key Facts and Figures",
    "Limitations and Missing Information",
    "Conclusion",
]

HEADING_PATTERN = re.compile(
    r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$",
    re.MULTILINE,
)

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")


def select_representative_chunks(
    chunks: list[dict],
    max_chunks: int = MAX_EVIDENCE_CHUNKS,
) -> list[dict]:
    """
    Select chunks distributed across the document.

    Input chunks are expected to be ordered by chunk_index.
    """

    if not isinstance(max_chunks, int) or isinstance(max_chunks, bool):
        raise ValueError("max_chunks must be an integer.")

    if max_chunks <= 0:
        raise ValueError("max_chunks must be positive.")

    if not chunks:
        return []

    ordered_chunks = sorted(
        chunks,
        key=lambda chunk: chunk["chunk_index"],
    )

    if len(ordered_chunks) <= max_chunks:
        return ordered_chunks

    selected_positions = []

    for index in range(max_chunks):
        position = round(
            index * (len(ordered_chunks) - 1) / (max_chunks - 1)
        ) if max_chunks > 1 else (len(ordered_chunks) - 1) // 2

        if position not in selected_positions:
            selected_positions.append(position)

    return [
        ordered_chunks[position]
        for position in selected_positions
    ]


def build_insight_sources(chunks: list[dict]) -> list[dict]:
    """Create stable source references for selected evidence."""

    chunks = select_representative_chunks(
        chunks,
        max_chunks=MAX_EVIDENCE_CHUNKS,
    )

    sources = []
    total_chars = 0

    for index, chunk in enumerate(chunks, start=1):
        text = chunk.get("text", "").strip()

        if not text:
            continue

        remaining_chars = MAX_TOTAL_EVIDENCE_CHARS - total_chars

        if remaining_chars <= 0:
            break

        text = text[:min(MAX_CHARS_PER_CHUNK, remaining_chars)]

        if not text:
            continue

        sources.append({
            "source_id": f"S{index}",
            "chunk_index": chunk["chunk_index"],
            "page_number": (
                chunk.get("page_number")
                if chunk.get("page_number") is not None
                else "Not available"
            ),
            "text": text,
        })

        total_chars += len(text)

    return sources



def build_document_insights_prompt(
    filename: str,
    sources: list[dict],
) -> str:
    """Build an evidence-grounded prompt for one document."""

    evidence = []

    for source in sources:
        evidence.append(
            f"""
SOURCE: [{source['source_id']}]
PAGE: {source['page_number']}
CHUNK: {source['chunk_index']}

{source['text']}
""".strip()
        )

    return f"""
You are DocuMind AI, an evidence-based document analysis assistant.

Analyze exactly ONE document.

DOCUMENT:
{filename}

SOURCE EVIDENCE:

{chr(10).join(evidence)}

STRICT EVIDENCE RULES:

1. Use only the supplied source passages.
2. Do not use external knowledge.
3. Never invent facts, statistics, names, objectives or conclusions.
4. Cite factual claims using the exact source IDs supplied.
5. Never invent or modify source IDs.
6. Distinguish documented facts from interpretations.
7. If information is unavailable, explicitly say so.
8. Do not treat missing evidence as proof that something does not exist.
9. Preserve numerical values and their original meaning.
10. Do not claim that an experiment or implementation succeeded unless the evidence establishes it.

OUTPUT REQUIREMENTS:

Return exactly these six Markdown sections:

## 1. Executive Summary
Summarize the document's actual subject, purpose and major contributions.

## 2. Key Findings
List the important findings supported by the supplied passages.

## 3. Important Concepts
Explain important concepts, terminology and technical ideas found in the evidence.

## 4. Key Facts and Figures
Report actual figures, measurements, dates, names and quantitative details.
If no figures are available, state that explicitly.

## 5. Limitations and Missing Information
Identify limitations explicitly documented in the evidence.
Separately identify important information that is not available in the supplied passages.

## 6. Conclusion
Provide a concise conclusion supported by the evidence.

Additional requirements:

- Use meaningful content in every section.
- Include source citations beside factual claims.
- Do not create a citation when evidence is unavailable.
- Avoid generic filler.
- Return Markdown only.
- Do not use a code fence.
""".strip()


def validate_insight_citations(
    content: str,
    sources: list[dict],
) -> str:
    """Replace citations that do not belong to the selected evidence."""

    valid_ids = {
        source["source_id"]
        for source in sources
    }

    def replace_invalid(match):
        source_id = match.group(1)

        if source_id not in valid_ids:
            return "[Unverified citation removed]"

        return match.group(0)

    return CITATION_PATTERN.sub(replace_invalid, content)


def extract_insight_sections(content: str) -> dict:
    """Extract the six numbered insight sections."""

    headings = list(HEADING_PATTERN.finditer(content))
    sections = {}

    for index, heading in enumerate(headings):
        heading_text = heading.group(1).strip()

        match = re.match(
            r"^(\d+)\.\s*(.+?)$",
            heading_text,
        )

        if not match:
            continue

        number = int(match.group(1))

        if not 1 <= number <= len(REQUIRED_SECTIONS):
            continue

        expected_heading = REQUIRED_SECTIONS[number - 1]

        if match.group(2).strip().casefold() != expected_heading.casefold():
            continue

        start = heading.end()
        end = (
            headings[index + 1].start()
            if index + 1 < len(headings)
            else len(content)
        )

        sections[expected_heading] = content[start:end].strip()

    return sections


def validate_document_insights(
    content: str,
    sources: list[dict],
) -> dict:
    """Validate insight sections and citation references."""

    if not content or not content.strip():
        raise RuntimeError(
            "The AI generated empty document insights."
        )

    content = validate_insight_citations(
        content,
        sources,
    )

    sections = extract_insight_sections(content)

    missing = []

    for heading in REQUIRED_SECTIONS:
        section = sections.get(heading, "")

        if len(section.strip()) < 20:
            missing.append(heading)

    if missing:
        raise RuntimeError(
            "The AI generated incomplete document insights. "
            "Missing or insufficient sections: "
            + ", ".join(missing)
        )

    if "[Unverified citation removed]" in content:
        raise RuntimeError(
            "Document insights contain unverified citations."
        )

    return {
        "sections": sections,
        "content": content,
    }


async def generate_document_insights(
    document_id: str,
    user_id: str,
) -> dict:
    """Generate evidence-based insights for one owned document."""

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("Document ID is required.")

    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("User ID is required.")

    document = get_document_by_id(
        document_id,
        user_id,
    )

    if document is None:
        raise ValueError("Document not found.")

    if document.get("processing_status") != "completed":
        raise ValueError(
            "Document has not finished processing."
        )

    chunks = get_chunks_by_document(document_id)

    if not chunks:
        raise ValueError(
            "No readable document content is available for analysis."
        )

    selected_chunks = select_representative_chunks(chunks)

    sources = build_insight_sources(selected_chunks)

    if not sources:
        raise ValueError(
            "No usable evidence was found in the document."
        )

    prompt = build_document_insights_prompt(
        document["original_filename"],
        sources,
    )

    generated_content = await generate_response(
        prompt,
        num_predict=INSIGHTS_TOKENS,
        num_ctx=INSIGHTS_CONTEXT_TOKENS,
    )

    validated = validate_document_insights(
        generated_content,
        sources,
    )

    source_references = [
        {
            "source_id": source["source_id"],
            "chunk_index": source["chunk_index"],
            "page_number": source["page_number"],
            "text": source["text"],
        }
        for source in sources
    ]

    return {
        "document_id": document_id,
        "filename": document["original_filename"],
        "insights": validated["sections"],
        "content": validated["content"],
        "sources": source_references,
    }