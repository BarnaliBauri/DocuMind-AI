
import pytest

from unittest.mock import AsyncMock, patch

from app.services.summarization_service import (
    generate_document_summary,
    CHUNKS_PER_BATCH,
    SINGLE_SUMMARY_TOKENS,
    BATCH_SUMMARY_TOKENS,
    FINAL_SUMMARY_TOKENS,
)


@pytest.mark.anyio
async def test_empty_chunks_raise_error():
    with pytest.raises(ValueError):
        await generate_document_summary([])


@pytest.mark.anyio
async def test_small_document_uses_one_llm_call():
    chunks = [
        {
            "chunk_index": 0,
            "page_number": 1,
            "text": "DocuMind AI supports document upload."
        }
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:

        mock_generate.return_value = "# Document Overview\nDocuMind AI."

        result = await generate_document_summary(chunks)

        assert result.startswith("# Document Overview")
        mock_generate.assert_awaited_once()

        call_kwargs = mock_generate.await_args.kwargs
        assert call_kwargs["num_predict"] == SINGLE_SUMMARY_TOKENS


@pytest.mark.anyio
async def test_chunks_are_processed_in_document_order():
    chunks = [
        {
            "chunk_index": 1,
            "page_number": 2,
            "text": "Second part."
        },
        {
            "chunk_index": 0,
            "page_number": 1,
            "text": "First part."
        }
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:

        mock_generate.return_value = "Summary"

        await generate_document_summary(chunks)

        prompt = mock_generate.await_args.args[0]

        assert prompt.index("First part.") < prompt.index("Second part.")


@pytest.mark.anyio
async def test_large_document_uses_batch_and_final_summary():
    chunks = [
        {
            "chunk_index": index,
            "page_number": index + 1,
            "text": f"Document passage {index}."
        }
        for index in range(CHUNKS_PER_BATCH + 1)
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:

        mock_generate.side_effect = [
            "First batch summary.",
            "Second batch summary.",
            "Final structured summary."
        ]

        result = await generate_document_summary(chunks)

        assert result == "Final structured summary."
        assert mock_generate.await_count == 3

        token_limits = [
            call.kwargs["num_predict"]
            for call in mock_generate.await_args_list
        ]

        assert token_limits == [
            BATCH_SUMMARY_TOKENS,
            BATCH_SUMMARY_TOKENS,
            FINAL_SUMMARY_TOKENS
        ]