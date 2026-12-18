
import logging

from app.repositories.document_repository import get_document_by_id
from app.repositories.chunk_repository import get_chunks_by_document
from app.repositories.summarization_job_repository import (
    update_summarization_job
)
from app.services.summarization_service import (
    generate_document_summary
)

logger = logging.getLogger(__name__)


async def process_summarization_job(
    job_id: str,
    user_id: str,
    document_id: str
) -> None:

    try:
        update_summarization_job(
            job_id=job_id,
            user_id=user_id,
            status="processing",
            progress=5
        )

        document = get_document_by_id(document_id, user_id)

        if document is None:
            raise ValueError("Document not found.")

        if document["processing_status"] != "completed":
            raise ValueError("Document processing is not completed.")

        chunks = get_chunks_by_document(document_id)

        if not chunks:
            raise ValueError("No document content found.")

        # Called after each completed summarization batch.
        def report_progress(progress: int) -> None:
            update_summarization_job(
                job_id=job_id,
                user_id=user_id,
                status="processing",
                progress=progress
            )

        summary = await generate_document_summary(
            chunks,
            progress_callback=report_progress
        )

        if not summary or not summary.strip():
            raise ValueError("The AI generated an empty summary.")

        update_summarization_job(
            job_id=job_id,
            user_id=user_id,
            status="completed",
            progress=100,
            summary=summary
        )

    except Exception as error:
        logger.exception(
            "Summarization job %s failed",
            job_id
        )

        update_summarization_job(
            job_id=job_id,
            user_id=user_id,
            status="failed",
            progress=0,
            error=str(error)
        )