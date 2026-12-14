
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



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables before accepting requests.
    initialize_database()
    yield


app = FastAPI(
    title="DocuMind AI",
    description="Intelligent Document Analysis and Research Assistant",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind AI!",
        "status": "running",
        "project": "Intelligent Document Intelligence Platform"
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

