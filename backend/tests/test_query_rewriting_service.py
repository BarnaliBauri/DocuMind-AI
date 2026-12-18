
import asyncio

from app.services.query_rewriting_service import (
    rewrite_follow_up_question,
    extract_list_items
)


# ------------------------------------------
# QUERY REWRITING TESTS
# ------------------------------------------

def test_rewrite_follow_up_question():

    history = [
        {
            "role": "user",
            "content": "What programming languages are required?"
        },
        {
            "role": "assistant",
            "content": "Python and SQL are required."
        }
    ]

    question = "Explain the first one."

    rewritten_query = asyncio.run(
        rewrite_follow_up_question(question, history)
    )

    print("\nOriginal question:")
    print(question)

    print("\nRewritten search query:")
    print(rewritten_query)

    assert rewritten_query == "Explain Python."

    print("Follow-up question rewriting test passed!")


def test_question_without_history():

    question = "What is machine learning?"

    result = asyncio.run(
        rewrite_follow_up_question(question, None)
    )

    assert result == question

    print("Question without history handled correctly!")


def test_empty_question():

    try:
        asyncio.run(
            rewrite_follow_up_question("", None)
        )

        assert False, "Empty question should be rejected."

    except ValueError:
        print("Empty question correctly rejected!")


# ------------------------------------------
# LIST EXTRACTION TESTS
# ------------------------------------------

def test_numbered_list_extraction():

    result = extract_list_items(
        "1. Python\n2. SQL"
    )

    assert result == ["Python", "SQL"]

    print("Numbered list extraction passed!")


def test_bullet_list_extraction():

    result = extract_list_items(
        "- Python\n- SQL"
    )

    assert result == ["Python", "SQL"]

    print("Bullet list extraction passed!")


def test_sentence_list_extraction():

    result = extract_list_items(
        "The required programming languages are Python and SQL."
    )

    assert result == ["Python", "SQL"]

    print("Sentence list extraction passed!")


def test_empty_answer():

    result = extract_list_items("")

    assert result == []

    print("Empty answer handled correctly!")



def test_reference_from_earlier_conversation():

    history = [
        {
            "role": "user",
            "content": "What programming languages are required?"
        },
        {
            "role": "assistant",
            "content": "1. Python\n2. SQL"
        },
        {
            "role": "user",
            "content": "What are the job responsibilities?"
        },
        {
            "role": "assistant",
            "content": "The role involves risk consulting and AI-related work."
        }
    ]

    question = "Explain the first one in detail."

    result = asyncio.run(
        rewrite_follow_up_question(question, history)
    )

    print("\nEarlier conversation reference:")
    print(result)

    assert result == "Explain Python in detail."

    print("Earlier conversation reference test passed!")



# ------------------------------------------
# RUN ALL TESTS
# ------------------------------------------

if __name__ == "__main__":

    test_rewrite_follow_up_question()
    test_question_without_history()
    test_empty_question()

    test_numbered_list_extraction()
    test_bullet_list_extraction()
    test_sentence_list_extraction()
    test_empty_answer()

    test_reference_from_earlier_conversation()

    print("\nAll query rewriting tests passed!")