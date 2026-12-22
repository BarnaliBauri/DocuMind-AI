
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


async def generate_response(
    prompt: str,
    num_predict: int = 512,
    num_ctx: int | None = None,
) -> str:
    """
    Generate text using the configured LLM provider.

    Production: Groq
    Local development: Ollama

    Keeps the existing function signature compatible
    with the application's AI services.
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
                }

                response = await client.post(
                    f"{GROQ_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )

                response.raise_for_status()

                result = response.json()

                generated_text = (
                    result.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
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
                    f"{OLLAMA_BASE_URL}/api/generate",
                    json=payload,
                )

                response.raise_for_status()

                result = response.json()
                generated_text = result.get("response", "")

            else:
                raise RuntimeError(
                    f"Unsupported LLM provider: {LLM_PROVIDER}"
                )

        if not isinstance(generated_text, str) or not generated_text.strip():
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
