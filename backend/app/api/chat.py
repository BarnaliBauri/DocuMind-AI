from fastapi import APIRouter, HTTPException
import httpx
from pydantic import BaseModel

from app.services.llm_service import generate_response

router = APIRouter(prefix="/api/chat", tags=["AI Chat"])


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    question: str
    answer: str


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        answer = await generate_response(request.question)

        return ChatResponse(
            question=request.question,
            answer=answer
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to Ollama. Make sure Ollama is running."
        )
