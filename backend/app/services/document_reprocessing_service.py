
import tempfile
from pathlib import Path

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import replace_document_chunks

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.document_storage_service import read_document_file
from app.services.embedding_service import (
    generate_embeddings_in_batches,
    MODEL_NAME,
    EMBEDDING_BATCH_SIZE,
)


def reprocess_document(document_id: str, user_id: str) -> dict:
    """
    Re-extract an existing document and replace its chunks
    and embeddings without changing its document ID.

    Supports both local storage and Supabase Storage.

    Existing chunks and embeddings remain intact if the
    replacement transaction fails.
    """

    # 1. Retrieve the document and verify ownership.
    document = get_document_by_id(document_id, user_id)

    if document is None:
        raise ValueError("Document not found or access denied.")

    # 2. Retrieve the original document through the storage service.
    content = read_document_file(document["stored_filename"])

    if not content:
        raise ValueError("The original document file is empty.")

    # 3. Temporarily write the document for text extraction.
    with tempfile.NamedTemporaryFile(
        suffix=Path(document["original_filename"]).suffix,
        delete=False,
    ) as temp_file:
        temp_path = Path(temp_file.name)
        temp_file.write(content)

    try:
        # 4. Extract fresh page content.
        pages = extract_pages(str(temp_path))

        if not pages or not any(
            page["text"].strip() for page in pages
        ):
            raise ValueError(
                "No extractable text was found in the document."
            )

        # 5. Generate fresh document chunks.
        chunks = create_document_chunks(
            pages,
            document_id,
        )

        if not chunks:
            raise ValueError(
                "No document chunks could be generated."
            )

        # 6. Generate embeddings in small batches.
        # Keep the records for the atomic replacement transaction.
        embeddings = []

        for start in range(
            0,
            len(chunks),
            EMBEDDING_BATCH_SIZE,
        ):
            chunk_batch = chunks[
                start:start + EMBEDDING_BATCH_SIZE
            ]

            texts = [
                chunk["text"] for chunk in chunk_batch
            ]

            vectors = list(
                generate_embeddings_in_batches(
                    texts,
                    batch_size=EMBEDDING_BATCH_SIZE,
                )
            )

            if len(vectors) != 1:
                raise ValueError(
                    "Unexpected embedding batch count."
                )

            batch_vectors = vectors[0]

            if len(batch_vectors) != len(chunk_batch):
                raise ValueError(
                    "Generated embedding count does not match "
                    "the number of chunks."
                )

            for chunk, vector in zip(
                chunk_batch,
                batch_vectors,
            ):
                embeddings.append({
                    "document_id": document_id,
                    "chunk_index": chunk["chunk_index"],
                    "embedding": vector,
                    "model_name": MODEL_NAME,
                })

            del vectors
            del batch_vectors
            del texts
            del chunk_batch

        if len(embeddings) != len(chunks):
            raise ValueError(
                "Total embedding count does not match chunk count."
            )

        # 7. Atomically replace chunks, embeddings and metadata.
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

    finally:
        # Always remove the temporary document.
        temp_path.unlink(missing_ok=True)
