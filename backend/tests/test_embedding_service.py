
from app.services.embedding_service import (
    generate_embeddings,
    generate_query_embedding
)


def test_embedding_service():
    # Three sample document chunks
    texts = [
        "BHEL manufactures power generation equipment.",
        "BHEL provides engineering and industrial services.",
        "The company works in the energy and infrastructure sectors."
    ]

    # Generate document embeddings
    embeddings = generate_embeddings(texts)

    print("Document embedding test:")
    print("Number of embeddings:", len(embeddings))
    print("Dimensions per embedding:", len(embeddings[0]))

    # Generate a search query embedding
    query = "What does BHEL manufacture?"

    query_embedding = generate_query_embedding(query)

    print("\nQuery embedding test:")
    print("Query:", query)
    print("Query vector dimensions:", len(query_embedding))

    # Verify expected results
    assert len(embeddings) == 3
    assert all(len(vector) == 384 for vector in embeddings)
    assert len(query_embedding) == 384

    print("\nAll embedding service tests passed!")


if __name__ == "__main__":
    test_embedding_service()