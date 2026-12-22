
from app.repositories.chunk_repository import (
    get_chunks_by_document,
    count_chunks,
)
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
    Generate and save document embeddings incrementally.

    Retrieves a limited number of chunks at a time, generates
    their embeddings, and saves them immediately.

    If processing fails, previously saved embeddings are removed.
    """

    total_chunks = count_chunks(document_id)

    if total_chunks == 0:
        raise ValueError(
            f"No chunks found for document: {document_id}"
        )

    existing_count = count_embeddings(document_id)

    if existing_count > 0:
        raise ValueError(
            "Embeddings already exist for this document. "
            f"Found: {existing_count}"
        )

    embeddings_saved = 0
    dimensions = None

    try:
        for offset in range(
            0,
            total_chunks,
            EMBEDDING_BATCH_SIZE,
        ):
            # Retrieve only one batch of chunks.
            chunk_batch = get_chunks_by_document(
                document_id=document_id,
                limit=EMBEDDING_BATCH_SIZE,
                offset=offset,
            )

            if not chunk_batch:
                raise ValueError(
                    "Unable to retrieve the expected document chunks."
                )

            texts = [
                chunk["text"]
                for chunk in chunk_batch
            ]

            # Generate embeddings for the current batch.
            vector_batches = generate_embeddings_in_batches(
                texts,
                batch_size=EMBEDDING_BATCH_SIZE,
            )

            vectors = next(vector_batches, None)

            if vectors is None:
                raise ValueError(
                    "No embeddings were generated for the current batch."
                )

            if len(vectors) != len(chunk_batch):
                raise ValueError(
                    "Generated embedding count does not match "
                    "the number of chunks."
                )

            if dimensions is None:
                dimensions = len(vectors[0])

            # Prepare records for the current batch only.
            embedding_records = [
                {
                    "document_id": chunk["document_id"],
                    "chunk_index": chunk["chunk_index"],
                    "embedding": vector,
                    "model_name": MODEL_NAME,
                }
                for chunk, vector in zip(chunk_batch, vectors)
            ]

            # Save the current batch.
            saved_count = save_embeddings(embedding_records)

            if saved_count != len(embedding_records):
                raise ValueError(
                    "Not all embeddings in the batch were saved."
                )

            embeddings_saved += saved_count

            # Release references before processing the next batch.
            del vector_batches
            del embedding_records
            del vectors
            del texts
            del chunk_batch

        if embeddings_saved != total_chunks:
            raise ValueError(
                "Total saved embeddings do not match total chunks."
            )

    except Exception:
        # Roll back previously saved batches if processing fails.
        try:
            delete_embeddings_by_document(document_id)
        except Exception:
            pass

        raise

    return {
        "document_id": document_id,
        "total_chunks": total_chunks,
        "embeddings_saved": embeddings_saved,
        "dimensions": dimensions,
        "model_name": MODEL_NAME,
    }
