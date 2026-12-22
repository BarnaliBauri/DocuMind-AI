import httpx

from app.core.config import (
    OLLAMA_BASE_URL, OLLAMA_MODEL, LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL,
)


async def generate_response(
    prompt: str,
    num_predict: int = 512,
    num_ctx: int | None = None,
) -> str:
    """Generate text using local Ollama or the configured Groq API."""
    if num_predict <= 0:
        raise ValueError("num_predict must be greater than zero.")

    timeout = httpx.Timeout(connect=15.0, read=180.0, write=30.0, pool=10.0)

    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise RuntimeError("The hosted AI service is not configured.")
        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": num_predict,
            "stream": False,
        }
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
        url = "https://api.groq.com/openai/v1/chat/completions"
        provider_name = "Groq"
    elif LLM_PROVIDER == "ollama":
        options = {"num_predict": num_predict}
        if num_ctx is not None:
            if num_ctx <= 0:
                raise ValueError("num_ctx must be greater than zero.")
            options["num_ctx"] = num_ctx
        payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "options": options}
        headers = {}
        url = f"{OLLAMA_BASE_URL}/api/generate"
        provider_name = "Ollama"
    else:
        raise RuntimeError("Unsupported LLM_PROVIDER. Use 'ollama' or 'groq'.")

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
        data = response.json()
        if LLM_PROVIDER == "groq":
            choices = data.get("choices") or []
            generated_text = (choices[0].get("message", {}).get("content") or "").strip() if choices else ""
        else:
            generated_text = (data.get("response") or "").strip()
        if not generated_text:
            raise RuntimeError(f"{provider_name} returned an empty response.")
        return generated_text
    except httpx.TimeoutException as exc:
        raise RuntimeError(f"{provider_name} generation timed out. Please try again.") from exc
    except httpx.HTTPStatusError as exc:
        # Do not expose provider response bodies or credentials to end users.
        raise RuntimeError(f"{provider_name} returned HTTP {exc.response.status_code}.") from exc
    except httpx.RequestError as exc:
        raise RuntimeError(f"Unable to connect to {provider_name}. Please try again.") from exc
