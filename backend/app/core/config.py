import os
from pathlib import Path

from dotenv import load_dotenv


# Load environment variables from backend/.env
BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()


# LLM provider configuration
LLM_PROVIDER = os.getenv(
    "LLM_PROVIDER",
    "ollama"
).strip().lower()

# Ollama configuration
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
).strip()

# Groq configuration
GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY",
    ""
).strip()

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
).strip()

GROQ_BASE_URL = os.getenv(
    "GROQ_BASE_URL",
    "https://api.groq.com/openai/v1"
).rstrip("/")

LLM_TIMEOUT_SECONDS = float(
    os.getenv("LLM_TIMEOUT_SECONDS", "120")
)


# CORS configuration
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]


# Authentication configuration
SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def validate_auth_config() -> None:
    """Validate authentication settings before application startup."""

    if not SECRET_KEY:
        raise RuntimeError(
            "JWT SECRET_KEY is missing from the environment."
        )

    if len(SECRET_KEY.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT SECRET_KEY must contain at least 32 bytes."
        )

    if ALGORITHM != "HS256":
        raise RuntimeError(
            "Unsupported JWT algorithm configuration."
        )

    if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
        raise RuntimeError(
            "JWT token expiry must be greater than zero."
        )


def validate_llm_config() -> None:
    """Validate the selected LLM provider configuration."""

    if LLM_PROVIDER not in {"groq", "ollama"}:
        raise RuntimeError(
            "LLM_PROVIDER must be either 'groq' or 'ollama'."
        )

    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is missing from the environment."
            )

        if not GROQ_MODEL:
            raise RuntimeError(
                "GROQ_MODEL cannot be empty."
            )

    if LLM_PROVIDER == "ollama":
        if not OLLAMA_BASE_URL or not OLLAMA_MODEL:
            raise RuntimeError(
                "Ollama URL and model must be configured."
            )

    if LLM_TIMEOUT_SECONDS <= 0:
        raise RuntimeError(
            "LLM_TIMEOUT_SECONDS must be greater than zero."
        )
