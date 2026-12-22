
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import initialize_database

from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.api.rag import router as rag_router
from app.api.auth import router as auth_router
from app.api.summarization import router as summarization_router
from app.api.instant_summarization import router as instant_summarization_router
from app.api.document_comparison import router as comparison_router
from app.api.mcq import router as mcq_router
from app.api.flashcards import router as flashcards_router
from app.api.research_reports import router as research_reports_router
from app.api.information_extraction import router as information_extraction_router
from app.api.collections import router as collections_router

from app.core.config import CORS_ORIGINS
from app.core.config import CORS_ORIGINS, APP_ENV
from app.core.config import validate_auth_config, validate_deployment_config


# Validate required configuration before the service starts.
validate_auth_config()
validate_deployment_config()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables before accepting requests.
    initialize_database()
    yield


app = FastAPI(
    title="DocuMind AI",
    description="Intelligent Document Analysis and Research Assistant",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if APP_ENV != "production" else None,
    redoc_url="/redoc" if APP_ENV != "production" else None,
    openapi_url="/openapi.json" if APP_ENV != "production" else None,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind AI!",
        "status": "running",
        "project": "Intelligent Document Intelligence Platform",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(rag_router)
app.include_router(auth_router)
app.include_router(summarization_router)
app.include_router(instant_summarization_router)
app.include_router(comparison_router)
app.include_router(mcq_router)
app.include_router(flashcards_router)
app.include_router(research_reports_router)
app.include_router(information_extraction_router)
app.include_router(collections_router)