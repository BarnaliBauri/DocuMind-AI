
from functools import lru_cache
from itertools import islice
from collections.abc import Iterable, Iterator

from fastembed import TextEmbedding


# The embedding model used throughout DocuMind AI.
MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Keep embedding batches small for memory-constrained hosting.
EMBEDDING_BATCH_SIZE = 8


@lru_cache(maxsize=1)
def get_embedding_model() -> TextEmbedding:
    """
    Load the embedding model once and reuse it.
    """
    return TextEmbedding(model_name=MODEL_NAME)


def generate_embeddings_in_batches(
    texts: Iterable[str],
    batch_size: int = EMBEDDING_BATCH_SIZE,
) -> Iterator[list[list[float]]]:
    """
    Generate embeddings incrementally.

    Yields one batch of embedding vectors at a time
    instead of retaining all document embeddings.
    """
    if batch_size < 1:
        raise ValueError("Batch size must be at least 1.")

    model = get_embedding_model()
    text_iterator = iter(texts)

    while True:
        batch_texts = list(islice(text_iterator, batch_size))

        if not batch_texts:
            break

        if any(
            not isinstance(text, str) or not text.strip()
            for text in batch_texts
        ):
            raise ValueError(
                "Input texts cannot contain empty strings."
            )

        embeddings = model.embed(batch_texts)

        batch_vectors = [
            embedding.tolist()
            for embedding in embeddings
        ]

        if len(batch_vectors) != len(batch_texts):
            raise ValueError(
                "Generated embedding count does not match batch size."
            )

        yield batch_vectors


def generate_embeddings(
    texts: list[str],
) -> list[list[float]]:
    """
    Generate embeddings for multiple texts.

    Maintains compatibility with existing callers.
    For large documents, prefer generate_embeddings_in_batches().
    """
    if not texts:
        return []

    vectors = []

    for batch_vectors in generate_embeddings_in_batches(texts):
        vectors.extend(batch_vectors)

    return vectors


def generate_query_embedding(query: str) -> list[float]:
    """
    Generate an embedding for a user's search query.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    model = get_embedding_model()

    embedding = next(model.query_embed(query))

    return embedding.tolist()
