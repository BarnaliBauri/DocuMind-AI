
import re


def extract_list_items(answer: str) -> list[str]:
    """
    Extract items from numbered lists, bullet lists,
    and common sentence-based lists.
    """

    if not answer or not answer.strip():
        return []

    text = answer.strip()

    list_items = re.findall(
        r"(?m)^\s*(?:\d+[.)]\s*|[-*•]\s+)(.+?)\s*$",
        text
    )

    if list_items:
        return [
            item.strip(" .:-*_`")
            for item in list_items
            if item.strip(" .:-*_`")
        ]

    patterns = [
        r"(?:programming\s+)?languages?\b.*?\bare\s+(.+)",
        r"(?:programming\s+)?languages?\b.*?\binclude\s+(.+)",
        r"^(.+?)\s+are\s+required\b",
        r"\bproficiency\s+in\s+(.+)",
        r"\b(?:includes?|including)\s+(.+)"
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.DOTALL
        )

        if not match:
            continue

        extracted = re.split(
            r"[.!?\n]",
            match.group(1)
        )[0]

        items = re.split(
            r",\s*|\s+and\s+",
            extracted,
            flags=re.IGNORECASE
        )

        cleaned_items = [
            item.strip(" .:-*_`")
            for item in items
            if item.strip(" .:-*_`")
        ]

        if cleaned_items:
            return cleaned_items

    return []


def get_last_user_question(history: list[dict]) -> str | None:
    """Find the most recent user question."""

    for message in reversed(history):
        if message["role"] == "user":
            return message["content"]

    return None


def is_vague_follow_up(question: str) -> bool:
    """
    Detect short follow-up questions that depend
    on the previous conversation.
    """

    normalized = question.lower().strip()

    vague_patterns = [
        r"^are you sure\??$",
        r"^why\??$",
        r"^how so\??$",
        r"^what about (it|that|this)\??$",
        r"^explain (it|that|this)( more)?\.?$",
        r"^tell me more\.?$",
        r"^can you explain more\??$",
        r"^is that correct\??$",
        r"^what do you mean\??$",
        r"^(and|also)\s+(what|how|why)\b",
        r"^(it|that|this|they|these|those)\b"
    ]

    return (
        len(normalized.split()) <= 3
        or any(
            re.search(pattern, normalized)
            for pattern in vague_patterns
        )
    )


async def rewrite_follow_up_question(
    question: str,
    conversation_history: list[dict] | None = None
) -> str:
    """
    Rewrite follow-up questions without making
    an additional LLM call.

    Standalone questions are returned unchanged.
    Ordinal references are resolved using previous lists.
    Vague follow-ups reuse the previous user question.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    question = question.strip()

    if not conversation_history:
        return question

    history = []

    for message in conversation_history:
        role = message.get("role", "").lower()
        content = message.get("content", "").strip()

        if role not in ("user", "assistant"):
            continue

        if content:
            history.append({
                "role": role,
                "content": content
            })

    if not history:
        return question

    # Resolve ordinal references.
    reference_map = {
        "first": 0,
        "second": 1,
        "third": 2,
        "fourth": 3
    }

    for reference, index in reference_map.items():
        pattern = rf"\bthe\s+{reference}\s+(?:one|item)\b"

        if re.search(pattern, question, flags=re.IGNORECASE):
            for message in reversed(history):
                if message["role"] != "assistant":
                    continue

                items = extract_list_items(message["content"])

                if index < len(items):
                    return re.sub(
                        pattern,
                        items[index],
                        question,
                        count=1,
                        flags=re.IGNORECASE
                    )

    # Resolve vague follow-ups without Ollama.
    if is_vague_follow_up(question):
        previous_question = get_last_user_question(history)

        if previous_question:
            return previous_question

    # Standalone questions do not need rewriting.
    return question