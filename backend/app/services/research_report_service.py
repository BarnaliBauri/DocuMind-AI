import re
import uuid
from collections import Counter

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.repositories.research_report_repository import save_research_report
from app.services.llm_service import generate_response
from app.services.semantic_search_service import semantic_search


MAX_EVIDENCE_PER_DOCUMENT = 3
MAX_CHARS_PER_CHUNK = 900

DOCUMENT_ANALYSIS_TOKENS = 300
DOCUMENT_ANALYSIS_MAX_CHARS = 1200

REPORT_TOKENS = 900
SECTION_TOKENS = 220
REPORT_CONTEXT_TOKENS = 3072
MAX_SECTION_RETRIES = 1

MIN_SIMILARITY = 0.30
MAX_PROFILE_TERMS = 12

MIN_SECTION_CHARS = 20
MIN_RECOMMENDATIONS_CHARS = 35

STOP_WORDS = {
    "the", "and", "for", "that", "with", "this", "from",
    "are", "was", "were", "has", "have", "had", "been",
    "being", "will", "would", "could", "should", "can",
    "may", "might", "not", "but", "all", "any", "each",
    "more", "most", "some", "such", "than", "then",
    "into", "onto", "about", "over", "under", "between",
    "within", "without", "their", "there", "they", "them",
    "these", "those", "which", "what", "when", "where",
    "while", "who", "how", "why", "also", "only", "very",
    "other", "using", "used", "use", "based", "new",
    "one", "two", "three", "first", "second", "following",
    "document", "documents", "research", "study", "studies",
    "paper", "papers", "section", "page", "chapter",
}

ALLOWED_REPORT_TYPES = {
    "comprehensive",
    "comparative",
    "technical",
}

REQUIRED_REPORT_HEADINGS = [
    "Executive Summary",
    "Research Objectives",
    "Key Findings",
    "Important Concepts",
    "Methodology and Technical Analysis",
    "Comparative Analysis",
    "Evidence, Contradictions, and Research Gaps",
    "Conclusion",
    "Recommendations",
]

SECTION_INSTRUCTIONS = {
    "Executive Summary": (
        "Summarize the selected documents, their actual subjects, "
        "important findings and the overall evidence. Do not invent "
        "a shared subject if the documents are unrelated."
    ),
    "Research Objectives": (
        "Identify objectives explicitly documented in the evidence. "
        "If objectives are unavailable, state that clearly."
    ),
    "Key Findings": (
        "Present the most important evidence-supported findings. "
        "Keep findings associated with their originating documents."
    ),
    "Important Concepts": (
        "Explain important concepts and technical terms appearing "
        "in the supplied document analyses."
    ),
    "Methodology and Technical Analysis": (
        "Describe documented methodologies, algorithms, experiments "
        "and implementation details. Identify unavailable information."
    ),
    "Comparative Analysis": (
        "Compare meaningful similarities and differences. Do not "
        "invent relationships between unrelated documents."
    ),
    "Evidence, Contradictions, and Research Gaps": (
        "Discuss supporting evidence, actual contradictions and "
        "missing information. Do not confuse missing information "
        "with contradictory findings."
    ),
    "Conclusion": (
        "Summarize conclusions justified by the supplied evidence."
    ),
    "Recommendations": (
        "Provide practical recommendations supported by the evidence. "
        "If no recommendations can be established, explain why."
    ),
}

HEADING_PATTERN = re.compile(
    r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$",
    re.MULTILINE,
)

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")


def build_document_profile(chunks: list[dict]) -> str:
    if not chunks:
        return ""

    word_counts = Counter()

    for chunk in chunks:
        words = re.findall(
            r"\b[a-zA-Z][a-zA-Z0-9_-]{2,}\b",
            chunk.get("text", "").lower(),
        )

        word_counts.update(
            word for word in words
            if word not in STOP_WORDS
        )

    if not word_counts:
        return ""

    return " ".join(
        word
        for word, _ in word_counts.most_common(MAX_PROFILE_TERMS)
    )


def build_document_search_query(profile: str) -> str:
    if not profile or not profile.strip():
        return (
            "Identify the main concepts, important findings, "
            "technical details and conclusions in this document."
        )

    return (
        "Explain the main concepts, definitions, technical details "
        "and findings related to: "
        f"{profile}"
    )


