
from functools import lru_cache

from fastembed import TextEmbedding


# The embedding model used throughout DocuMind AI
MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def get_embedding_model() -> TextEmbedding:
    """
    Load the embedding model once and reuse it.

    This avoids repeatedly loading the model into memory.
    """
    return TextEmbedding(model_name=MODEL_NAME)


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple document chunks.

    Returns one 384-dimensional vector per text.
    """
    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError("Input texts cannot contain empty strings.")

    model = get_embedding_model()

    embeddings = model.embed(texts)

    return [embedding.tolist() for embedding in embeddings]


def generate_query_embedding(query: str) -> list[float]:
    """
    Generate an embedding for a user's search query.
    """
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    model = get_embedding_model()

    embedding = next(model.query_embed(query))

    return embedding.tolist()