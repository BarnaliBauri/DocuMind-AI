
from app.services.prompt_service import build_rag_prompt


def test_rag_prompt():
    question = "What programming languages are required?"

    context = """
    SOURCE 1
    Document: PwC_Job_Description.pdf
    Page: 1
    Content:
    Required skills include Python and SQL.
    """

    prompt = build_rag_prompt(question, context)

    assert question in prompt
    assert context.strip() in prompt
    assert "document context" in prompt.lower()
    assert "only facts present" in prompt.lower()
    assert "Never invent information" in prompt
    assert "outside knowledge" in prompt.lower()


def test_empty_question():
    try:
        build_rag_prompt("", "Sample document context")
        assert False, "Empty question should be rejected."
    except ValueError:
        pass


def test_empty_context():
    try:
        build_rag_prompt("What is Python?", "")
        assert False, "Empty context should be rejected."
    except ValueError:
        pass


def test_whitespace_question():
    try:
        build_rag_prompt("   ", "Sample document context")
        assert False, "Whitespace question should be rejected."
    except ValueError:
        pass


def test_whitespace_context():
    try:
        build_rag_prompt("What is Python?", "   ")
        assert False, "Whitespace context should be rejected."
    except ValueError:
        pass


def test_prompt_does_not_contain_conversation_history():
    question = "Explain Python."

    context = """
    SOURCE 1
    Document: Python_Guide.pdf
    Page: 1
    Content:
    Python is a programming language.
    """

    prompt = build_rag_prompt(question, context)

    assert question in prompt
    assert context.strip() in prompt
    assert "CONVERSATION HISTORY" not in prompt
    assert "Previous conversation:" not in prompt


def test_prompt_contains_document_grounding_rules():
    prompt = build_rag_prompt(
        question="Explain Python.",
        context="Python is a programming language."
    )

    assert "only facts present" in prompt.lower()
    assert "outside knowledge" in prompt.lower()
    assert "never invent information" in prompt.lower()
    assert "document context" in prompt.lower()