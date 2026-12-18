
from pathlib import Path

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import replace_document_chunks

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.embedding_service import generate_embeddings, MODEL_NAME


# Physical location where uploaded documents are stored.
BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENT_STORAGE_DIR = BACKEND_DIR / "storage" / "documents"


def reprocess_document(document_id: str, user_id: str) -> dict:
    """
    Re-extract a user's existing document and replace its
    chunks and embeddings without changing its document ID.

    Existing chunks and embeddings remain intact if the
    replacement transaction fails.
    """

    # 1. Retrieve the document and verify ownership.
    document = get_document_by_id(document_id, user_id)

    if document is None:
        raise ValueError("Document not found or access denied.")

    # 2. Locate the original uploaded file.
    file_path = DOCUMENT_STORAGE_DIR / document["stored_filename"]

    if not file_path.is_file():
        raise FileNotFoundError("The original document file was not found.")

    # 3. Extract fresh page content.
    pages = extract_pages(str(file_path))

    if not pages or not any(page["text"].strip() for page in pages):
        raise ValueError("No extractable text was found in the document.")

    # 4. Generate fresh chunks.
    chunks = create_document_chunks(
        pages,
        document_id
    )

    if not chunks:
        raise ValueError("No document chunks could be generated.")

    # 5. Generate embeddings from the new chunk text.
    texts = [chunk["text"] for chunk in chunks]

    vectors = generate_embeddings(texts)

    if len(vectors) != len(chunks):
        raise ValueError("Generated embedding count does not match chunk count.")

    # 6. Prepare embedding records for database storage.
    embeddings = [
        {
            "document_id": document_id,
            "chunk_index": chunk["chunk_index"],
            "embedding": vector,
            "model_name": MODEL_NAME
        }
        for chunk, vector in zip(chunks, vectors)
    ]

    # 7. Atomically replace chunks, embeddings and metadata.
    replaced_count = replace_document_chunks(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
        embeddings=embeddings,
        total_pages=len(pages)
    )

    return {
        "document_id": document_id,
        "filename": document["original_filename"],
        "total_pages": len(pages),
        "total_chunks": replaced_count,
        "processing_status": "completed",
        "message": "Document reprocessed successfully."
    }