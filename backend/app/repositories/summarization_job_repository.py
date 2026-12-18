from app.db.database import get_connection


def create_summarization_job(
    job_id: str,
    user_id: str,
    document_id: str
) -> dict:
    """Create a new pending summarization job."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO summarization_jobs (
                id, user_id, document_id, status, progress
            )
            VALUES (?, ?, ?, 'pending', 0)
            """,
            (job_id, user_id, document_id)
        )

        row = connection.execute(
            """
            SELECT *
            FROM summarization_jobs
            WHERE id = ? AND user_id = ?
            """,
            (job_id, user_id)
        ).fetchone()

    return dict(row)


def update_summarization_job(
    job_id: str,
    user_id: str,
    status: str,
    progress: int,
    summary: str | None = None,
    error: str | None = None
) -> bool:
    """Update a job only when it belongs to the given user."""

    allowed_statuses = {
        "pending", "processing", "completed", "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid summarization job status.")

    if not 0 <= progress <= 100:
        raise ValueError("Progress must be between 0 and 100.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE summarization_jobs
            SET status = ?, progress = ?, summary = ?, error = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (status, progress, summary, error, job_id, user_id)
        )

    return cursor.rowcount > 0


def get_summarization_job(
    job_id: str,
    user_id: str
) -> dict | None:
    """Retrieve a summarization job only for its owner."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM summarization_jobs
            WHERE id = ? AND user_id = ?
            """,
            (job_id, user_id)
        ).fetchone()

    return dict(row) if row is not None else None


def get_summarization_jobs(user_id: str) -> list[dict]:
    """Retrieve summary history belonging to one user."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                jobs.*,
                documents.original_filename AS document_name
            FROM summarization_jobs AS jobs
            INNER JOIN documents
                ON documents.id = jobs.document_id
            WHERE jobs.user_id = ?
            ORDER BY jobs.created_at DESC, jobs.id DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]
