
import asyncio
import re

import httpx

from app.core.config import (
    LLM_PROVIDER,
    LLM_TIMEOUT_SECONDS,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
    GROQ_BASE_URL,
)


MAX_GROQ_RETRIES = 4


def _extract_groq_text(result: dict) -> str:
    """Safely extract assistant text from a Groq response."""

    choices = result.get("choices") or []

    if not choices:
        raise RuntimeError("Groq returned no completion choices.")

    choice = choices[0]
    message = choice.get("message") or {}
    content = message.get("content")

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        text_parts = []

        for item in content:
            if isinstance(item, dict):
                value = item.get("text")

                if isinstance(value, str):
                    text_parts.append(value)

        return "\n".join(text_parts).strip()

    raise RuntimeError(
        "Groq returned an empty response. "
        f"Finish reason: {choice.get('finish_reason')}. "
        f"Message fields: {list(message.keys())}"
    )


def _get_retry_delay(response: httpx.Response, attempt: int) -> float:
    """Determine how long to wait before retrying a Groq 429."""

    retry_after = response.headers.get("retry-after")

    if retry_after:
        try:
            return min(max(float(retry_after), 0.5), 30.0)
        except ValueError:
            pass

    try:
        message = response.json()["error"]["message"]

        match = re.search(
            r"try again in ([\d.]+)\s*(ms|s)",
            message,
            re.IGNORECASE,
        )

        if match:
            value = float(match.group(1))
            unit = match.group(2).lower()

            delay = value / 1000 if unit == "ms" else value

            return min(max(delay, 0.5), 30.0)

    except (ValueError, KeyError, TypeError):
        pass

    return min(2 ** attempt, 30.0)


async def _groq_request(client, url, headers, payload):
    """Send a Groq request with bounded retries for rate limits."""

    for attempt in range(MAX_GROQ_RETRIES):

        response = await client.post(
            url,
            headers=headers,
            json=payload,
        )

        if response.status_code != 429:
            response.raise_for_status()
            return response

        if attempt == MAX_GROQ_RETRIES - 1:
            response.raise_for_status()

        delay = _get_retry_delay(response, attempt)

        await asyncio.sleep(delay)

    raise RuntimeError("Groq retry limit exceeded.")


async def generate_response(
    prompt: str,
    num_predict: int = 512,
    num_ctx: int | None = None,
) -> str:
    """
    Generate text using the configured LLM provider.

    Production: Groq
    Local development: Ollama
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if num_predict <= 0:
        raise ValueError("num_predict must be greater than zero.")

    if num_ctx is not None and num_ctx <= 0:
        raise ValueError("num_ctx must be greater than zero.")

    timeout = httpx.Timeout(
        connect=15.0,
        read=LLM_TIMEOUT_SECONDS,
        write=30.0,
        pool=15.0,
    )

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:

            if LLM_PROVIDER == "groq":

                if not GROQ_API_KEY:
                    raise RuntimeError(
                        "Groq API key is not configured."
                    )

                payload = {
                    "model": GROQ_MODEL,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    "max_completion_tokens": num_predict,
                    "temperature": 0.2,
                    "stream": False,
                }

                if GROQ_MODEL.lower().startswith("openai/gpt-oss"):
                    payload["include_reasoning"] = False
                    payload["reasoning_effort"] = "low"

                response = await _groq_request(
                    client=client,
                    url=f"{GROQ_BASE_URL.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    payload=payload,
                )

                generated_text = _extract_groq_text(
                    response.json()
                )

            elif LLM_PROVIDER == "ollama":

                options = {
                    "num_predict": num_predict,
                }

                if num_ctx is not None:
                    options["num_ctx"] = num_ctx

                payload = {
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": options,
                }

                response = await client.post(
                    f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                    json=payload,
                )

                response.raise_for_status()

                generated_text = response.json().get(
                    "response", ""
                )

            else:
                raise RuntimeError(
                    f"Unsupported LLM provider: {LLM_PROVIDER}"
                )

        if (
            not isinstance(generated_text, str)
            or not generated_text.strip()
        ):
            raise RuntimeError(
                f"{LLM_PROVIDER} returned an empty response."
            )

        return generated_text.strip()

    except httpx.TimeoutException as exc:
        raise RuntimeError(
            f"{LLM_PROVIDER} generation timed out. "
            "Please try again."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"{LLM_PROVIDER} returned HTTP "
            f"{exc.response.status_code}: "
            f"{exc.response.text[:500]}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Unable to connect to {LLM_PROVIDER}: {exc}"
        ) from exc