def build_research_report_prompt(
    documents: list[dict],
    report_type: str = "comprehensive",
) -> str:
    if report_type not in ALLOWED_REPORT_TYPES:
        raise ValueError("Invalid research report type.")

    sections = []

    for document in documents:
        passages = []

        for source in document["sources"]:
            passages.append(
                f"""
SOURCE ID: [{source['source_id']}]
PAGE: {source['page_number']}
CHUNK: {source['chunk_index']}

{source['text']}
""".strip()
            )

        sections.append(
            f"""
DOCUMENT: {document['filename']}

DOCUMENT TOPIC PROFILE:
{document.get('profile', 'Not available')}

EVIDENCE:
{chr(10).join(passages)}
""".strip()
        )

    return f"""
You are DocuMind AI, an academic research analysis assistant.

Analyze only the evidence supplied below.

REPORT TYPE: {report_type}

STRICT RULES:
1. Use only supplied evidence.
2. Never invent facts, experiments, statistics or references.
3. Cite factual claims using exact source IDs.
4. Do not invent source IDs or page numbers.
5. Do not attribute one document's evidence to another.
6. Identify missing information explicitly.
7. Distinguish documented facts from interpretations.
8. Do not invent objectives or methodology.

DOCUMENT EVIDENCE:

{chr(10).join(sections)}

Produce an accurate document-specific analysis.
Return Markdown only.
""".strip()


def build_document_analysis_prompt(document: dict) -> str:
    evidence = []

    for source in document["sources"]:
        evidence.append(
            f"""
SOURCE: [{source['source_id']}]
PAGE: {source['page_number']}
CHUNK: {source['chunk_index']}

{source['text']}
""".strip()
        )

    return f"""
You are DocuMind AI.

Analyze ONE document only.

DOCUMENT NAME:
{document['filename']}

TOPIC PROFILE:
{document.get('profile') or 'Not available'}

EVIDENCE FROM THIS DOCUMENT ONLY:

{chr(10).join(evidence)}

STRICT RULES:
1. Use only the supplied passages.
2. Do not use external knowledge.
3. Do not invent facts, results, objectives or methodology.
4. Cite factual claims with the exact source IDs provided.
5. Never invent or modify source IDs.
6. Do not refer to evidence from any other document.
7. If information is unavailable, say so.
8. Do not turn assumptions into facts.
9. Keep the analysis concise and factual.
10. Do not claim that a feature works unless the evidence establishes it.

Produce these five subsections:

### Document Overview
### Documented Objectives
### Main Findings and Concepts
### Methodology and Technical Details
### Limitations and Missing Information

Return Markdown only.
""".strip()


def build_synthesis_prompt(
    documents: list[dict],
    report_type: str,
) -> str:
    if report_type not in ALLOWED_REPORT_TYPES:
        raise ValueError("Invalid research report type.")

    analyses = []

    for document in documents:
        analyses.append(
            f"""
DOCUMENT: {document['filename']}
DOCUMENT ID: {document['document_id']}

ISOLATED DOCUMENT ANALYSIS:

{document['analysis']}
""".strip()
        )

    source_mapping = []

    for document in documents:
        for source in document["sources"]:
            source_mapping.append(
                f"- [{source['source_id']}] "
                f"{source['filename']}, "
                f"page {source['page_number']}, "
                f"chunk {source['chunk_index']}"
            )

    return f"""
You are DocuMind AI, an evidence-based research report generator.

REPORT TYPE: {report_type}

Create an evidence-based synthesis using only these isolated analyses.

CITATION OWNERSHIP:
Each source belongs to exactly one document.
Never transfer a finding between documents.
Cite factual claims with exact source IDs.
Do not invent sources or external information.

ISOLATED DOCUMENT ANALYSES:

{chr(10).join(analyses)}

SOURCE OWNERSHIP MAPPING:

{chr(10).join(source_mapping)}
""".strip()


