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
    Search one document using semantic similarity.

    Only the document owner can search its contents.
    """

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
        raise ValueError("min_similarity must be between 0 and 1.")

    document = get_document_by_id(document_id, user_id)

    if document is None:
        raise ValueError("Document not found.")

    if document["processing_status"] != "completed":
        raise ValueError("Document is not ready for searching.")

    query_embedding = generate_query_embedding(query)

    if len(query_embedding) != 384:
        raise ValueError(
            "Query embedding must contain 384 dimensions."
        )

    stored_embeddings = get_embeddings_by_document(document_id)

    if not stored_embeddings:
        return []

    chunks = get_chunks_by_document(document_id)

    chunks_by_index = {
        chunk["chunk_index"]: chunk
        for chunk in chunks
    }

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

        score = cosine_similarity(query_embedding, vector)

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

    search_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return search_results[:top_k]


def multi_document_semantic_search(
    query: str,
    document_ids: list[str],
    user_id: str,
    top_k_per_document: int = 3,
    total_top_k: int = 15,
    min_similarity: float = 0.30
) -> list[dict]:
    """
    Retrieve evidence independently from multiple owned documents.

    Each document is searched separately through semantic_search(),
    preserving its ownership and processing-status validation.

    Results are selected in balanced rounds across documents, then
    sorted by similarity. Duplicate references to the same chunk
    within a document are discarded.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not user_id:
        raise ValueError("User ID is required.")

    if not isinstance(document_ids, list) or not document_ids:
        raise ValueError("At least one document ID is required.")

    if any(
        not isinstance(document_id, str) or not document_id.strip()
        for document_id in document_ids
    ):
        raise ValueError("Every document ID must be a non-empty string.")

    if (
        not isinstance(top_k_per_document, int)
        or isinstance(top_k_per_document, bool)
        or top_k_per_document <= 0
    ):
        raise ValueError(
            "top_k_per_document must be a positive integer."
        )

    if (
        not isinstance(total_top_k, int)
        or isinstance(total_top_k, bool)
        or total_top_k <= 0
    ):
        raise ValueError("total_top_k must be a positive integer.")

    if not isinstance(min_similarity, (int, float)):
        raise ValueError("min_similarity must be a number.")

    if not 0.0 <= min_similarity <= 1.0:
        raise ValueError(
            "min_similarity must be between 0 and 1."
        )

    # Preserve selection order while removing duplicate document IDs.
    unique_document_ids = list(dict.fromkeys(document_ids))

    results_by_document = []

    for document_id in unique_document_ids:
        results = semantic_search(
            query=query,
            document_id=document_id,
            user_id=user_id,
            top_k=top_k_per_document,
            min_similarity=min_similarity,
        )

        # Avoid duplicate references to the same source chunk.
        unique_results = []
        seen_chunks = set()

        for result in results:
            chunk_reference = (
                result["document_id"],
                result["chunk_index"],
            )

            if chunk_reference in seen_chunks:
                continue

            seen_chunks.add(chunk_reference)
            unique_results.append(result)

        results_by_document.append(unique_results)

    # Select evidence in rounds so one document cannot occupy
    # every available result slot.
    combined_results = []
    round_index = 0

    while len(combined_results) < total_top_k:
        added_in_round = False

        for document_results in results_by_document:
            if round_index < len(document_results):
                combined_results.append(
                    document_results[round_index]
                )
                added_in_round = True

                if len(combined_results) >= total_top_k:
                    break

        if not added_in_round:
            break

        round_index += 1

    combined_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return combined_results