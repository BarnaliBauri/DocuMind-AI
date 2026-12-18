
import httpx
import pytest

from unittest.mock import AsyncMock, MagicMock, patch

from app.services.llm_service import generate_response


@pytest.mark.anyio
async def test_generate_response_uses_default_context():
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Hello"}

    with patch(
        "app.services.llm_service.httpx.AsyncClient"
    ) as mock_client:

        mock_instance = AsyncMock()
        mock_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_instance

        with patch(
            "app.services.llm_service.OLLAMA_BASE_URL",
            "http://localhost:11434"
        ), patch(
            "app.services.llm_service.OLLAMA_MODEL",
            "qwen2.5:1.5b"
        ):

            result = await generate_response("Test prompt")

        assert result == "Hello"

        payload = mock_instance.post.await_args.kwargs["json"]

        assert payload["model"] == "qwen2.5:1.5b"
        assert payload["prompt"] == "Test prompt"
        assert payload["stream"] is False
        assert payload["options"]["num_predict"] == 512


@pytest.mark.anyio
async def test_generate_response_uses_custom_token_limit():
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Generated"}

    with patch(
        "app.services.llm_service.httpx.AsyncClient"
    ) as mock_client:

        mock_instance = AsyncMock()
        mock_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_instance

        result = await generate_response(
            "Test prompt",
            num_predict=1200
        )

        payload = mock_instance.post.await_args.kwargs["json"]

        assert result == "Generated"
        assert payload["options"]["num_predict"] == 1200


@pytest.mark.anyio
async def test_empty_response_raises_runtime_error():
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": ""}

    with patch(
        "app.services.llm_service.httpx.AsyncClient"
    ) as mock_client:

        mock_instance = AsyncMock()
        mock_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_instance

        with pytest.raises(RuntimeError, match="empty response"):
            await generate_response("Test prompt")


@pytest.mark.anyio
async def test_http_error_is_converted_to_runtime_error():
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"

    mock_instance = AsyncMock()
    mock_instance.post.side_effect = httpx.HTTPStatusError(
        "HTTP error",
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
        response=httpx.Response(
            500,
            request=httpx.Request("POST", "http://localhost:11434/api/generate"),
            text="Internal Server Error"
        )
    )

    with patch(
        "app.services.llm_service.httpx.AsyncClient"
    ) as mock_client:

        mock_client.return_value.__aenter__.return_value = mock_instance

        with pytest.raises(RuntimeError, match="HTTP 500"):
            await generate_response("Test prompt")


@pytest.mark.anyio
async def test_generate_response_uses_custom_context_window():
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Generated"}

    with patch(
        "app.services.llm_service.httpx.AsyncClient"
    ) as mock_client:

        mock_instance = AsyncMock()
        mock_instance.post.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_instance

        result = await generate_response(
            "Research report prompt",
            num_predict=1200,
            num_ctx=4096,
        )

        payload = mock_instance.post.await_args.kwargs["json"]

        assert result == "Generated"
        assert payload["options"]["num_predict"] == 1200
        assert payload["options"]["num_ctx"] == 4096

@pytest.mark.anyio
async def test_generate_response_rejects_invalid_context_window():
    with pytest.raises(ValueError, match="num_ctx"):
        await generate_response(
            "Test prompt",
            num_ctx=0,
        )