def build_section_prompt(
    heading: str,
    documents: list[dict],
    sources: list[dict],
    report_type: str,
    previous_output: str | None = None,
    validation_error: str | None = None,
) -> str:
    if heading not in REQUIRED_REPORT_HEADINGS:
        raise ValueError("Invalid research report section.")

    analyses = []

    for document in documents:
        analyses.append(
            f"""
DOCUMENT: {document['filename']}
DOCUMENT ID: {document['document_id']}

ISOLATED ANALYSIS:
{document['analysis']}
""".strip()
        )

    source_mapping = []

    for source in sources:
        source_mapping.append(
            f"[{source['source_id']}] "
            f"{source['filename']}, "
            f"page {source['page_number']}, "
            f"chunk {source['chunk_index']}"
        )

    retry_instructions = ""

    if previous_output is not None:
        retry_instructions = f"""
PREVIOUS INVALID OUTPUT:
{previous_output}

VALIDATION FAILURE:
{validation_error}

Correct the section. Do not repeat the validation failure.
"""

    return f"""
You are DocuMind AI, an evidence-based academic research assistant.

TASK:
Generate ONLY the following report section:

{heading}

REPORT TYPE:
{report_type}

SECTION REQUIREMENTS:
{SECTION_INSTRUCTIONS[heading]}

DOCUMENT ANALYSES:
{chr(10).join(analyses)}

VALID SOURCE REFERENCES:
{chr(10).join(source_mapping)}

STRICT RULES:
1. Use only the supplied document analyses.
2. Cite factual claims using exact source IDs.
3. Never invent or modify source IDs.
4. Never attribute one document's findings to another.
5. Do not introduce external knowledge.
6. Distinguish missing information from contradictions.
7. Do not use generic filler.
8. Do not generate any other report section.
9. Do not include the section heading.
10. Return Markdown prose only.

{retry_instructions}

Generate this section now.
""".strip()


def validate_report_citations(
    report_content: str,
    sources: list[dict],
) -> str:
    valid_source_ids = {
        source["source_id"]
        for source in sources
    }

    def replace_invalid_citation(match):
        source_id = match.group(1)

        if source_id not in valid_source_ids:
            return "[Unverified citation removed]"

        return match.group(0)

    return CITATION_PATTERN.sub(
        replace_invalid_citation,
        report_content,
    )


def validate_document_analysis(
    analysis: str,
    sources: list[dict],
) -> str:
    return validate_report_citations(analysis, sources)


def validate_document_citation_ownership(
    analysis: str,
    sources: list[dict],
) -> None:
    valid_ids = {
        source["source_id"]
        for source in sources
    }

    used_ids = set(CITATION_PATTERN.findall(analysis))
    invalid_ids = used_ids - valid_ids

    if invalid_ids:
        raise RuntimeError(
            "Document analysis contains citations belonging "
            "to another document: "
            + ", ".join(sorted(invalid_ids))
        )

    if "[Unverified citation removed]" in analysis:
        raise RuntimeError(
            "Document analysis contains unverified citations."
        )


def _extract_report_sections(report_content: str) -> dict:
    headings = list(HEADING_PATTERN.finditer(report_content))
    sections = {}

    for index, heading in enumerate(headings):
        heading_text = heading.group(1).strip()

        match = re.match(
            r"^\s*(\d+)\.\s*(.+?)\s*$",
            heading_text,
        )

        if not match:
            continue

        section_number = int(match.group(1))

        if not 1 <= section_number <= len(REQUIRED_REPORT_HEADINGS):
            continue

        section_name = match.group(2).strip()
        expected_name = REQUIRED_REPORT_HEADINGS[section_number - 1]

        if section_name.casefold() != expected_name.casefold():
            continue

        content_start = heading.end()
        content_end = (
            headings[index + 1].start()
            if index + 1 < len(headings)
            else len(report_content)
        )

        sections[expected_name] = report_content[
            content_start:content_end
        ].strip()

    return sections


def is_valid_section_content(
    heading: str,
    content: str,
    sources: list[dict] | None = None,
) -> bool:
    if not content or len(content.strip()) < MIN_SECTION_CHARS:
        return False

    if "[Unverified citation removed]" in content:
        return False

    if sources is not None:
        valid_ids = {
            source["source_id"]
            for source in sources
        }

        used_ids = set(CITATION_PATTERN.findall(content))

        if used_ids - valid_ids:
            return False

    if heading == "Recommendations":
        if len(content.strip()) < MIN_RECOMMENDATIONS_CHARS:
            return False

        if not re.search(r"[.!?]\s*$", content.strip()):
            return False

        if re.search(
            r"\b(in|and|or|the|to|for|with|by|of|because|such as)\s*$",
            content.strip(),
            re.IGNORECASE,
        ):
            return False

    return True


