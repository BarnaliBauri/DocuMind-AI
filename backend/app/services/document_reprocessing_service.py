
import tempfile
from pathlib import Path
from collections.abc import Iterator

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import (
    replace_document_chunks_in_batches,
)
from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.document_storage_service import read_document_file
from app.services.embedding_service import (
    generate_embeddings_in_batches,
    MODEL_NAME,
    EMBEDDING_BATCH_SIZE,
)


def reprocess_document(
    document_id: str,
    user_id: str,
) -> dict:
    """
    Reprocess a document and atomically replace its chunks
    and embeddings using incremental embedding batches.
    """

    document = get_document_by_id(document_id, user_id)

    if document is None:
        raise ValueError(
            "Document not found or access denied."
        )

    content = read_document_file(
        document["stored_filename"]
    )

    if not content:
        raise ValueError(
            "The stored document file is empty."
        )

    suffix = Path(
        document["original_filename"]
    ).suffix or ".tmp"

    temp_path = None

    try:
        # Create a temporary file for the existing extraction service.
        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False,
        ) as temp_file:

            temp_path = Path(temp_file.name)
            temp_file.write(content)

        del content

        pages = extract_pages(str(temp_path))

        if not pages or not any(
            page["text"].strip()
            for page in pages
        ):
            raise ValueError(
                "No readable text found in the document."
            )

        chunks = create_document_chunks(
            pages,
            document_id,
        )

        if not chunks:
            raise ValueError(
                "No chunks could be generated from the document."
            )

        def create_embedding_batches() -> Iterator[list[dict]]:
            """Generate one batch of embedding records at a time."""

            for start in range(
                0,
                len(chunks),
                EMBEDDING_BATCH_SIZE,
            ):
                chunk_batch = chunks[
                    start:start + EMBEDDING_BATCH_SIZE
                ]

                texts = [
                    chunk["text"]
                    for chunk in chunk_batch
                ]

                vector_batches = generate_embeddings_in_batches(
                    texts,
                    batch_size=EMBEDDING_BATCH_SIZE,
                )

                vectors = next(vector_batches, None)

                if vectors is None:
                    raise ValueError(
                        "No embeddings were generated."
                    )

                if len(vectors) != len(chunk_batch):
                    raise ValueError(
                        "Embedding count does not match chunk count."
                    )

                embedding_records = [
                    {
                        "document_id": document_id,
                        "chunk_index": chunk["chunk_index"],
                        "embedding": vector,
                        "model_name": MODEL_NAME,
                    }
                    for chunk, vector in zip(
                        chunk_batch,
                        vectors,
                    )
                ]

                yield embedding_records

                del embedding_records
                del vectors
                del texts
                del vector_batches
                del chunk_batch

        replaced_count = replace_document_chunks_in_batches(
            document_id=document_id,
            user_id=user_id,
            chunks=chunks,
            embedding_batches=create_embedding_batches(),
            total_pages=len(pages),
        )

        return {
            "document_id": document_id,
            "total_pages": len(pages),
            "total_chunks": replaced_count,
            "embeddings_generated": replaced_count,
            "status": "completed",
            "message": (
                "Document reprocessed successfully."
            ),
        }

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
