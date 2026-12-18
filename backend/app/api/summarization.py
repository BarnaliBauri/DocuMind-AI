
from uuid import uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException
)
from pydantic import BaseModel

from app.core.dependencies import get_current_user
from app.repositories.document_repository import get_document_by_id
from app.repositories.summarization_job_repository import (
    create_summarization_job,
    get_summarization_job
)
from app.services.summarization_worker import (
    process_summarization_job
)


router = APIRouter(
    prefix="/api/summarization",
    tags=["AI Summarization"]
)


class SummaryRequest(BaseModel):
    document_id: str


@router.post("/generate", status_code=202)
async def generate_summary(
    request: SummaryRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    Start a background summarization job.
    """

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

    job_id = str(uuid4())

    job = create_summarization_job(
        job_id=job_id,
        user_id=current_user["id"],
        document_id=request.document_id
    )

    background_tasks.add_task(
        process_summarization_job,
        job_id,
        current_user["id"],
        request.document_id
    )

    return {
        "job_id": job["id"],
        "document_id": job["document_id"],
        "status": job["status"],
        "progress": job["progress"],
        "message": "Summarization job started."
    }


@router.get("/jobs")
async def list_summary_jobs(
    current_user: dict = Depends(get_current_user)
):
    """List summarization jobs belonging to the current user."""

    from app.repositories.summarization_job_repository import (
        get_summarization_jobs
    )

    return {
        "jobs": get_summarization_jobs(current_user["id"])
    }


@router.get("/jobs/{job_id}")
async def get_summary_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve a summarization job belonging to the current user.
    """

    job = get_summarization_job(
        job_id,
        current_user["id"]
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Summarization job not found."
        )

    return job