def validate_report_structure(
    report_content: str,
    sources: list[dict] | None = None,
) -> None:
    if not report_content or not report_content.strip():
        raise RuntimeError("The AI generated an empty research report.")

    sections = _extract_report_sections(report_content)
    invalid_headings = []

    for heading in REQUIRED_REPORT_HEADINGS:
        content = sections.get(heading, "")

        if not is_valid_section_content(
            heading,
            content,
            sources,
        ):
            invalid_headings.append(heading)

    if invalid_headings:
        raise RuntimeError(
            "The AI generated an incomplete research report. "
            "Missing, invalid or insufficient sections: "
            + ", ".join(invalid_headings)
        )


def complete_missing_report_sections(
    report_content: str,
    documents: list[dict],
    sources: list[dict],
    report_type: str,
) -> str:
    if not report_content or not report_content.strip():
        raise RuntimeError(
            "The AI generated an incomplete research report."
        )

    sections = _extract_report_sections(report_content)

    missing_headings = [
        heading
        for heading in REQUIRED_REPORT_HEADINGS
        if heading not in sections
    ]

    if missing_headings:
        raise RuntimeError(
            "The AI generated an incomplete research report. "
            "Missing or incorrectly formatted sections: "
            + ", ".join(missing_headings)
        )

    validate_report_structure(
        report_content,
        sources,
    )

    assembled = ["# Research Report"]

    for index, heading in enumerate(
        REQUIRED_REPORT_HEADINGS,
        start=1,
    ):
        assembled.append(
            f"## {index}. {heading}\n\n"
            f"{sections[heading].strip()}"
        )

    return "\n\n".join(assembled)


def build_source_index(sources: list[dict]) -> str:
    entries = []

    for source in sources:
        entries.append(
            f"- [{source['source_id']}] "
            f"**{source['filename']}** "
            f"(Page: {source['page_number']}, "
            f"Chunk: {source['chunk_index']})"
        )

    return (
        "\n\n## Source Reference Index\n\n"
        + "\n".join(entries)
    )


def _extract_single_section_output(
    output: str,
    heading: str,
) -> str:
    """
    Accept either plain section prose or a complete Markdown report.
    This also allows the model to return a heading accidentally.
    """

    sections = _extract_report_sections(output)

    if heading in sections:
        return sections[heading].strip()

    cleaned = output.strip()

    cleaned = re.sub(
        r"^\s{0,3}#{1,6}\s+",
        "",
        cleaned,
        count=1,
    )

    if cleaned.casefold().startswith(heading.casefold()):
        cleaned = cleaned[len(heading):].strip()
        cleaned = cleaned.lstrip("#: \n")

    return cleaned.strip()


async def _generate_validated_section(
    heading: str,
    documents: list[dict],
    sources: list[dict],
    report_type: str,
) -> str:
    previous_output = None
    validation_error = None

    for attempt in range(MAX_SECTION_RETRIES + 1):
        prompt = build_section_prompt(
            heading=heading,
            documents=documents,
            sources=sources,
            report_type=report_type,
            previous_output=previous_output,
            validation_error=validation_error,
        )

        output = await generate_response(
            prompt,
            num_predict=SECTION_TOKENS,
            num_ctx=REPORT_CONTEXT_TOKENS,
        )

        content = _extract_single_section_output(
            output,
            heading,
        )

        content = validate_report_citations(
            content,
            sources,
        )

        if is_valid_section_content(
            heading,
            content,
            sources,
        ):
            return content

        previous_output = output
        validation_error = (
            "The section was empty, too short, contained an "
            "unverified citation, or did not meet the "
            "recommendations completeness requirements."
        )

    raise RuntimeError(
        f"Research report section '{heading}' failed validation "
        f"after {MAX_SECTION_RETRIES + 1} attempts."
    )


