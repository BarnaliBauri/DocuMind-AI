
import re
from collections import Counter
from math import sqrt


STOP_WORDS = {
    "the", "is", "are", "was", "were", "a", "an", "and",
    "or", "but", "in", "on", "at", "to", "of", "for",
    "with", "by", "as", "from", "that", "this", "these",
    "those", "it", "its", "be", "been", "being", "has",
    "have", "had", "do", "does", "did", "can", "could",
    "will", "would", "should", "may", "might", "we",
    "they", "their", "them", "he", "she", "his", "her",
    "you", "your", "i", "our", "not", "if", "than",
    "then", "also", "such", "into", "about", "which",
    "what", "when", "where", "who", "how", "why"
}


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


def reconstruct_document_text(chunks: list[dict]) -> str:
    """Reconstruct document text while removing overlapping chunks."""

    ordered_chunks = sorted(
        chunks,
        key=lambda chunk: chunk["chunk_index"]
    )

    combined = ""

    for chunk in ordered_chunks:
        current = chunk.get("text", "").strip()

        if not current:
            continue

        if not combined:
            combined = current
            continue

        max_overlap = min(len(combined), len(current), 1000)
        overlap = 0

        for size in range(max_overlap, 0, -1):
            if combined[-size:] == current[:size]:
                overlap = size
                break

        if overlap:
            combined += current[overlap:]
        else:
            combined += "\n" + current

    return combined


def clean_document_text(text: str) -> str:
    """Remove generic PDF extraction noise and normalize text."""

    # Remove contact/footer lines containing email addresses.
    lines = text.splitlines()
    cleaned_lines = [
        line for line in lines
        if not EMAIL_PATTERN.search(line)
    ]
    text = "\n".join(cleaned_lines)

    # Repair words split across PDF line endings.
    text = re.sub(
        r"([A-Za-z]+)-[ \t]*\n[ \t]*([a-z]+)",
        r"\1\2",
        text
    )

    # Remove common Unicode bullets and PDF private-use bullets.
    text = re.sub(
        r"[\uf0b7\u2022\u25aa\u25ab\u25cf\u25cb\u25a0\u25a1\u25c6\u25ba]",
        " ",
        text
    )

    # Remove common malformed PDF encoding artifacts.
    text = re.sub(
        r"(?:ï‚·|â€¢|â–ª|â—¦|Ã¢â‚¬Â¢|Ã¯â€šÂ·)",
        " ",
        text
    )

    # Remove control characters while preserving whitespace.
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    text = re.sub(r"\s+", " ", text)

    # Remove Markdown heading and list markers.
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"(?<!\w)[*]\s*", "", text)

    return text.strip()


def extract_sentences(text: str) -> list[str]:
    """Extract clean, unique sentences from document text."""

    text = re.sub(
        r"```.*?```",
        " ",
        text,
        flags=re.DOTALL
    )

    text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    text = clean_document_text(text)

    raw_sentences = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    unique_sentences = []
    seen = set()

    for sentence in raw_sentences:
        sentence = sentence.strip(" -•")

        words = sentence.split()

        if len(words) < 5:
            continue

        normalized = re.sub(
            r"[^a-z0-9]+",
            "",
            sentence.lower()
        )

        if normalized in seen:
            continue

        seen.add(normalized)
        unique_sentences.append(sentence)

    return unique_sentences


def tokenize(text: str) -> list[str]:
    """Extract meaningful words from a sentence."""

    words = re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9+#.-]*\b",
        text.lower()
    )

    return [
        word
        for word in words
        if len(word) > 2 and word not in STOP_WORDS
    ]


def generate_instant_summary(
    chunks: list[dict],
    max_sentences: int = 8
) -> str:
    """Generate a lightweight extractive summary without an LLM."""

    if not chunks:
        raise ValueError("No document content is available.")

    if max_sentences < 1:
        raise ValueError("max_sentences must be at least 1.")

    document_text = reconstruct_document_text(chunks)
    sentences = extract_sentences(document_text)

    if not sentences:
        raise ValueError(
            "Not enough readable content to generate an instant summary."
        )

    if len(sentences) <= max_sentences:
        selected = sentences
    else:
        all_words = []

        for sentence in sentences:
            all_words.extend(tokenize(sentence))

        word_frequencies = Counter(all_words)
        scored_sentences = []

        for index, sentence in enumerate(sentences):
            words = tokenize(sentence)

            if not words:
                continue

            score = sum(
                word_frequencies[word]
                for word in words
            )

            score /= sqrt(len(words))

            if index < max(1, len(sentences) // 5):
                score *= 1.15

            scored_sentences.append(
                (score, index, sentence)
            )

        top_sentences = sorted(
            scored_sentences,
            key=lambda item: item[0],
            reverse=True
        )[:max_sentences]

        selected_indices = sorted(
            item[1] for item in top_sentences
        )

        selected = [
            sentences[index]
            for index in selected_indices
        ]

    summary = "\n".join(
        f"- {sentence}"
        for sentence in selected
    )

    return (
        "# Instant Summary\n\n"
        "The following key sentences are extracted directly "
        "from your document.\n\n"
        f"{summary}"
    )