from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.services.mcq_service import generate_mcqs


router = APIRouter(
    prefix="/api/mcq",
    tags=["MCQ Generation"]
)


class MCQRequest(BaseModel):
    document_id: str = Field(min_length=1)
    question_count: int = Field(default=5, ge=1, le=15)
    difficulty: str = Field(default="medium")


class MCQOption(BaseModel):
    A: str
    B: str
    C: str
    D: str


class MCQQuestion(BaseModel):
    id: int
    question: str
    options: MCQOption
    correct_answer: str
    explanation: str


class MCQResponse(BaseModel):
    document_id: str
    document_name: str
    difficulty: str
    total_questions: int
    questions: list[MCQQuestion]


@router.post("/generate", response_model=MCQResponse)
async def generate_document_mcqs(
    request: MCQRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = await generate_mcqs(
            document_id=request.document_id,
            user_id=current_user["id"],
            question_count=request.question_count,
            difficulty=request.difficulty
        )

        return MCQResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"MCQ generation failed: {str(error)}"
        ) from error
