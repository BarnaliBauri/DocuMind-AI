
from pathlib import Path

from app.services.document_service import extract_text
from app.services.chunking_service import chunk_text


PDF_PATH = Path(
    "backend/storage/documents/33068eea-242a-4d10-8a85-caa7630614f1.pdf"
)


def test_document_chunking():
    # Step 1: Extract PDF text
    text = extract_text(str(PDF_PATH))

    # Step 2: Split extracted text into chunks
    chunks = chunk_text(
        text,
        chunk_size=1000,
        chunk_overlap=200
    )

    # Step 3: Validate results
    assert len(chunks) > 0
    assert all(len(chunk) <= 1000 for chunk in chunks)
    assert all(chunk.strip() for chunk in chunks)

    print("\nDocument length:", len(text))
    print("Total chunks:", len(chunks))
    print("First chunk length:", len(chunks[0]))

    print("\nFirst chunk preview:")
    print(chunks[0][:500])

    print("\nSecond chunk preview:")
    if len(chunks) > 1:
        print(chunks[1][:500])


if __name__ == "__main__":
    test_document_chunking()


