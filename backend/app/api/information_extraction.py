
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import get_current_user
from app.services.information_extraction_service import extract_information


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/extraction",
    tags=["Information Extraction"]
)


ALLOWED_CATEGORIES = {
    "people",
    "organizations",
    "locations",
    "dates_and_events",
    "technical_concepts",
    "key_facts",
    "numerical_values",
}


class InformationExtractionRequest(BaseModel):
    document_id: str = Field(min_length=1)
    categories: list[str] = Field(default_factory=list)

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, categories):
        normalized = []

        for category in categories:
            category = category.strip().lower()

            if category not in ALLOWED_CATEGORIES:
                raise ValueError(
                    f"Unsupported extraction category: {category}"
                )

            if category not in normalized:
                normalized.append(category)

        return normalized


class ExtractedInformationItem(BaseModel):
    value: str
    category: str
    description: str
    source_page: int | None = None
    source_chunk: int | None = None
    confidence: float = Field(ge=0.0, le=1.0)


class InformationExtractionResponse(BaseModel):
    document_id: str
    document_name: str
    total_items: int
    extracted_information: dict[
        str,
        list[ExtractedInformationItem]
    ]


@router.post(
    "/extract",
    response_model=InformationExtractionResponse
)
async def extract_document_information(
    request: InformationExtractionRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = await extract_information(
            document_id=request.document_id,
            user_id=current_user["id"],
            categories=request.categories
        )

        return InformationExtractionResponse(**result)

    except HTTPException:
        raise

    except ValueError as error:
        logger.warning(
            "Information extraction validation error: %s",
            error
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except TimeoutError as error:
        logger.exception(
            "Information extraction timed out. Document ID: %s",
            request.document_id
        )

        raise HTTPException(
            status_code=504,
            detail="Information extraction timed out. Try again."
        ) from error

    except RuntimeError as error:
        logger.exception(
            "Information extraction runtime failure. Document ID: %s",
            request.document_id
        )

        raise HTTPException(
            status_code=503,
            detail="Information extraction is temporarily unavailable. Please try again."
        ) from error

    except Exception as error:
        logger.exception(
            "Unexpected information extraction failure. Document ID: %s",
            request.document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Information extraction failed due to an unexpected server error."
        ) from error
