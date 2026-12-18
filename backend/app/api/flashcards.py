from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user

from app.services.flashcard_service import generate_flashcards

from app.repositories.flashcard_repository import (
    get_flashcard_set_for_user,
    get_flashcard_sets_for_user
)


router = APIRouter(
    prefix="/api/flashcards",
    tags=["Flashcard Generation"]
)


class FlashcardRequest(BaseModel):
    document_id: str = Field(min_length=1)
    card_count: int = Field(default=5, ge=1, le=15)
    difficulty: str = Field(default="medium")


class FlashcardItem(BaseModel):
    question: str
    answer: str


class FlashcardResponse(BaseModel):
    set_id: str
    document_id: str
    document_name: str
    difficulty: str
    total_cards: int
    cards: list[FlashcardItem]


@router.post("/generate", response_model=FlashcardResponse)
async def generate_document_flashcards(
    request: FlashcardRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = await generate_flashcards(
            document_id=request.document_id,
            user_id=current_user["id"],
            card_count=request.card_count,
            difficulty=request.difficulty
        )

        return FlashcardResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="Flashcard generation is temporarily unavailable. Please try again."
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Flashcard generation failed due to an unexpected server error."
        ) from error


@router.get("/sets")
async def list_document_flashcard_sets(
    current_user: dict = Depends(get_current_user)
):
    return {
        "sets": get_flashcard_sets_for_user(
            user_id=current_user["id"]
        )
    }


@router.get("/{set_id}")
async def get_document_flashcards(
    set_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = get_flashcard_set_for_user(
        set_id=set_id,
        user_id=current_user["id"]
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Flashcard set not found."
        )

    return {
        "set_id": result["set"]["id"],
        "document_id": result["set"]["document_id"],
        "document_name": result["set"]["document_name"],
        "difficulty": result["set"]["difficulty"],
        "total_cards": result["set"]["total_cards"],
        "created_at": result["set"]["created_at"],
        "cards": [
            {
                "id": card["id"],
                "question": card["question"],
                "answer": card["answer"],
                "card_order": card["card_order"]
            }
            for card in result["cards"]
        ]
    }
