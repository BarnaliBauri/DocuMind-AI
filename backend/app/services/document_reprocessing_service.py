import tempfile
from pathlib import Path

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import replace_document_chunks

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.embedding_service import generate_embeddings, MODEL_NAME
from app.services.document_storage_service import (
    LOCAL_DOCUMENT_DIR,
    cloud_storage_enabled,
    read_document_file,
)

# Backward-compatible name retained for existing tests and local tooling.
DOCUMENT_STORAGE_DIR = LOCAL_DOCUMENT_DIR


def reprocess_document(document_id: str, user_id: str) -> dict:
    """Re-extract a user's document and atomically replace its chunks."""
    document = get_document_by_id(document_id, user_id)
    if document is None:
        raise ValueError("Document not found or access denied.")

    # Local mode retains the historical filesystem path. This also keeps
    # existing tests and local developer workflows compatible. In cloud mode,
    # retrieve the private object and process it through a temporary file.
    temporary_path = None
    if cloud_storage_enabled():
        content = read_document_file(document["stored_filename"])
        suffix = Path(document["original_filename"]).suffix or ".bin"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_file.write(content)
            temporary_path = Path(temp_file.name)
        file_path = temporary_path
    else:
        file_path = DOCUMENT_STORAGE_DIR / document["stored_filename"]
        if not file_path.is_file():
            raise FileNotFoundError("The original document file was not found.")

    try:
        pages = extract_pages(str(file_path))
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    if not pages or not any(page["text"].strip() for page in pages):
        raise ValueError("No extractable text was found in the document.")

    chunks = create_document_chunks(pages, document_id)
    if not chunks:
        raise ValueError("No document chunks could be generated.")

    texts = [chunk["text"] for chunk in chunks]
    vectors = generate_embeddings(texts)
    if len(vectors) != len(chunks):
        raise ValueError("Generated embedding count does not match chunk count.")

    embeddings = [
        {
            "document_id": document_id,
            "chunk_index": chunk["chunk_index"],
            "embedding": vector,
            "model_name": MODEL_NAME,
        }
        for chunk, vector in zip(chunks, vectors)
    ]

    replaced_count = replace_document_chunks(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
        embeddings=embeddings,
        total_pages=len(pages),
    )

    return {
        "document_id": document_id,
        "filename": document["original_filename"],
        "total_pages": len(pages),
        "total_chunks": replaced_count,
        "processing_status": "completed",
        "message": "Document reprocessed successfully.",
    }
