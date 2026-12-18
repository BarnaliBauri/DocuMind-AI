
import pytest

from app.services.instant_summary_service import (
    extract_sentences,
    generate_instant_summary,
)


def test_extract_sentences():
    text = (
        "Object-oriented programming uses classes and objects. "
        "Inheritance allows classes to reuse existing behavior."
    )

    sentences = extract_sentences(text)

    assert len(sentences) == 2
    assert "classes and objects" in sentences[0]


def test_instant_summary_generates_output():
    chunks = [
        {
            "chunk_index": 0,
            "text": (
                "Object-oriented programming uses classes and objects. "
                "Inheritance allows classes to reuse existing behavior. "
                "Polymorphism allows objects to take different forms. "
                "Encapsulation protects data inside an object. "
                "Abstraction hides unnecessary implementation details. "
                "Java supports single inheritance through classes. "
                "Multiple inheritance can introduce ambiguity."
            ),
        }
    ]

    summary = generate_instant_summary(chunks)

    assert "# Instant Summary" in summary
    assert "classes and objects" in summary
    assert summary.count("- ") <= 8


def test_instant_summary_preserves_original_order():
    chunks = [
        {
            "chunk_index": 1,
            "text": "Inheritance allows classes to reuse existing behavior.",
        },
        {
            "chunk_index": 0,
            "text": "Object-oriented programming uses classes and objects.",
        },
    ]

    summary = generate_instant_summary(chunks)

    first = summary.index("Object-oriented programming")
    second = summary.index("Inheritance allows")

    assert first < second


def test_empty_chunks_raise_error():
    with pytest.raises(ValueError):
        generate_instant_summary([])


def test_invalid_sentence_limit_raises_error():
    chunks = [
        {
            "chunk_index": 0,
            "text": "Object-oriented programming uses classes and objects.",
        }
    ]

    with pytest.raises(ValueError):
        generate_instant_summary(chunks, max_sentences=0)