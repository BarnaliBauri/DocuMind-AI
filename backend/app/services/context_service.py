
def build_context(search_results: list[dict]) -> str:
    """
    Convert semantic search results into structured
    context that can be supplied to an LLM.
    """

    if not search_results:
        return ""

    context_sections = []

    for index, result in enumerate(search_results, start=1):

        document_name = result.get(
            "document_name",
            "Unknown document"
        )

        page_number = result.get("page_number")
        chunk_index = result.get("chunk_index")
        text = result.get("text", "").strip()

        if not text:
            continue

        page_label = (
            str(page_number)
            if page_number is not None
            else "Not available"
        )

        section = (
            f"SOURCE {index}\n"
            f"Document: {document_name}\n"
            f"Page: {page_label}\n"
            f"Chunk: {chunk_index}\n"
            f"Content:\n{text}"
        )

        context_sections.append(section)

    return "\n\n---\n\n".join(context_sections)