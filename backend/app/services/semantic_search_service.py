
from app.repositories.embedding_repository import (
    get_embeddings_by_document
)

from app.repositories.chunk_repository import (
    get_chunks_by_document
)

from app.repositories.document_repository import (
    get_document_by_id
)

from app.services.embedding_service import (
    generate_query_embedding
)

from app.services.similarity_service import (
    cosine_similarity
)


def semantic_search(
    query: str,
    document_id: str,
    user_id: str,
    top_k: int = 5,
    min_similarity: float = 0.30
) -> list[dict]:
    """
    Search a document using semantic similarity.

    Only the document owner can search its contents.
    """

    # 1. Validate inputs.
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not document_id or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if not user_id:
        raise ValueError("User ID is required.")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")

    if not isinstance(min_similarity, (int, float)):
        raise ValueError("min_similarity must be a number.")

    if not 0.0 <= min_similarity <= 1.0:
        raise ValueError(
            "min_similarity must be between 0 and 1."
        )

    # 2. Verify document ownership.
    document = get_document_by_id(
        document_id,
        user_id
    )

    if document is None:
        raise ValueError("Document not found.")

    if document["processing_status"] != "completed":
        raise ValueError("Document is not ready for searching.")

    # 3. Generate query embedding.
    query_embedding = generate_query_embedding(query)

    if len(query_embedding) != 384:
        raise ValueError(
            "Query embedding must contain 384 dimensions."
        )

    # 4. Retrieve document embeddings.
    stored_embeddings = get_embeddings_by_document(
        document_id
    )

    if not stored_embeddings:
        return []

    # 5. Retrieve original document chunks.
    chunks = get_chunks_by_document(document_id)

    chunks_by_index = {
        chunk["chunk_index"]: chunk
        for chunk in chunks
    }

    # 6. Compare query against stored embeddings.
    search_results = []

    for stored_embedding in stored_embeddings:

        chunk_index = stored_embedding["chunk_index"]

        chunk = chunks_by_index.get(chunk_index)

        if chunk is None:
            continue

        vector = stored_embedding["embedding"]

        if len(vector) != len(query_embedding):
            raise ValueError(
                f"Embedding dimension mismatch at chunk {chunk_index}."
            )

        score = cosine_similarity(
            query_embedding,
            vector
        )

        # 7. Filter low-similarity results.
        if score < min_similarity:
            continue

        search_results.append({
            "document_id": document_id,
            "document_name": document["original_filename"],
            "chunk_index": chunk_index,
            "page_number": chunk["page_number"],
            "text": chunk["text"],
            "similarity_score": score
        })

    # 8. Sort by highest similarity.
    search_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    # 9. Return only the requested number of results.
    return search_results[:top_k]