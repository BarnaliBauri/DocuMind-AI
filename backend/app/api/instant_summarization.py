
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.services.instant_summary_service import generate_instant_summary


router = APIRouter(
    prefix="/api/instant-summarization",
    tags=["Instant Summarization"]
)


class InstantSummaryRequest(BaseModel):
    document_id: str
    max_sentences: int = Field(default=8, ge=1, le=20)


@router.post("/generate")
def generate_instant_document_summary(
    request: InstantSummaryRequest,
    current_user: dict = Depends(get_current_user)
):
    document = get_document_by_id(
        request.document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    if document["processing_status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail="Document processing is not completed."
        )

    chunks = get_chunks_by_document(request.document_id)

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No document content is available."
        )

    try:
        summary = generate_instant_summary(
            chunks,
            max_sentences=request.max_sentences
        )

        return {
            "document_id": request.document_id,
            "summary": summary,
            "summary_type": "instant_extractive",
            "total_chunks": len(chunks),
            "message": "Instant summary generated successfully."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )