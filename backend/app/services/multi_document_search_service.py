
from app.repositories.document_repository import (
    get_all_documents
)

from app.repositories.embedding_repository import (
    get_embeddings_by_document
)

from app.repositories.chunk_repository import (
    get_chunks_by_document
)

from app.services.embedding_service import (
    generate_query_embedding
)

from app.services.similarity_service import (
    cosine_similarity
)


def multi_document_search(
    query: str,
    user_id: str,
    top_k: int = 5,
    min_similarity: float = 0.30,
    document_ids: list[str] | None = None
) -> list[dict]:
    """
    Search completed documents belonging to the authenticated user.

    document_ids=None:
        Search all accessible documents.

    document_ids=[...]:
        Search only the specified accessible documents.
    """

    # 1. Validate inputs.
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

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

    if document_ids is not None:
        if not isinstance(document_ids, list) or not document_ids:
            raise ValueError(
                "document_ids must be a non-empty list when provided."
            )

        if any(
            not isinstance(document_id, str) or not document_id.strip()
            for document_id in document_ids
        ):
            raise ValueError(
                "Every document ID must be a non-empty string."
            )

        # Remove duplicates without changing selection order.
        document_ids = list(dict.fromkeys(document_ids))

    # 2. Retrieve only documents owned by this user.
    documents = get_all_documents(user_id=user_id)

    # 3. Keep completed documents only.
    completed_documents = [
        document
        for document in documents
        if document["processing_status"] == "completed"
    ]

    # 4. Apply optional document selection.
    if document_ids is not None:
        owned_document_ids = {
            document["id"]
            for document in documents
        }

        # Never allow access to documents belonging to another user.
        if not set(document_ids).issubset(owned_document_ids):
            raise ValueError(
                "One or more selected documents are unavailable."
            )

        completed_document_ids = {
            document["id"]
            for document in completed_documents
        }

        if not set(document_ids).issubset(completed_document_ids):
            raise ValueError(
                "One or more selected documents are not fully processed."
            )

        selected_ids = set(document_ids)

        completed_documents = [
            document
            for document in completed_documents
            if document["id"] in selected_ids
        ]

    # 5. Generate query embedding only once.
    query_embedding = generate_query_embedding(query)

    if len(query_embedding) != 384:
        raise ValueError(
            "Query embedding must contain 384 dimensions."
        )

    search_results = []

    # 6. Search each permitted completed document.
    for document in completed_documents:

        document_id = document["id"]

        embeddings = get_embeddings_by_document(
            document_id
        )

        if not embeddings:
            continue

        chunks = get_chunks_by_document(
            document_id
        )

        chunks_by_index = {
            chunk["chunk_index"]: chunk
            for chunk in chunks
        }

        # 7. Compare query with stored embeddings.
        for stored_embedding in embeddings:

            chunk_index = stored_embedding["chunk_index"]

            chunk = chunks_by_index.get(chunk_index)

            if chunk is None:
                continue

            vector = stored_embedding["embedding"]

            if len(vector) != len(query_embedding):
                raise ValueError(
                    f"Embedding dimension mismatch in "
                    f"document {document_id}, "
                    f"chunk {chunk_index}."
                )

            score = cosine_similarity(
                query_embedding,
                vector
            )

            # 8. Filter irrelevant results.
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

    # 9. Rank results across permitted documents.
    search_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    # 10. Return the global top K results.
    return search_results[:top_k]