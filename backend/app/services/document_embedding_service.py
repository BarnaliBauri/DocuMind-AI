
from app.repositories.chunk_repository import get_chunks_by_document
from app.repositories.embedding_repository import (
    save_embeddings,
    count_embeddings
)
from app.services.embedding_service import (
    generate_embeddings,
    MODEL_NAME
)


def generate_and_save_document_embeddings(
    document_id: str
) -> dict:
    """
    Generate real embeddings for all chunks of a document
    and save them in the database.
    """

    # 1. Retrieve the document's stored chunks.
    chunks = get_chunks_by_document(document_id)

    if not chunks:
        raise ValueError(
            f"No chunks found for document: {document_id}"
        )

    # 2. Prevent accidental duplicate embedding insertion.
    existing_count = count_embeddings(document_id)

    if existing_count > 0:
        raise ValueError(
            f"Embeddings already exist for this document. "
            f"Found: {existing_count}"
        )

    # 3. Extract the text from each chunk.
    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    # 4. Generate real 384-dimensional vectors.
    vectors = generate_embeddings(texts)

    if len(vectors) != len(chunks):
        raise ValueError(
            "The number of generated embeddings "
            "does not match the number of document chunks."
        )

    # 5. Connect each vector with its original chunk.
    embedding_records = []

    for chunk, vector in zip(chunks, vectors):
        embedding_records.append({
            "document_id": chunk["document_id"],
            "chunk_index": chunk["chunk_index"],
            "embedding": vector,
            "model_name": MODEL_NAME
        })

    # 6. Save all embeddings in the database.
    saved_count = save_embeddings(embedding_records)

    return {
        "document_id": document_id,
        "total_chunks": len(chunks),
        "embeddings_saved": saved_count,
        "dimensions": len(vectors[0]),
        "model_name": MODEL_NAME
    }