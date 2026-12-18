
import re

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


MIN_DOCUMENTS = 2
MAX_DOCUMENTS = 5
MAX_CHUNKS_PER_DOCUMENT = 3
MAX_CHARS_PER_CHUNK = 650
MAX_TOTAL_EVIDENCE_CHARS = 9000

COMPARISON_TOKENS = 900
COMPARISON_SECTION_TOKENS = 220
COMPARISON_CONTEXT_TOKENS = 4096
MAX_COMPARISON_RETRIES = 1

REQUIRED_SECTIONS = [
    "Overview",
    "Topic and Concept Comparison",
    "Methodology Comparison",
    "Findings and Conclusions",
    "Similarities and Differences",
    "Contradictions and Research Gaps",
    "Evidence-Based Conclusion",
]

CITATION_PATTERN = re.compile(r"\[(D\d+-S\d+)\]")

PROMPT_MARKERS = [
    "MANDATORY EVIDENCE CITATION RULES",
    "VALIDATION FEEDBACK:",
    "OUTPUT REQUIREMENTS:",
    "REQUIRED REPORT STRUCTURE:",
    "ANALYSIS REQUIREMENTS:",
    "EXAMPLES OF CORRECT CITATIONS:",
    "SOURCE EVIDENCE:",
]


def select_representative_chunks(
    chunks: list[dict],
    max_chunks: int = MAX_CHUNKS_PER_DOCUMENT,
) -> list[dict]:
    """Select passages distributed across a document."""

    if max_chunks < 1:
        raise ValueError("Maximum chunk count must be positive.")

    if not chunks:
        return []

    ordered = sorted(chunks, key=lambda item: item["chunk_index"])

    if len(ordered) <= max_chunks:
        return ordered

    if max_chunks == 1:
        return [ordered[len(ordered) // 2]]

    last_index = len(ordered) - 1

    selected_indices = {
        round(position * last_index / (max_chunks - 1))
        for position in range(max_chunks)
    }

    return [
        ordered[index]
        for index in sorted(selected_indices)
    ]


def build_comparison_sources(
    documents: list[dict],
) -> list[dict]:
    """Build bounded, traceable evidence sources."""

    sources = []
    total_chars = 0

    for document_number, item in enumerate(documents, start=1):
        selected_chunks = select_representative_chunks(
            item["chunks"]
        )

        for source_number, chunk in enumerate(
            selected_chunks,
            start=1,
        ):
            text = chunk["text"].strip()

            if not text or total_chars >= MAX_TOTAL_EVIDENCE_CHARS:
                continue

            remaining = MAX_TOTAL_EVIDENCE_CHARS - total_chars

            evidence_text = text[:min(
                MAX_CHARS_PER_CHUNK,
                remaining,
            )]

            if not evidence_text:
                continue

            source_id = f"D{document_number}-S{source_number}"

            sources.append({
                "source_id": source_id,
                "document_id": item["metadata"]["id"],
                "document_name": item["metadata"]["original_filename"],
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
                "text": evidence_text,
            })

            total_chars += len(evidence_text)

    return sources


def build_research_comparison_prompt(
    documents: list[dict],
    sources: list[dict],
    research_question: str | None = None,
    validation_feedback: str | None = None,
) -> str:
    """Build the complete research comparison prompt."""

    document_lines = []

    for index, item in enumerate(documents, start=1):
        metadata = item["metadata"]

        document_lines.append(
            f"D{index}: {metadata['original_filename']}"
        )

    evidence_lines = []

    for source in sources:
        evidence_lines.append(
            f"[{source['source_id']}] "
            f"{source['document_name']} | "
            f"Page {source['page_number']} | "
            f"Chunk {source['chunk_index']}\n"
            f"{source['text']}"
        )

    question = (
        research_question.strip()
        if research_question and research_question.strip()
        else "Compare the supplied documents."
    )

    section_lines = "\n".join(
        f"## {index}. {section}"
        for index, section in enumerate(
            REQUIRED_SECTIONS,
            start=1,
        )
    )

    retry_feedback = ""

    if validation_feedback:
        retry_feedback = f"""
CORRECTION REQUIRED:
{validation_feedback}

Generate the actual report. Do not repeat these instructions.
"""

    return f"""
You are a concise academic research analyst.

QUESTION:
{question}

DOCUMENTS:
{chr(10).join(document_lines)}

EVIDENCE:
{chr(10).join(evidence_lines)}

Write a research comparison using ONLY the evidence above.

OUTPUT FORMAT:
# Research Comparison

{section_lines}

RULES:
1. Write actual analytical paragraphs under every heading.
2. Cite factual statements using the exact source IDs, e.g. [D1-S1].
3. Include citations from both documents when comparing them.
4. Do not invent facts or citations.
5. If information is absent, state that evidence is insufficient.
6. Missing information is not a contradiction.
7. Compare methodologies only when evidence describes them.
8. Do not repeat the question, source passages, instructions, or examples.
9. Keep each section concise and meaningful.
10. Return only the completed report.

{retry_feedback}
""".strip()


def _get_missing_sections(content: str) -> list[str]:
    """Return required headings not present in generated content."""

    raw_headings = re.findall(
        r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$",
        content,
        re.MULTILINE,
    )

    normalized_headings = {
        re.sub(
            r"^\d+\s*[\.\)]\s*",
            "",
            heading.strip().lower(),
        )
        for heading in raw_headings
    }

    return [
        section
        for section in REQUIRED_SECTIONS
        if section.lower() not in normalized_headings
    ]


def _extract_section_body(
    generated_content: str,
    section: str,
) -> str:
    """Extract a generated section's paragraph content."""

    if not isinstance(generated_content, str):
        raise ValueError(
            f"The model returned invalid content for '{section}'."
        )

    content = generated_content.strip()

    if not content:
        raise ValueError(
            f"The model returned an empty '{section}' section."
        )

    content = re.sub(
        r"^```(?:markdown|md)?\s*",
        "",
        content,
        flags=re.IGNORECASE,
    )
    content = re.sub(r"\s*```$", "", content)

    lines = content.splitlines()
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            cleaned_lines.append("")
            continue

        if stripped.lower() == "# research comparison":
            continue

        heading_match = re.match(
            r"^#{1,6}\s+(.*)$",
            stripped,
        )

        if heading_match:
            heading = re.sub(
                r"^\d+\s*[\.\)]\s*",
                "",
                heading_match.group(1).strip(),
            )

            if heading.lower() == section.lower():
                continue

            raise ValueError(
                f"The model generated an unexpected heading "
                f"while repairing '{section}'."
            )

        cleaned_lines.append(line)

    body = "\n".join(cleaned_lines).strip()

    if len(body) < 15:
        raise ValueError(
            f"Generated section '{section}' has insufficient content."
        )

    return body


def _validate_section_citations(
    content: str,
    sources: list[dict],
    section: str,
) -> None:
    """Require valid evidence citations in a repaired section."""

    valid_source_ids = {
        source["source_id"]
        for source in sources
    }

    citations = CITATION_PATTERN.findall(content)

    if not citations:
        raise ValueError(
            f"Generated section '{section}' contains no evidence citations."
        )

    unknown_citations = sorted(
        set(citations) - valid_source_ids
    )

    if unknown_citations:
        raise ValueError(
            f"Generated section '{section}' contains unverified citations: "
            + ", ".join(unknown_citations)
        )


async def generate_missing_comparison_section(
    section: str,
    documents: list[dict],
    sources: list[dict],
    research_question: str | None = None,
) -> str:
    """Generate one missing section without regenerating the full report."""

    document_lines = [
        f"D{index}: {item['metadata']['original_filename']}"
        for index, item in enumerate(documents, start=1)
    ]

    evidence_lines = [
        (
            f"[{source['source_id']}] "
            f"{source['document_name']} | "
            f"Page {source['page_number']} | "
            f"Chunk {source['chunk_index']}\n"
            f"{source['text']}"
        )
        for source in sources
    ]

    question = (
        research_question.strip()
        if research_question and research_question.strip()
        else "Compare the supplied documents."
    )

    prompt = f"""
You are an academic research analyst.

RESEARCH QUESTION:
{question}

DOCUMENTS:
{chr(10).join(document_lines)}

AVAILABLE EVIDENCE:
{chr(10).join(evidence_lines)}

Write ONLY the following missing report section:

{section}

Rules:
1. Write one concise, meaningful analytical paragraph.
2. Use only the supplied evidence.
3. Cite factual statements using exact source IDs such as [D1-S1].
4. Use valid citations from the available evidence.
5. Do not invent facts, results, or citations.
6. If evidence is insufficient, explicitly say so and explain what is missing.
7. For contradictions, distinguish actual conflicting findings from missing information.
8. Do not claim a contradiction unless the evidence supports it.
9. Do not repeat instructions or source passages.
10. Return only the paragraph, without a heading.
""".strip()

    generated = await generate_response(
        prompt=prompt,
        num_predict=COMPARISON_SECTION_TOKENS,
        num_ctx=COMPARISON_CONTEXT_TOKENS,
    )

    body = _extract_section_body(
        generated,
        section,
    )

    _validate_section_citations(
        body,
        sources,
        section,
    )

    return body


def validate_research_comparison(
    content: str,
    sources: list[dict],
) -> str:
    """Validate report structure, citations, and generated content."""

    if not isinstance(content, str) or not content.strip():
        raise ValueError(
            "The AI model returned an empty comparison."
        )

    missing_sections = _get_missing_sections(content)

    if missing_sections:
        raise ValueError(
            "Comparison is missing required sections: "
            + ", ".join(missing_sections)
        )

    valid_source_ids = {
        source["source_id"]
        for source in sources
    }

    citations = CITATION_PATTERN.findall(content)

    if not citations:
        raise ValueError(
            "Comparison contains no evidence citations."
        )

    unknown_citations = sorted(
        set(citations) - valid_source_ids
    )

    if unknown_citations:
        raise ValueError(
            "Comparison contains unverified citations: "
            + ", ".join(unknown_citations)
        )

    lower_content = content.lower()

    repeated_markers = [
        marker
        for marker in PROMPT_MARKERS
        if marker.lower() in lower_content
    ]

    if repeated_markers:
        raise ValueError(
            "The model repeated prompt instructions instead "
            "of generating the comparison."
        )

    for section in REQUIRED_SECTIONS:
        heading_pattern = re.compile(
            rf"^\s{{0,3}}#{{1,6}}\s+"
            rf"(?:\d+\s*[\.\)]\s*)?"
            rf"{re.escape(section)}\s*#*\s*$",
            re.IGNORECASE | re.MULTILINE,
        )

        match = heading_pattern.search(content)

        if not match:
            raise ValueError(
                f"Comparison is missing required section: {section}"
            )

        next_heading = re.search(
            r"^\s{0,3}#{1,6}\s+",
            content[match.end():],
            re.MULTILINE,
        )

        if next_heading:
            section_content = content[
                match.end():
                match.end() + next_heading.start()
            ]
        else:
            section_content = content[match.end():]

        if len(section_content.strip()) < 15:
            raise ValueError(
                f"Comparison section '{section}' has insufficient content."
            )

    return content.strip()


async def generate_validated_comparison(
    documents: list[dict],
    sources: list[dict],
    research_question: str | None = None,
) -> str:
    """Generate, repair missing sections, and validate a comparison."""

    validation_feedback = None
    last_error = None

    for attempt in range(MAX_COMPARISON_RETRIES + 1):
        prompt = build_research_comparison_prompt(
            documents=documents,
            sources=sources,
            research_question=research_question,
            validation_feedback=validation_feedback,
        )

        comparison = await generate_response(
            prompt=prompt,
            num_predict=COMPARISON_TOKENS,
            num_ctx=COMPARISON_CONTEXT_TOKENS,
        )

        try:
            return validate_research_comparison(
                comparison,
                sources,
            )

        except ValueError as error:
            last_error = error

            missing_sections = _get_missing_sections(comparison)

            if missing_sections:
                try:
                    repaired_sections = []

                    for section in missing_sections:
                        section_body = await generate_missing_comparison_section(
                            section=section,
                            documents=documents,
                            sources=sources,
                            research_question=research_question,
                        )

                        section_number = (
                            REQUIRED_SECTIONS.index(section) + 1
                        )

                        repaired_sections.append(
                            f"## {section_number}. {section}\n\n"
                            f"{section_body}"
                        )

                    repaired_comparison = (
                        comparison.strip()
                        + "\n\n"
                        + "\n\n".join(repaired_sections)
                    )

                    return validate_research_comparison(
                        repaired_comparison,
                        sources,
                    )

                except ValueError as repair_error:
                    last_error = repair_error

            validation_feedback = str(last_error)

            if attempt >= MAX_COMPARISON_RETRIES:
                break

    raise RuntimeError(
        "The AI could not generate a valid evidence-backed "
        "research comparison after "
        f"{MAX_COMPARISON_RETRIES + 1} attempts. "
        f"Validation failure: {last_error}"
    ) from last_error


async def compare_research_documents(
    document_ids: list[str],
    user_id: str,
    research_question: str | None = None,
) -> dict:
    """Generate an evidence-backed comparison of two to five documents."""

    if not isinstance(document_ids, list):
        raise ValueError(
            "Document IDs must be provided as a list."
        )

    if not MIN_DOCUMENTS <= len(document_ids) <= MAX_DOCUMENTS:
        raise ValueError(
            "Select between two and five documents for comparison."
        )

    if any(
        not isinstance(document_id, str) or not document_id.strip()
        for document_id in document_ids
    ):
        raise ValueError("Document IDs cannot be empty.")

    if len(set(document_ids)) != len(document_ids):
        raise ValueError(
            "Please select different documents."
        )

    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("User ID cannot be empty.")

    if research_question is not None:
        if not isinstance(research_question, str):
            raise ValueError("Research question must be text.")

        if len(research_question.strip()) > 500:
            raise ValueError(
                "Research question cannot exceed 500 characters."
            )

    documents = []

    for document_id in document_ids:
        document = get_document_by_id(
            document_id=document_id,
            user_id=user_id,
        )

        if document is None:
            raise ValueError(
                "One or more documents are unavailable."
            )

        if document["processing_status"] != "completed":
            raise ValueError(
                f"Document '{document['original_filename']}' "
                "has not finished processing."
            )

        chunks = get_chunks_by_document(document_id)

        if not chunks:
            raise ValueError(
                f"No extracted content found in "
                f"'{document['original_filename']}'."
            )

        documents.append({
            "metadata": document,
            "chunks": chunks,
        })

    sources = build_comparison_sources(documents)

    if not sources:
        raise ValueError(
            "No usable evidence was found in the selected documents."
        )

    validated_comparison = await generate_validated_comparison(
        documents=documents,
        sources=sources,
        research_question=research_question,
    )

    return {
        "documents": [
            {
                "document_id": item["metadata"]["id"],
                "document_name": item["metadata"]["original_filename"],
                "pages": item["metadata"]["total_pages"],
            }
            for item in documents
        ],
        "comparison": validated_comparison,
        "sources": sources,
        "analyzed_chunks": len(sources),
    }