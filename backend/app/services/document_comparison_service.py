
from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


CHUNKS_PER_BATCH = 6
MAX_CHARS_PER_CHUNK = 900

EVIDENCE_BATCH_TOKENS = 384
FINAL_COMPARISON_TOKENS = 600
COMPARISON_CONTEXT_TOKENS = 4096


def _select_representative_chunks(chunks: list[dict]) -> list[dict]:
    """
    Return every chunk in document order.

    Kept under the existing helper name for compatibility.
    No representative sampling is performed.
    """

    return sorted(
        chunks or [],
        key=lambda item: item["chunk_index"]
    )


def _format_document(document: dict, chunks: list[dict]) -> str:
    """Format document passages with traceable evidence identifiers."""

    sections = [
        f"DOCUMENT: {document['original_filename']}",
        ""
    ]

    for chunk in chunks:
        text = chunk.get("text", "").strip()

        if not text:
            continue

        page = chunk.get("page_number")
        page_label = str(page) if page is not None else "Unavailable"

        sections.append(
            f"[SOURCE: {document['original_filename']} | "
            f"PAGE: {page_label} | "
            f"CHUNK: {chunk['chunk_index']}]\n"
            f"{text[:MAX_CHARS_PER_CHUNK]}"
        )

    return "\n\n".join(sections)


def _build_evidence_prompt(
    document_name: str,
    document_content: str
) -> str:
    """Create a focused evidence extraction prompt."""

    return f"""
You are DocuMind AI, preparing evidence for a document comparison.

Analyze the supplied passages from this ONE document.

DOCUMENT NAME:
{document_name}

SOURCE PASSAGES:
{document_content}

Produce compact evidence notes using these sections:

## Main Topics
Important subjects explicitly discussed.

## Key Facts
Important facts, definitions, methods, findings and technical details.

## Important Names and Values
Relevant names, organizations, technologies and numerical values.

## Scope and Limitations
The document's stated scope, conditions and limitations.

STRICT RULES:
- Use only the supplied passages.
- Preserve exact source identifiers.
- Cite each important fact using:
  [filename, Page X, Chunk Y]
- Do not invent relationships, conclusions or context.
- Do not treat an example as a general rule.
- Preserve important qualifications and numerical values.
- Do not infer the document's purpose if it is not established.
- Do not claim that missing information proves something does not exist.
- Avoid duplicate observations.
- Keep the notes concise but preserve meaningful information.
- Return Markdown only.

EVIDENCE NOTES:
""".strip()


def _build_comparison_prompt(
    first_name: str,
    second_name: str,
    first_evidence: str,
    second_evidence: str
) -> str:
    """Build the final comparison using evidence from both documents."""

    return f"""
You are DocuMind AI, an evidence-focused document comparison analyst.

Compare the two documents using ONLY the evidence notes supplied below.

DOCUMENT 1:
{first_name}

DOCUMENT 1 EVIDENCE:
{first_evidence}

DOCUMENT 2:
{second_name}

DOCUMENT 2 EVIDENCE:
{second_evidence}

Produce the report using exactly these sections:

# Document Comparison

## 1. Overview
Describe the subject, purpose and scope of each document separately.
Do not confuse an application's features with the concepts discussed
inside a document.

## 2. Similarities
Identify only similarities directly supported by BOTH documents.
Every similarity must cite evidence from both documents.
If no meaningful similarity is established, say so explicitly.

## 3. Key Differences
Explain differences in subject, purpose, scope, methods or findings.
Support important claims with evidence from the relevant document.
Do not treat unrelated subjects as contradictory findings.

## 4. Important Findings
Summarize important information from each document separately.
Do not attribute findings from one document to the other.

## 5. Comparative Analysis
Explain whether the documents complement, extend, overlap or contradict
each other.
Only report a contradiction when both documents make incompatible
claims about the same subject.
If evidence is insufficient, state that clearly.

## 6. Conclusion
Give a balanced conclusion describing what the documents have in common
and where their subjects or purposes differ.

STRICT EVIDENCE RULES:
- Use only the supplied evidence notes.
- Do not use outside knowledge.
- Cite claims using this exact format:
  [filename, Page X, Chunk Y]
- Similarity claims must cite evidence from BOTH documents.
- A difference may cite evidence from one or both documents.
- Never invent page numbers, chunk numbers, quotations or findings.
- Never invent a similarity just to fill a section.
- Never invent a contradiction.
- Do not describe missing information as proof that something does not exist.
- If a topic is not established, say:
  "Not established by the supplied evidence."
- Refer to documents by their actual filenames.
- Avoid repeating the same observation.
- Acknowledge limitations in the supplied evidence.
- Keep the report concise, specific and readable.

FINAL COMPARISON:
""".strip()


