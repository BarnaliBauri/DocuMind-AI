
from app.repositories.chunk_repository import (
    get_chunks_by_document,
    count_chunks
)

DOCUMENT_ID = "800fde1f-358b-4953-b433-aaea412406ed"


def test_saved_chunks():

    # Retrieve all chunks from SQLite
    chunks = get_chunks_by_document(DOCUMENT_ID)

    # Count stored chunks
    total = count_chunks(DOCUMENT_ID)

    print(f"Document ID: {DOCUMENT_ID}")
    print(f"Total chunks in database: {total}")

    # Display the first chunk
    if chunks:
        print("\nFirst stored chunk:")
        print(f"Chunk index: {chunks[0]['chunk_index']}")
        print(f"Page number: {chunks[0]['page_number']}")
        print(f"Text preview: {chunks[0]['text'][:300]}")

    # Verify database records
    assert total == 36
    assert len(chunks) == 36
    assert all(chunk["text"].strip() for chunk in chunks)

    print("\nDatabase verification successful!")


if __name__ == "__main__":
    test_saved_chunks()
