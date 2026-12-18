import json
import re

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.repositories.flashcard_repository import create_flashcard_set
from app.services.llm_service import generate_response


MAX_CHUNKS = 5
MAX_CHARS_PER_CHUNK = 700

ALLOWED_DIFFICULTIES = {"easy", "medium", "hard"}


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
            "The AI model returned malformed flashcard data."
        ) from error

    if not isinstance(result, dict):
        raise ValueError("Invalid flashcard response format.")

    return result


def _validate_cards(
    data: dict,
    requested_count: int
) -> list[dict]:

    cards = data.get("cards")

    if not isinstance(cards, list):
        raise ValueError("The AI response contains no flashcard list.")

    if len(cards) != requested_count:
        raise ValueError(
            f"The AI generated {len(cards)} cards, "
            f"but {requested_count} were requested. Please try again."
        )

    validated = []
    seen_questions = set()

    for index, item in enumerate(cards, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Flashcard {index} has an invalid format.")

        question = item.get("question")
        answer = item.get("answer")

        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Flashcard {index} has no question.")

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"Flashcard {index} has no answer.")

        question = question.strip()
        answer = answer.strip()

        normalized_question = question.casefold()

        if normalized_question in seen_questions:
            raise ValueError("The AI generated duplicate flashcard questions.")

        seen_questions.add(normalized_question)

        validated.append({
            "question": question,
            "answer": answer
        })

    return validated


async def generate_flashcards(
    document_id: str,
    user_id: str,
    card_count: int = 5,
    difficulty: str = "medium"
) -> dict:

    if not 1 <= card_count <= 15:
        raise ValueError("Card count must be between 1 and 15.")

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
                f"Page {chunk['page_number']}: "
                f"{text[:MAX_CHARS_PER_CHUNK]}"
            )

    if not content_sections:
        raise ValueError("The document contains no usable text.")

    document_content = "\n\n".join(content_sections)

    prompt = f"""Create exactly {card_count} {difficulty}-level study
flashcards using ONLY the document content below.

DOCUMENT CONTENT:
{document_content}

RULES:
- Each card must have one focused question and one accurate answer.
- Focus on important concepts, definitions and relationships.
- Answers should be concise but informative.
- Avoid duplicate or overly similar questions.
- Make cards suitable for active recall and revision.
- Never invent information.
- Do not test concepts absent from the document.
- Do not include numbering in question or answer text.

Return ONLY valid JSON in this format:
{{
  "cards": [
    {{
      "question": "What is ...?",
      "answer": "..."
    }}
  ]
}}"""

    response = await generate_response(
        prompt=prompt,
        num_predict=max(350, card_count * 100)
    )

    if not response or not response.strip():
        raise ValueError("The AI model returned an empty response.")

    data = _extract_json(response)

    cards = _validate_cards(
        data=data,
        requested_count=card_count
    )

    set_id = create_flashcard_set(
        user_id=user_id,
        document_id=document_id,
        difficulty=difficulty,
        cards=cards
    )

    return {
        "set_id": set_id,
        "document_id": document["id"],
        "document_name": document["original_filename"],
        "difficulty": difficulty,
        "total_cards": len(cards),
        "cards": cards
    }
