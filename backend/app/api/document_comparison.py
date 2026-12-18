
import httpx

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.services.document_comparison_service import compare_documents


router = APIRouter(
    prefix="/api/comparison",
    tags=["Document Comparison"]
)


class ComparisonRequest(BaseModel):
    document_ids: list[str] = Field(
        min_length=2,
        max_length=2
    )


class ComparedDocument(BaseModel):
    document_id: str
    document_name: str
    pages: int


class ComparisonResponse(BaseModel):
    documents: list[ComparedDocument]
    comparison: str
    analyzed_chunks: int


@router.post(
    "/compare",
    response_model=ComparisonResponse
)
async def compare_selected_documents(
    request: ComparisonRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = await compare_documents(
            document_ids=request.document_ids,
            user_id=current_user["id"]
        )

        return ComparisonResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="Ollama took too long to generate the comparison."
        ) from error

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=503,
            detail="The AI service is temporarily unavailable. Please try again."
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="Comparison could not be completed. Please try again."
        ) from error

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Comparison failed due to an unexpected server error."
        ) from error