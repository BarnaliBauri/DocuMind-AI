
def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[str]:

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size."
        )

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        start = end - chunk_overlap

    return chunks


def create_document_chunks(
    pages: list[dict],
    document_id: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[dict]:
    """
    Create chunks while preserving document and page metadata.
    """

    document_chunks = []
    chunk_index = 0

    for page in pages:
        page_text = page["text"]
        page_number = page["page_number"]

        chunks = chunk_text(
            page_text,
            chunk_size,
            chunk_overlap
        )

        for chunk in chunks:
            document_chunks.append({
                "document_id": document_id,
                "chunk_index": chunk_index,
                "page_number": page_number,
                "text": chunk
            })

            chunk_index += 1

    return document_chunks
