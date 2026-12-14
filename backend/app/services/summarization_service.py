
from typing import Callable

from app.services.llm_service import generate_response


# Process more chunks per LLM call to reduce total inference calls.
CHUNKS_PER_BATCH = 9

SINGLE_SUMMARY_TOKENS = 384
BATCH_SUMMARY_TOKENS = 256
FINAL_SUMMARY_TOKENS = 512


def build_summary_prompt(document_text: str) -> str:
    return f"""
You are DocuMind AI.
Create a useful, structured summary using only the supplied text.

Rules:
1. Never invent facts or use outside knowledge.
2. Preserve important names, numbers and technical terms.
3. Include only information supported by the text.
4. Avoid repetition.
5. Omit sections without supporting information.

Use this Markdown structure:

# Document Overview
A brief overview.

# Key Points
Important information.

# Important Concepts
Important concepts and explanations, if present.

# Main Conclusions
Conclusions or findings, if present.

DOCUMENT TEXT:
{document_text}

STRUCTURED SUMMARY:
""".strip()


def build_batch_prompt(document_text: str) -> str:
    return f"""
You are DocuMind AI.
Summarize these document passages.

Rules:
1. Use only information in the passages.
2. Never invent facts or use outside knowledge.
3. Preserve important names, facts and numbers.
4. Avoid repetition and be concise.
5. Retain important technical details.

DOCUMENT PASSAGES:
{document_text}

BATCH SUMMARY:
""".strip()


async def generate_document_summary(
    chunks: list[dict],
    progress_callback: Callable[[int], None] | None = None
) -> str:

    def report_progress(progress: int) -> None:
        if progress_callback is not None:
            progress_callback(progress)

    if not chunks:
        raise ValueError("No document content is available for summarization.")

    ordered_chunks = sorted(
        chunks,
        key=lambda chunk: chunk["chunk_index"]
    )

    formatted_chunks = []

    for chunk in ordered_chunks:
        page = chunk.get("page_number")
        chunk_index = chunk["chunk_index"]

        source = (
            f"[Chunk {chunk_index}, Page {page}]"
            if page is not None
            else f"[Chunk {chunk_index}]"
        )

        formatted_chunks.append(f"{source}\n{chunk['text']}")

    # Small documents need only one LLM call.
    if len(formatted_chunks) <= CHUNKS_PER_BATCH:
        report_progress(20)

        document_text = "\n\n".join(formatted_chunks)
        prompt = build_summary_prompt(document_text)

        summary = await generate_response(
            prompt,
            num_predict=SINGLE_SUMMARY_TOKENS
        )

        report_progress(95)
        return summary

    # Large documents are summarized in batches.
    total_batches = (
        len(formatted_chunks) + CHUNKS_PER_BATCH - 1
    ) // CHUNKS_PER_BATCH

    batch_summaries = []

    report_progress(10)

    for batch_index, start in enumerate(
        range(0, len(formatted_chunks), CHUNKS_PER_BATCH)
    ):
        batch = formatted_chunks[
            start:start + CHUNKS_PER_BATCH
        ]

        batch_text = "\n\n".join(batch)
        prompt = build_batch_prompt(batch_text)

        batch_summary = await generate_response(
            prompt,
            num_predict=BATCH_SUMMARY_TOKENS
        )

        batch_summaries.append(batch_summary)

        progress = 10 + int(
            ((batch_index + 1) / total_batches) * 65
        )

        report_progress(progress)

    # Combine intermediate summaries into the final result.
    combined_text = "\n\n".join(batch_summaries)
    final_prompt = build_summary_prompt(combined_text)

    report_progress(85)

    final_summary = await generate_response(
        final_prompt,
        num_predict=FINAL_SUMMARY_TOKENS
    )

    report_progress(95)

    return final_summary