async def generate_research_report(
    document_ids: list[str],
    user_id: str,
    report_type: str = "comprehensive",
) -> dict:
    """Generate and save an evidence-validated research report."""

    if not isinstance(document_ids, list) or not document_ids:
        raise ValueError("Select at least one document.")

    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("A valid user ID is required.")

    if any(
        not isinstance(document_id, str) or not document_id.strip()
        for document_id in document_ids
    ):
        raise ValueError("Document IDs must be non-empty strings.")

    document_ids = [
        document_id.strip()
        for document_id in dict.fromkeys(document_ids)
    ]

    if len(document_ids) > 5:
        raise ValueError("A maximum of 5 documents can be analyzed.")

    if report_type not in ALLOWED_REPORT_TYPES:
        raise ValueError("Invalid research report type.")

    document_metadata = []

    # STEP 1: Validate ownership, processing status and topic profiles.
    for document_id in document_ids:
        document = get_document_by_id(document_id, user_id)

        if document is None:
            raise ValueError(
                "A selected document was not found or does not belong to you."
            )

        if document["processing_status"] != "completed":
            raise ValueError(
                f"Document '{document['original_filename']}' "
                "has not finished processing."
            )

        chunks = get_chunks_by_document(document_id)
        profile = build_document_profile(chunks)

        document_metadata.append({
            "document_id": document_id,
            "filename": document["original_filename"],
            "profile": profile,
        })

    # STEP 2: Retrieve evidence independently for each document.
    evidence_by_document = {}

    for document in document_metadata:
        document_id = document["document_id"]

        query = build_document_search_query(
            document["profile"]
        )

        search_results = semantic_search(
            query=query,
            document_id=document_id,
            user_id=user_id,
            top_k=MAX_EVIDENCE_PER_DOCUMENT,
            min_similarity=MIN_SIMILARITY,
        )

        if not search_results:
            raise ValueError(
                f"No sufficiently relevant evidence was found in "
                f"'{document['filename']}'."
            )

        for result in search_results:
            result_document_id = result.get("document_id")

            if (
                result_document_id is not None
                and result_document_id != document_id
            ):
                raise RuntimeError(
                    "Document retrieval returned evidence belonging "
                    "to a different document."
                )

        evidence_by_document[document_id] = search_results

    # STEP 3: Assign unique source IDs and preserve document ownership.
    all_sources = []
    report_documents = []
    source_number = 1

    for document in document_metadata:
        document_id = document["document_id"]
        document_sources = []

        for result in evidence_by_document[document_id]:
            source = {
                "source_id": f"S{source_number}",
                "filename": document["filename"],
                "document_id": document_id,
                "page_number": (
                    result["page_number"]
                    if result.get("page_number") is not None
                    else "Not available"
                ),
                "chunk_index": result["chunk_index"],
                "text": result["text"][:MAX_CHARS_PER_CHUNK],
            }

            source_number += 1
            all_sources.append(source)
            document_sources.append(source)

        report_documents.append({
            "document_id": document_id,
            "filename": document["filename"],
            "profile": document["profile"],
            "sources": document_sources,
        })

    # STEP 4: Analyze each document independently.
    for document in report_documents:
        analysis_prompt = build_document_analysis_prompt(document)

        analysis = await generate_response(
            analysis_prompt,
            num_predict=DOCUMENT_ANALYSIS_TOKENS,
            num_ctx=REPORT_CONTEXT_TOKENS,
        )

        if not analysis or not analysis.strip():
            raise RuntimeError(
                f"The AI generated an empty analysis for "
                f"'{document['filename']}'."
            )

        analysis = validate_document_analysis(
            analysis,
            document["sources"],
        )

        validate_document_citation_ownership(
            analysis,
            document["sources"],
        )

        document["analysis"] = analysis[
            :DOCUMENT_ANALYSIS_MAX_CHARS
        ]

    # STEP 5: Generate and validate each section sequentially.
    assembled_sections = ["# Research Report"]

    for index, heading in enumerate(
        REQUIRED_REPORT_HEADINGS,
        start=1,
    ):
        section_content = await _generate_validated_section(
            heading=heading,
            documents=report_documents,
            sources=all_sources,
            report_type=report_type,
        )

        assembled_sections.append(
            f"## {index}. {heading}\n\n{section_content}"
        )

    report_content = "\n\n".join(assembled_sections)

    # STEP 6: Validate the complete assembled report.
    report_content = validate_report_citations(
        report_content,
        all_sources,
    )

    validate_report_structure(
        report_content,
        all_sources,
    )

    # STEP 7: Add the evidence index and persist the validated report.
    report_content = (
        report_content.rstrip()
        + build_source_index(all_sources)
    )

    report_id = str(uuid.uuid4())

    title = (
        f"Research Report - {report_documents[0]['filename']}"
        if len(report_documents) == 1
        else (
            "Comparative Research Report - "
            f"{len(report_documents)} Documents"
        )
    )

    return save_research_report(
        report_id=report_id,
        user_id=user_id,
        title=title,
        document_ids=document_ids,
        report_type=report_type,
        content=report_content,
    )
