
import re

from app.services.multi_document_search_service import multi_document_search
from app.services.context_service import build_context
from app.services.prompt_service import build_rag_prompt
from app.services.llm_service import generate_response
from app.services.query_rewriting_service import rewrite_follow_up_question


def check_detail_evidence(
    question: str,
    context: str
) -> str | None:
    """
    Prevent detailed explanations when documents only
    mention a subject without explaining it.
    """

    match = re.search(
        r"\bexplain\s+(.+?)\s+in detail\b",
        question,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    topic = match.group(1).strip(" .?!")

    if not topic:
        return None

    explanation_pattern = re.compile(
        rf"\b{re.escape(topic)}\b\s+"
        r"(?:is|are|means|refers to|is defined as|"
        r"works by|consists of)\b",
        flags=re.IGNORECASE
    )

    if explanation_pattern.search(context):
        return None

    mention_pattern = re.compile(
        rf"\b{re.escape(topic)}\b",
        flags=re.IGNORECASE
    )

    if not mention_pattern.search(context):
        return (
            "The uploaded documents do not contain enough "
            "information to answer this question."
        )

    return (
        f"The uploaded documents mention {topic}, "
        "but do not provide enough information to explain "
        "its features, working, or applications in detail."
    )


async def generate_rag_answer(
    question: str,
    user_id: str,
    top_k: int = 5,
    min_similarity: float = 0.30,
    conversation_history: list[dict] | None = None,
    document_ids: list[str] | None = None
) -> dict:
    """
    Generate an answer using authenticated document retrieval,
    conversation history, relevant passages and the local LLM.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not user_id or not user_id.strip():
        raise ValueError("User ID is required.")

    question = question.strip()

    rewritten_query = await rewrite_follow_up_question(
        question=question,
        conversation_history=conversation_history
    )

    search_arguments = {
        "query": rewritten_query,
        "user_id": user_id,
        "top_k": top_k,
        "min_similarity": min_similarity
    }

    if document_ids is not None:
        search_arguments["document_ids"] = document_ids

    search_results = multi_document_search(
        **search_arguments
    )

    if not search_results:
        return {
            "question": question,
            "answer": (
                "The uploaded documents do not contain "
                "enough information to answer this question."
            ),
            "sources": [],
            "total_sources": 0
        }

    context = build_context(search_results)

    if not context:
        raise ValueError("Unable to construct document context.")

    evidence_answer = check_detail_evidence(
        question=rewritten_query,
        context=context
    )

    # Preserve the exact retrieved passage for Source Explorer.
    sources = [
        {
            "document_id": result["document_id"],
            "document_name": result["document_name"],
            "page_number": result["page_number"],
            "chunk_index": result["chunk_index"],
            "similarity_score": result["similarity_score"],
            "text": result["text"]
        }
        for result in search_results
    ]

    if evidence_answer is not None:
        return {
            "question": question,
            "answer": evidence_answer,
            "sources": sources,
            "total_sources": len(sources)
        }

    prompt = build_rag_prompt(
        question=rewritten_query,
        context=context
    )

    answer = await generate_response(prompt)

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "total_sources": len(sources)
    }