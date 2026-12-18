from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import get_current_user
from app.services.mcq_service import generate_mcqs
from app.repositories.quiz_repository import (
    create_quiz_session,
    get_quiz_for_user,
    submit_quiz,
    get_user_quiz_sessions,
    get_quiz_export_data
)

router = APIRouter(
    prefix="/api/mcq",
    tags=["MCQ Generation"]
)

class MCQRequest(BaseModel):
    document_id: str = Field(min_length=1)
    question_count: int = Field(default=5, ge=1, le=15)
    difficulty: str = Field(default="medium")

class MCQQuestion(BaseModel):
    id: int
    question: str
    options: dict[str, str]

class MCQResponse(BaseModel):
    session_id: str
    document_id: str
    document_name: str
    difficulty: str
    total_questions: int
    questions: list[MCQQuestion]

class MCQSubmission(BaseModel):
    answers: dict[int, str]

    @field_validator("answers")
    @classmethod
    def validate_answers(cls, answers):
        for question_id, answer in answers.items():
            if question_id < 1:
                raise ValueError("Question IDs must be positive.")

            if answer not in {"A", "B", "C", "D"}:
                raise ValueError("Answers must be A, B, C or D.")

        return answers

class MCQResultQuestion(BaseModel):
    id: int
    question: str
    options: dict[str, str]
    selected_answer: str | None
    correct_answer: str
    is_correct: bool
    explanation: str

class MCQResult(BaseModel):
    session_id: str
    score: int
    total_questions: int
    percentage: float
    results: list[MCQResultQuestion]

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

        session_id = create_quiz_session(
            user_id=current_user["id"],
            document_id=result["document_id"],
            difficulty=result["difficulty"],
            questions=result["questions"]
        )

        return MCQResponse(
            session_id=session_id,
            document_id=result["document_id"],
            document_name=result["document_name"],
            difficulty=result["difficulty"],
            total_questions=result["total_questions"],
            questions=[
                {
                    "id": question["id"],
                    "question": question["question"],
                    "options": question["options"]
                }
                for question in result["questions"]
            ]
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    except RuntimeError as error:
        raise HTTPException(status_code=503, detail="MCQ generation is temporarily unavailable. Please try again.") from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="MCQ generation failed due to an unexpected server error."
        ) from error

@router.get("/sessions")
async def list_mcq_sessions(
    current_user: dict = Depends(get_current_user)
):
    """List quiz sessions belonging to the current user."""

    return {
        "sessions": get_user_quiz_sessions(current_user["id"])
    }


@router.get("/{session_id}/export")
async def export_mcq_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Retrieve complete quiz data for its owner to export."""

    result = get_quiz_export_data(
        session_id=session_id,
        user_id=current_user["id"]
    )

    if result is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    return result


@router.get("/{session_id}")
async def get_document_mcqs(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = get_quiz_for_user(
        session_id=session_id,
        user_id=current_user["id"]
    )

    if result is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    if result["session"]["status"] != "active":
        raise HTTPException(
            status_code=409,
            detail="This quiz has already been submitted."
        )

    return {
        "session_id": session_id,
        "document_id": result["session"]["document_id"],
        "difficulty": result["session"]["difficulty"],
        "total_questions": result["session"]["total_questions"],
        "questions": result["questions"]
    }

@router.post("/{session_id}/submit", response_model=MCQResult)
async def submit_document_mcqs(
    session_id: str,
    request: MCQSubmission,
    current_user: dict = Depends(get_current_user)
):
    try:
        quiz = get_quiz_for_user(
            session_id=session_id,
            user_id=current_user["id"]
        )

        if quiz is None:
            raise HTTPException(status_code=404, detail="Quiz not found.")

        expected_ids = {
            question["id"] for question in quiz["questions"]
        }

        if set(request.answers.keys()) != expected_ids:
            raise HTTPException(
                status_code=400,
                detail="Submit exactly one answer for every question."
            )

        result = submit_quiz(
            session_id=session_id,
            user_id=current_user["id"],
            answers=request.answers
        )

        return MCQResult(**result)

    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Quiz submission failed due to an unexpected server error."
        ) from error

