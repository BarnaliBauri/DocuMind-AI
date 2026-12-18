
import pytest

from unittest.mock import AsyncMock, patch

from app.services.summarization_service import (
    generate_document_summary,
    CHUNKS_PER_BATCH,
    SINGLE_SUMMARY_TOKENS,
    BATCH_SUMMARY_TOKENS,
    FINAL_SUMMARY_TOKENS,
    SUMMARY_CONTEXT_TOKENS,
)


def make_chunk(index, text=None, page=None):
    return {
        "chunk_index": index,
        "page_number": page if page is not None else index + 1,
        "text": text if text is not None else f"Document passage {index}."
    }


@pytest.mark.anyio
async def test_empty_chunks_raise_error():
    with pytest.raises(ValueError):
        await generate_document_summary([])


@pytest.mark.anyio
async def test_document_with_only_empty_text_raises_error():
    chunks = [
        make_chunk(0, " "),
        make_chunk(1, "")
    ]

    with pytest.raises(ValueError, match="no usable text"):
        await generate_document_summary(chunks)


@pytest.mark.anyio
async def test_small_document_uses_one_llm_call():
    chunks = [
        make_chunk(
            0,
            "DocuMind AI supports document upload."
        )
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
        assert call_kwargs["num_ctx"] == SUMMARY_CONTEXT_TOKENS


@pytest.mark.anyio
async def test_small_summary_prompt_preserves_source_references():
    chunks = [
        make_chunk(1, "Second part.", page=2),
        make_chunk(0, "First part.", page=1)
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.return_value = "Summary."

        await generate_document_summary(chunks)

        prompt = mock_generate.await_args.kwargs["prompt"]

        assert prompt.index("First part.") < prompt.index("Second part.")
        assert "[SOURCE: Page 1 | Chunk 0]" in prompt
        assert "[SOURCE: Page 2 | Chunk 1]" in prompt
        assert "Never invent facts" in prompt


@pytest.mark.anyio
async def test_large_document_uses_batch_and_final_summary():
    chunks = [
        make_chunk(index)
        for index in range(CHUNKS_PER_BATCH + 1)
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.side_effect = [
            "First batch evidence notes.",
            "Second batch evidence notes.",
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

        assert all(
            call.kwargs["num_ctx"] == SUMMARY_CONTEXT_TOKENS
            for call in mock_generate.await_args_list
        )

        first_batch_prompt = (
            mock_generate.await_args_list[0].kwargs["prompt"]
        )
        second_batch_prompt = (
            mock_generate.await_args_list[1].kwargs["prompt"]
        )
        final_prompt = (
            mock_generate.await_args_list[2].kwargs["prompt"]
        )

        assert "Document passage 0." in first_batch_prompt
        assert "Document passage 9." in second_batch_prompt
        assert "First batch evidence notes." in final_prompt
        assert "Second batch evidence notes." in final_prompt


@pytest.mark.anyio
async def test_large_document_batches_preserve_document_order():
    chunks = [
        make_chunk(index)
        for index in range(CHUNKS_PER_BATCH + 1)
    ]
    chunks.reverse()

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.side_effect = [
            "Batch one notes.",
            "Batch two notes.",
            "Final summary."
        ]

        await generate_document_summary(chunks)

        first_prompt = (
            mock_generate.await_args_list[0].kwargs["prompt"]
        )
        second_prompt = (
            mock_generate.await_args_list[1].kwargs["prompt"]
        )

        assert first_prompt.index("Document passage 0.") < (
            first_prompt.index("Document passage 8.")
        )
        assert "Document passage 9." in second_prompt


@pytest.mark.anyio
async def test_empty_evidence_note_raises_error():
    chunks = [
        make_chunk(index)
        for index in range(CHUNKS_PER_BATCH + 1)
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.return_value = ""

        with pytest.raises(ValueError, match="empty evidence note"):
            await generate_document_summary(chunks)


@pytest.mark.anyio
async def test_empty_final_summary_raises_error():
    chunks = [
        make_chunk(index)
        for index in range(CHUNKS_PER_BATCH + 1)
    ]

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.side_effect = [
            "Batch one notes.",
            "Batch two notes.",
            ""
        ]

        with pytest.raises(ValueError, match="empty final summary"):
            await generate_document_summary(chunks)


@pytest.mark.anyio
async def test_progress_callback_reports_processing_stages():
    chunks = [
        make_chunk(index)
        for index in range(CHUNKS_PER_BATCH + 1)
    ]
    progress_values = []

    with patch(
        "app.services.summarization_service.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.side_effect = [
            "Batch one notes.",
            "Batch two notes.",
            "Final summary."
        ]

        await generate_document_summary(
            chunks,
            progress_callback=progress_values.append
        )

    assert progress_values[0] == 20
    assert progress_values[-1] == 95
    assert progress_values == sorted(progress_values)
    assert 85 in progress_values