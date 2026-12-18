
from typing import Callable

from app.services.llm_service import generate_response


CHUNKS_PER_BATCH = 9

SINGLE_SUMMARY_TOKENS = 384
BATCH_SUMMARY_TOKENS = 256
FINAL_SUMMARY_TOKENS = 512

SUMMARY_CONTEXT_TOKENS = 4096


def _format_chunk(chunk: dict) -> str:
    """Format one passage with its evidence location."""

    page = chunk.get("page_number")
    page_label = str(page) if page is not None else "Unavailable"

    return (
        f"[SOURCE: Page {page_label} | "
        f"Chunk {chunk['chunk_index']}]\n"
        f"{chunk.get('text', '').strip()}"
    )


def build_summary_prompt(document_text: str) -> str:
    return f"""
You are DocuMind AI, a factual document summarization system.

Create a useful, structured summary using ONLY the supplied source passages.

STRICT EVIDENCE RULES:
1. Never invent facts or use outside knowledge.
2. Preserve important names, numbers and technical terms.
3. Include only information supported by the passages.
4. Do not infer missing details.
5. Do not claim the document covers a topic unless the passages establish it.
6. Avoid repetition.
7. Omit sections without supporting information.
8. Keep important qualifications and limitations.
9. Do not turn examples into general conclusions.
10. Preserve source page references for important claims.

Use this Markdown structure:

# Document Overview
A brief overview supported by the source.

# Key Points
Important information, with source page references.

# Important Concepts
Important concepts and explanations, if present.

# Main Conclusions
Conclusions or findings explicitly supported by the source.

If the source does not establish a conclusion, say so rather than inventing one.

SOURCE PASSAGES:
{document_text}

STRUCTURED SUMMARY:
""".strip()


def build_batch_prompt(document_text: str) -> str:
    return f"""
You are DocuMind AI.

Create a compact EVIDENCE NOTE for the supplied document passages.

This is an intermediate processing step, not the final summary.

STRICT RULES:
1. Use only the supplied passages.
2. Preserve important technical terms, names and numerical values.
3. Do not add outside knowledge.
4. Do not infer conclusions that are not explicitly supported.
5. Keep source page and chunk identifiers beside each fact.
6. Preserve important limitations, conditions and qualifications.
7. Do not discard a meaningful fact merely because it appears in an example.
8. Avoid repeating the same fact.
9. If a passage contains no useful factual information, omit it.
10. Never invent source references.

Return concise Markdown using:

## Evidence Notes

- Fact or concept. [Page X, Chunk Y]
- Important name, number or technical detail. [Page X, Chunk Y]

## Explicit Findings
- Findings directly stated in the passages, with source references.

## Limitations and Uncertainties
- Important limitations explicitly mentioned in the passages.

SOURCE PASSAGES:
{document_text}

EVIDENCE NOTE:
""".strip()


def _notify_progress(
    progress_callback: Callable[[int], None] | None,
    progress: int
) -> None:
    if progress_callback is not None:
        progress_callback(progress)


async def generate_document_summary(
    chunks: list[dict],
    progress_callback: Callable[[int], None] | None = None
) -> str:
    if not chunks:
        raise ValueError("No document chunks provided.")

    ordered_chunks = sorted(
        chunks,
        key=lambda item: item["chunk_index"]
    )

    usable_chunks = [
        chunk for chunk in ordered_chunks
        if chunk.get("text", "").strip()
    ]

    if not usable_chunks:
        raise ValueError("The document contains no usable text.")

    formatted_chunks = [
        _format_chunk(chunk)
        for chunk in usable_chunks
    ]

    document_text = "\n\n".join(formatted_chunks)

    _notify_progress(progress_callback, 20)

    # Small documents can be summarized in one evidence-grounded call.
    if len(usable_chunks) <= CHUNKS_PER_BATCH:
        summary = await generate_response(
            prompt=build_summary_prompt(document_text),
            num_predict=SINGLE_SUMMARY_TOKENS,
            num_ctx=SUMMARY_CONTEXT_TOKENS
        )

        _notify_progress(progress_callback, 95)

        if not summary.strip():
            raise ValueError("The AI generated an empty summary.")

        return summary

    # Larger documents are processed in ordered evidence batches.
    evidence_notes = []

    total_batches = (
        len(formatted_chunks) + CHUNKS_PER_BATCH - 1
    ) // CHUNKS_PER_BATCH

    for batch_index in range(total_batches):
        start = batch_index * CHUNKS_PER_BATCH
        end = start + CHUNKS_PER_BATCH

        batch_text = "\n\n".join(
            formatted_chunks[start:end]
        )

        evidence_note = await generate_response(
            prompt=build_batch_prompt(batch_text),
            num_predict=BATCH_SUMMARY_TOKENS,
            num_ctx=SUMMARY_CONTEXT_TOKENS
        )

        if not evidence_note.strip():
            raise ValueError(
                f"The AI generated an empty evidence note "
                f"for batch {batch_index + 1}."
            )

        evidence_notes.append(
            f"## Evidence Batch {batch_index + 1}\n"
            f"{evidence_note}"
        )

        progress = 20 + int(
            55 * (batch_index + 1) / total_batches
        )

        _notify_progress(progress_callback, progress)

    _notify_progress(progress_callback, 85)

    combined_evidence = "\n\n".join(evidence_notes)

    final_prompt = f"""
You are DocuMind AI.

Create the final structured document summary using ONLY the
evidence notes supplied below.

The evidence notes were generated from the document in its
original order.

STRICT RULES:
1. Do not introduce facts absent from the evidence notes.
2. Do not use outside knowledge.
3. Preserve important names, technical terms and numbers.
4. Preserve source page references when available.
5. Do not claim two ideas are related unless the evidence establishes it.
6. Do not invent document objectives, conclusions or recommendations.
7. Avoid duplicate points.
8. Preserve important limitations and qualifications.
9. If evidence is insufficient for a section, omit that section.
10. Do not invent citations or source locations.

Use this Markdown structure:

# Document Overview

# Key Points

# Important Concepts

# Main Conclusions

Only include sections supported by the evidence notes.

EVIDENCE NOTES:
{combined_evidence}

FINAL STRUCTURED SUMMARY:
""".strip()

    final_summary = await generate_response(
        prompt=final_prompt,
        num_predict=FINAL_SUMMARY_TOKENS,
        num_ctx=SUMMARY_CONTEXT_TOKENS
    )

    _notify_progress(progress_callback, 95)

    if not final_summary.strip():
        raise ValueError("The AI generated an empty final summary.")

    return final_summary