async def _generate_document_evidence(
    document: dict,
    chunks: list[dict]
) -> str:
    """Analyze all document chunks in controlled batches."""

    ordered_chunks = _select_representative_chunks(chunks)

    usable_chunks = [
        chunk for chunk in ordered_chunks
        if chunk.get("text", "").strip()
    ]

    if not usable_chunks:
        raise ValueError(
            f"No usable text found in "
            f"'{document['original_filename']}'."
        )

    evidence_batches = []

    total_batches = (
        len(usable_chunks) + CHUNKS_PER_BATCH - 1
    ) // CHUNKS_PER_BATCH

    for batch_index in range(total_batches):
        start = batch_index * CHUNKS_PER_BATCH
        end = start + CHUNKS_PER_BATCH

        batch_chunks = usable_chunks[start:end]

        document_content = _format_document(
            document,
            batch_chunks
        )

        prompt = _build_evidence_prompt(
            document_name=document["original_filename"],
            document_content=document_content
        )

        evidence = await generate_response(
            prompt=prompt,
            num_predict=EVIDENCE_BATCH_TOKENS,
            num_ctx=COMPARISON_CONTEXT_TOKENS
        )

        if not evidence or not evidence.strip():
            raise ValueError(
                f"The AI generated empty evidence for "
                f"'{document['original_filename']}', "
                f"batch {batch_index + 1}."
            )

        evidence_batches.append(
            f"## Evidence Batch {batch_index + 1}\n"
            f"{evidence.strip()}"
        )

    return "\n\n".join(evidence_batches)


async def compare_documents(
    document_ids: list[str],
    user_id: str
) -> dict:
    """
    Compare two completed documents owned by the authenticated user.

    All usable document chunks are analyzed in controlled batches.
    """

    if len(document_ids) != 2:
        raise ValueError("Exactly two documents must be selected.")

    if document_ids[0] == document_ids[1]:
        raise ValueError("Please select two different documents.")

    documents = []

    for document_id in document_ids:
        document = get_document_by_id(
            document_id=document_id,
            user_id=user_id
        )

        if document is None:
            raise ValueError(
                "One or both documents are unavailable."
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

        ordered_chunks = _select_representative_chunks(chunks)

        usable_chunks = [
            chunk for chunk in ordered_chunks
            if chunk.get("text", "").strip()
        ]

        if not usable_chunks:
            raise ValueError(
                f"No usable text found in "
                f"'{document['original_filename']}'."
            )

        documents.append({
            "metadata": document,
            "chunks": usable_chunks
        })

    first = documents[0]
    second = documents[1]

    # Analyze each document independently before comparing them.
    first_evidence = await _generate_document_evidence(
        first["metadata"],
        first["chunks"]
    )

    second_evidence = await _generate_document_evidence(
        second["metadata"],
        second["chunks"]
    )

    comparison_prompt = _build_comparison_prompt(
        first_name=first["metadata"]["original_filename"],
        second_name=second["metadata"]["original_filename"],
        first_evidence=first_evidence,
        second_evidence=second_evidence
    )

    comparison = await generate_response(
        prompt=comparison_prompt,
        num_predict=FINAL_COMPARISON_TOKENS,
        num_ctx=COMPARISON_CONTEXT_TOKENS
    )

    if not comparison or not comparison.strip():
        raise ValueError(
            "The AI model returned an empty comparison."
        )

    return {
        "documents": [
            {
                "document_id": item["metadata"]["id"],
                "document_name": item["metadata"]["original_filename"],
                "pages": item["metadata"]["total_pages"]
            }
            for item in documents
        ],
        "comparison": comparison.strip(),
        "analyzed_chunks": sum(
            len(item["chunks"]) for item in documents
        )
    }