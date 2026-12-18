
def build_rag_prompt(
    question: str,
    context: str
) -> str:
    """
    Build a concise, document-grounded prompt
    optimized for small local language models.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not context or not context.strip():
        raise ValueError("Context cannot be empty.")

    prompt = f"""
You are DocuMind AI, a document analysis assistant.

Answer the user's question using the document context below.

RULES:
1. Use only facts present in the document context.
2. Never invent information or use outside knowledge.
3. If asked to summarize, summarize all meaningful
   information available in the context.
4. A short document can have a useful short summary.
5. Preserve important names, features, and lists.
6. If a topic is mentioned without explanation,
   report only what the document actually says.
7. Only say that the documents do not contain enough
   information when the context has no relevant information.
8. Keep the answer clear and concise.
9. Mention the source document when appropriate.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

    return prompt.strip()