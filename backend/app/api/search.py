
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user

from app.services.multi_document_search_service import (
    multi_document_search
)


router = APIRouter(
    prefix="/api/search",
    tags=["Semantic Search"]
)


class SemanticSearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=2000,
        description="Natural language search query"
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of results"
    )

    min_similarity: float = Field(
        default=0.30,
        ge=0.0,
        le=1.0,
        description="Minimum cosine similarity score"
    )


@router.post("/")
async def search_documents(
    request: SemanticSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Search only completed documents belonging
    to the authenticated user.
    """

    try:
        results = multi_document_search(
            query=request.query,
            user_id=current_user["id"],
            top_k=request.top_k,
            min_similarity=request.min_similarity
        )

        return {
            "query": request.query,
            "total_results": len(results),
            "top_k": request.top_k,
            "min_similarity": request.min_similarity,
            "results": results
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during semantic search."
        )