
from pathlib import Path

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks


PDF_PATH = Path(
    "backend/storage/documents/33068eea-242a-4d10-8a85-caa7630614f1.pdf"
)

DOCUMENT_ID = "33068eea-242a-4d10-8a85-caa7630614f1"


def test_page_aware_chunking():

    pages = extract_pages(str(PDF_PATH))

    chunks = create_document_chunks(
        pages=pages,
        document_id=DOCUMENT_ID,
        chunk_size=1000,
        chunk_overlap=200
    )

    assert len(chunks) > 0

    for chunk in chunks:
        assert chunk["document_id"] == DOCUMENT_ID
        assert isinstance(chunk["chunk_index"], int)
        assert chunk["page_number"] is not None
        assert chunk["text"].strip()

    print("\nTotal pages:", len(pages))
    print("Total chunks:", len(chunks))

    print("\nFirst chunk:")
    print(chunks[0])

    print("\nLast chunk metadata:")
    print({
        "document_id": chunks[-1]["document_id"],
        "chunk_index": chunks[-1]["chunk_index"],
        "page_number": chunks[-1]["page_number"],
        "text_length": len(chunks[-1]["text"])
    })


if __name__ == "__main__":
    test_page_aware_chunking()


