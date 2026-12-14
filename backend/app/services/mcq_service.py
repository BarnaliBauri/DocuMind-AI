import json
import re

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.llm_service import generate_response


MAX_CHUNKS = 10
MAX_CHARS_PER_CHUNK = 1000

ALLOWED_DIFFICULTIES = {"easy", "medium", "hard"}
OPTION_KEYS = {"A", "B", "C", "D"}


def _select_chunks(chunks: list[dict]) -> list[dict]:
    if not chunks:
        return []

    chunks = sorted(chunks, key=lambda item: item["chunk_index"])

    if len(chunks) <= MAX_CHUNKS:
        return chunks

    last_index = len(chunks) - 1

    selected_indices = {
        round(position * last_index / (MAX_CHUNKS - 1))
        for position in range(MAX_CHUNKS)
    }

    return [chunks[index] for index in sorted(selected_indices)]


def _extract_json(response: str) -> dict:
    cleaned = response.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1 or end <= start:
        raise ValueError("The AI model did not return valid JSON.")

    try:
        result = json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError as error:
        raise ValueError(
            "The AI model returned malformed question data."
        ) from error

    if not isinstance(result, dict):
        raise ValueError("Invalid MCQ response format.")

    return result


def _validate_questions(
    data: dict,
    requested_count: int
) -> list[dict]:

    questions = data.get("questions")

    if not isinstance(questions, list):
        raise ValueError("The AI response contains no question list.")

    if len(questions) != requested_count:
        raise ValueError(
            f"The AI generated {len(questions)} questions, "
            f"but {requested_count} were requested. Please try again."
        )

    validated = []

    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Question {index} has an invalid format.")

        question = item.get("question")
        options = item.get("options")
        correct_answer = item.get("correct_answer")
        explanation = item.get("explanation")

        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Question {index} has no question text.")

        if not isinstance(options, dict):
            raise ValueError(f"Question {index} has invalid options.")

        if set(options.keys()) != OPTION_KEYS:
            raise ValueError(
                f"Question {index} must contain options A, B, C and D."
            )

        normalized_options = {}

        for key in ("A", "B", "C", "D"):
            value = options[key]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Question {index} has an empty option."
                )

            normalized_options[key] = value.strip()

        if correct_answer not in OPTION_KEYS:
            raise ValueError(
                f"Question {index} has an invalid correct answer."
            )

        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError(
                f"Question {index} has no explanation."
            )

        validated.append({
            "id": index,
            "question": question.strip(),
            "options": normalized_options,
            "correct_answer": correct_answer,
            "explanation": explanation.strip()
        })

    return validated


async def generate_mcqs(
    document_id: str,
    user_id: str,
    question_count: int = 5,
    difficulty: str = "medium"
) -> dict:

    if not 1 <= question_count <= 15:
        raise ValueError("Question count must be between 1 and 15.")

    difficulty = difficulty.lower().strip()

    if difficulty not in ALLOWED_DIFFICULTIES:
        raise ValueError("Difficulty must be easy, medium or hard.")

    document = get_document_by_id(
        document_id=document_id,
        user_id=user_id
    )

    if document is None:
        raise ValueError("Document not found or unavailable.")

    if document["processing_status"] != "completed":
        raise ValueError("The document has not finished processing.")

    chunks = get_chunks_by_document(document_id)

    if not chunks:
        raise ValueError("No extracted content found in this document.")

    selected_chunks = _select_chunks(chunks)

    content_sections = []

    for chunk in selected_chunks:
        text = chunk["text"].strip()

        if text:
            content_sections.append(
                f"Page {chunk['page_number']}:\n"
                f"{text[:MAX_CHARS_PER_CHUNK]}"
            )

    if not content_sections:
        raise ValueError("The document contains no usable text.")

    document_content = "\n\n".join(content_sections)

    prompt = f"""
You are DocuMind AI, an expert educational assessment creator.

Create exactly {question_count} multiple-choice questions using
ONLY the document content supplied below.

DIFFICULTY: {difficulty}

DOCUMENT: {document["original_filename"]}

CONTENT:
{document_content}

REQUIREMENTS:
- Every question must test an important concept from the document.
- Each question must have exactly four options: A, B, C and D.
- Only one option may be correct.
- Provide a clear explanation for the correct answer.
- Avoid duplicate or nearly identical questions.
- Do not invent facts outside the supplied content.
- Make questions appropriate for the requested difficulty.

Return ONLY valid JSON. Do not include Markdown or commentary.

Use exactly this structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{
        "A": "First option",
        "B": "Second option",
        "C": "Third option",
        "D": "Fourth option"
      }},
      "correct_answer": "A",
      "explanation": "Explanation based on the document."
    }}
  ]
}}
"""

    response = await generate_response(
        prompt=prompt,
        num_predict=1200
    )

    if not response or not response.strip():
        raise ValueError("The AI model returned an empty response.")

    data = _extract_json(response)

    questions = _validate_questions(
        data=data,
        requested_count=question_count
    )

    return {
        "document_id": document["id"],
        "document_name": document["original_filename"],
        "difficulty": difficulty,
        "total_questions": len(questions),
        "questions": questions
    }
