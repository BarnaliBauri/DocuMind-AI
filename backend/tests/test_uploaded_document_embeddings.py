from app.repositories.embedding_repository import (
    get_embeddings_by_document,
    count_embeddings
)

DOCUMENT_ID = "adca37e4-c620-432a-8b53-0f3a0728ada6"


def test_uploaded_document_embeddings():
    embeddings = get_embeddings_by_document(DOCUMENT_ID)

    total_embeddings = count_embeddings(DOCUMENT_ID)

    print("Total embeddings:", total_embeddings)

    assert total_embeddings == 6
    assert len(embeddings) == 6

    for embedding in embeddings:
        assert len(embedding["embedding"]) == 384
        assert embedding["model_name"] == "BAAI/bge-small-en-v1.5"

    print("All six embeddings verified successfully!")


if __name__ == "__main__":
    test_uploaded_document_embeddings()