
from app.services.rag_service import check_detail_evidence


def test_python_mentioned_without_explanation():

    context = (
        "Foundational knowledge of AI, Machine Learning "
        "and Generative AI, with hands-on proficiency "
        "in Python and SQL."
    )

    result = check_detail_evidence(
        "Explain Python in detail.",
        context
    )

    assert result is not None
    assert "do not provide enough information to explain" in result

    print("Unsupported detail correctly blocked!")


def test_python_has_explanation():

    context = (
        "Python is a programming language. "
        "The document explains its features."
    )

    result = check_detail_evidence(
        "Explain Python in detail.",
        context
    )

    assert result is None

    print("Available explanation correctly allowed!")


def test_normal_question_is_not_blocked():

    context = "Required skills include Python and SQL."

    result = check_detail_evidence(
        "What programming languages are required?",
        context
    )

    assert result is None

    print("Normal question correctly allowed!")


if __name__ == "__main__":

    test_python_mentioned_without_explanation()
    test_python_has_explanation()
    test_normal_question_is_not_blocked()

    print("\nAll detail evidence tests passed!")