
from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


MAX_CHUNKS_PER_DOCUMENT = 4
MAX_CHARS_PER_CHUNK = 700


def _select_representative_chunks(chunks: list[dict]) -> list[dict]:
    """Select passages distributed across the document."""

    if not chunks:
        return []

    chunks = sorted(chunks, key=lambda item: item["chunk_index"])

    if len(chunks) <= MAX_CHUNKS_PER_DOCUMENT:
        return chunks

    last_index = len(chunks) - 1

    selected_indices = {
        round(
            position * last_index / (MAX_CHUNKS_PER_DOCUMENT - 1)
        )
        for position in range(MAX_CHUNKS_PER_DOCUMENT)
    }

    return [chunks[index] for index in sorted(selected_indices)]


def _format_document(document: dict, chunks: list[dict]) -> str:
    """Format selected document passages for the comparison prompt."""

    sections = [
        f"DOCUMENT: {document['original_filename']}",
        ""
    ]

    for chunk in chunks:
        text = chunk["text"].strip()

        if not text:
            continue

        sections.append(
            f"Page {chunk['page_number']} | "
            f"Chunk {chunk['chunk_index']}\n"
            f"{text[:MAX_CHARS_PER_CHUNK]}"
        )

    return "\n\n".join(sections)


async def compare_documents(
    document_ids: list[str],
    user_id: str
) -> dict:
    """
    Compare two completed documents owned by the authenticated user.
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

        selected_chunks = _select_representative_chunks(chunks)

        documents.append({
            "metadata": document,
            "chunks": selected_chunks
        })

    first = documents[0]
    second = documents[1]

    first_content = _format_document(
        first["metadata"],
        first["chunks"]
    )

    second_content = _format_document(
        second["metadata"],
        second["chunks"]
    )

    prompt = f"""
You are DocuMind AI, an expert research document analyst.

Compare the following two documents using ONLY the supplied content.

DOCUMENT 1:
{first_content}

DOCUMENT 2:
{second_content}

Produce a clear, accurate comparison using these sections:

# Document Comparison

## 1. Overview
Explain the main subject and purpose of each document.

## 2. Similarities
Identify important shared topics, concepts, methods, or findings.

## 3. Key Differences
Explain the significant differences between the documents.

## 4. Important Findings
Summarize the most important findings from each document separately.

## 5. Comparative Analysis
Explain which topics or findings complement, contradict, or extend
each other. Do not invent contradictions.

## 6. Conclusion
Provide a balanced final comparison.

RULES:
- Use clear headings and bullet points.
- Be specific and informative.
- Never invent facts, statistics, or citations.
- Distinguish missing information from contradictory information.
- If the supplied passages are insufficient to establish a point,
  explicitly say so.
- Refer to the documents by their filenames.
- Keep the comparison focused and readable.
"""

    comparison = await generate_response(
        prompt=prompt,
        num_predict=600
    )

    if not comparison or not comparison.strip():
        raise ValueError("The AI model returned an empty comparison.")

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