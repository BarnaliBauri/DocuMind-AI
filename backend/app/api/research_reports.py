
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user

from app.services.research_report_service import (
    generate_research_report,
)

from app.services.document_insights_service import (
    generate_document_insights,
)

from app.services.research_comparison_service import (
    compare_research_documents,
)

from app.services.knowledge_discovery_service import (
    discover_knowledge,
)

from app.repositories.research_report_repository import (
    get_all_research_reports,
    get_research_report_by_id,
    delete_research_report,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/reports",
    tags=["AI Research Reports"]
)


class ResearchReportRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1, max_length=5)
    report_type: str = "comprehensive"


class DocumentInsightsRequest(BaseModel):
    document_id: str = Field(min_length=1)


class ResearchComparisonRequest(BaseModel):
    document_ids: list[str] = Field(min_length=2, max_length=5)
    research_question: str | None = Field(
        default=None,
        max_length=500,
    )


class KnowledgeDiscoveryRequest(BaseModel):
    document_ids: list[str] = Field(min_length=2, max_length=5)


@router.post("/generate")
async def create_research_report(
    request: ResearchReportRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        return await generate_research_report(
            document_ids=request.document_ids,
            user_id=current_user["id"],
            report_type=request.report_type,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="Research report generation failed."
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the research report."
        ) from error


@router.post("/insights")
async def create_document_insights(
    request: DocumentInsightsRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        return await generate_document_insights(
            document_id=request.document_id,
            user_id=current_user["id"],
        )

    except ValueError as error:
        status_code = (
            404
            if str(error) == "Document not found."
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        logger.exception(
            "Document insights generation failed with RuntimeError."
        )

        raise HTTPException(
            status_code=503,
            detail="Document insights generation failed."
        ) from error

    except Exception as error:
        logger.exception(
            "Unexpected error during document insights generation."
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating document insights."
        ) from error


@router.post("/compare")
async def create_research_comparison(
    request: ResearchComparisonRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        return await compare_research_documents(
            document_ids=request.document_ids,
            user_id=current_user["id"],
            research_question=request.research_question,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        logger.exception(
            "Research comparison generation failed with RuntimeError."
        )

        raise HTTPException(
            status_code=503,
            detail="Research comparison generation failed."
        ) from error

    except Exception as error:
        logger.exception(
            "Unexpected error during research comparison generation."
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the research comparison."
        ) from error


@router.post("/knowledge-discovery")
async def create_knowledge_discovery(
    request: KnowledgeDiscoveryRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        return await discover_knowledge(
            document_ids=request.document_ids,
            user_id=current_user["id"],
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="Knowledge discovery could not be completed."
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during knowledge discovery."
        ) from error


@router.get("/")
def list_research_reports(
    current_user: dict = Depends(get_current_user)
):
    return {
        "reports": get_all_research_reports(
            user_id=current_user["id"]
        )
    }


@router.get("/{report_id}")
def get_research_report(
    report_id: str,
    current_user: dict = Depends(get_current_user)
):
    report = get_research_report_by_id(
        report_id=report_id,
        user_id=current_user["id"]
    )

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Research report not found."
        )

    return report


@router.delete("/{report_id}")
def remove_research_report(
    report_id: str,
    current_user: dict = Depends(get_current_user)
):
    deleted = delete_research_report(
        report_id=report_id,
        user_id=current_user["id"]
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Research report not found."
        )

    return {
        "message": "Research report deleted successfully."
    }