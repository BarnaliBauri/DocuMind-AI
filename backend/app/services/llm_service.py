
import httpx

from app.core.config import OLLAMA_BASE_URL, OLLAMA_MODEL


async def generate_response(
    prompt: str,
    num_predict: int = 512
) -> str:
    """
    Generate an answer using the local Ollama model.

    Uses a longer timeout to support CPU-based local inference.

    Args:
        prompt: Input prompt for the model.
        num_predict: Maximum number of generated tokens.

    Returns:
        Generated text from Ollama.
    """

    url = f"{OLLAMA_BASE_URL}/api/generate"

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": num_predict
        }
    }

    timeout = httpx.Timeout(
        connect=10.0,
        read=300.0,
        write=30.0,
        pool=10.0,
    )

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

        result = response.json()

        generated_text = result.get("response", "").strip()

        if not generated_text:
            raise RuntimeError(
                "Ollama returned an empty response."
            )

        return generated_text

    except httpx.TimeoutException as exc:
        raise RuntimeError(
            "Ollama generation timed out after 300 seconds. "
            "Try reducing the prompt size or generated token limit."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Ollama returned HTTP {exc.response.status_code}: "
            f"{exc.response.text[:500]}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Unable to connect to Ollama at {OLLAMA_BASE_URL}: {exc}"
        ) from exc