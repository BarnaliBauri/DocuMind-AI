import json

from app.db.database import get_connection


def save_research_report(
    report_id: str,
    user_id: str,
    title: str,
    document_ids: list[str],
    report_type: str,
    content: str,
) -> dict:

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO research_reports (
                id,
                user_id,
                title,
                document_ids,
                report_type,
                content
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                report_id,
                user_id,
                title,
                json.dumps(document_ids),
                report_type,
                content,
            ),
        )

    return get_research_report_by_id(report_id, user_id)


def get_all_research_reports(user_id: str) -> list[dict]:

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                user_id,
                title,
                document_ids,
                report_type,
                created_at,
                updated_at
            FROM research_reports
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()

    reports = []

    for row in rows:
        report = dict(row)
        report["document_ids"] = json.loads(report["document_ids"])
        reports.append(report)

    return reports


def get_research_report_by_id(
    report_id: str,
    user_id: str,
) -> dict | None:

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM research_reports
            WHERE id = ? AND user_id = ?
            """,
            (report_id, user_id),
        ).fetchone()

    if row is None:
        return None

    report = dict(row)
    report["document_ids"] = json.loads(report["document_ids"])

    return report


def delete_research_report(
    report_id: str,
    user_id: str,
) -> bool:

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM research_reports
            WHERE id = ? AND user_id = ?
            """,
            (report_id, user_id),
        )

        return cursor.rowcount > 0
