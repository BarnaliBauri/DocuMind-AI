
from app.repositories.chunk_repository import get_chunks_by_document
from app.repositories.embedding_repository import (
    save_embeddings,
    count_embeddings,
    delete_embeddings_by_document,
)
from app.services.embedding_service import (
    generate_embeddings_in_batches,
    MODEL_NAME,
    EMBEDDING_BATCH_SIZE,
)


def generate_and_save_document_embeddings(document_id: str) -> dict:
    """
    Generate and save document embeddings in small batches.

    If any batch fails, remove embeddings already saved for this
    document so that incomplete embedding data is not retained.
    """
    chunks = get_chunks_by_document(document_id)

    if not chunks:
        raise ValueError(
            f"No chunks found for document: {document_id}"
        )

    existing_count = count_embeddings(document_id)

    if existing_count > 0:
        raise ValueError(
            "Embeddings already exist for this document. "
            f"Found: {existing_count}"
        )

    total_chunks = len(chunks)
    embeddings_saved = 0
    dimensions = None

    try:
        for start in range(0, total_chunks, EMBEDDING_BATCH_SIZE):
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

            for vectors in vector_batches:
                if len(vectors) != len(chunk_batch):
                    raise ValueError(
                        "Generated embedding count does not match "
                        "the number of chunks in the batch."
                    )

                if dimensions is None and vectors:
                    dimensions = len(vectors[0])

                embedding_records = []

                for chunk, vector in zip(chunk_batch, vectors):
                    embedding_records.append({
                        "document_id": chunk["document_id"],
                        "chunk_index": chunk["chunk_index"],
                        "embedding": vector,
                        "model_name": MODEL_NAME,
                    })

                saved_count = save_embeddings(embedding_records)

                if saved_count != len(embedding_records):
                    raise ValueError(
                        "Not all embeddings in the batch were saved."
                    )

                embeddings_saved += saved_count

        if embeddings_saved != total_chunks:
            raise ValueError(
                "Total saved embeddings do not match total chunks."
            )

    except Exception:
        # Remove any batches saved before the failure.
        try:
            delete_embeddings_by_document(document_id)
        except Exception:
            # Preserve the original processing error.
            pass

        raise

    return {
        "document_id": document_id,
        "total_chunks": total_chunks,
        "embeddings_saved": embeddings_saved,
        "dimensions": dimensions,
        "model_name": MODEL_NAME,
    }
