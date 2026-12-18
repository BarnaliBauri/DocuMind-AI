
import os
from pathlib import Path

from dotenv import load_dotenv


# Load environment variables from backend/.env
BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()

# Ollama configuration
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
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
    """
    Validate authentication settings before the application starts.
    """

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