import json
import uuid

from app.db.database import get_connection


def create_quiz_session(
    user_id: str,
    document_id: str,
    difficulty: str,
    questions: list[dict]
) -> str:
    session_id = str(uuid.uuid4())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO quiz_sessions (
                id, user_id, document_id, difficulty, total_questions
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, user_id, document_id, difficulty, len(questions))
        )

        for index, question in enumerate(questions, start=1):
            connection.execute(
                """
                INSERT INTO quiz_questions (
                    session_id, question_order, question,
                    options_json, correct_answer, explanation
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    index,
                    question["question"],
                    json.dumps(question["options"]),
                    question["correct_answer"],
                    question["explanation"]
                )
            )

    return session_id


def get_quiz_for_user(session_id: str, user_id: str):
    with get_connection() as connection:
        session = connection.execute(
            """
            SELECT *
            FROM quiz_sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if session is None:
            return None

        questions = connection.execute(
            """
            SELECT id, question_order, question, options_json
            FROM quiz_questions
            WHERE session_id = ?
            ORDER BY question_order
            """,
            (session_id,)
        ).fetchall()

    return {
        "session": dict(session),
        "questions": [
            {
                "id": row["question_order"],
                "question": row["question"],
                "options": json.loads(row["options_json"])
            }
            for row in questions
        ]
    }


def submit_quiz(
    session_id: str,
    user_id: str,
    answers: dict[int, str]
):
    with get_connection() as connection:
        session = connection.execute(
            """
            SELECT *
            FROM quiz_sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if session is None:
            return None

        if session["status"] == "submitted":
            raise ValueError("This quiz has already been submitted.")

        questions = connection.execute(
            """
            SELECT *
            FROM quiz_questions
            WHERE session_id = ?
            ORDER BY question_order
            """,
            (session_id,)
        ).fetchall()

        results = []
        score = 0

        for question in questions:
            question_id = question["question_order"]
            selected = answers.get(question_id)
            correct = question["correct_answer"]
            is_correct = selected == correct

            if is_correct:
                score += 1

            connection.execute(
                """
                UPDATE quiz_questions
                SET selected_answer = ?, is_correct = ?
                WHERE id = ?
                """,
                (selected, int(is_correct), question["id"])
            )

            results.append({
                "id": question_id,
                "question": question["question"],
                "options": json.loads(question["options_json"]),
                "selected_answer": selected,
                "correct_answer": correct,
                "is_correct": is_correct,
                "explanation": question["explanation"]
            })

        connection.execute(
            """
            UPDATE quiz_sessions
            SET status = 'submitted',
                score = ?,
                submitted_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (score, session_id, user_id)
        )

    return {
        "session_id": session_id,
        "score": score,
        "total_questions": len(questions),
        "percentage": round(score / len(questions) * 100, 2)
            if questions else 0,
        "results": results
    }


def get_user_quiz_sessions(user_id: str) -> list[dict]:
    """List quiz sessions owned by the user."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                sessions.id,
                sessions.document_id,
                documents.original_filename AS document_name,
                sessions.difficulty,
                sessions.total_questions,
                sessions.status,
                sessions.score,
                sessions.created_at,
                sessions.submitted_at
            FROM quiz_sessions AS sessions
            INNER JOIN documents
                ON documents.id = sessions.document_id
            WHERE sessions.user_id = ?
            ORDER BY sessions.created_at DESC, sessions.id DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_quiz_export_data(session_id: str, user_id: str) -> dict | None:
    """Retrieve complete quiz data only for its owner."""

    with get_connection() as connection:
        session = connection.execute(
            """
            SELECT
                sessions.*,
                documents.original_filename AS document_name
            FROM quiz_sessions AS sessions
            INNER JOIN documents
                ON documents.id = sessions.document_id
            WHERE sessions.id = ? AND sessions.user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if session is None:
            return None

        rows = connection.execute(
            """
            SELECT
                question_order,
                question,
                options_json,
                correct_answer,
                explanation,
                selected_answer,
                is_correct
            FROM quiz_questions
            WHERE session_id = ?
            ORDER BY question_order
            """,
            (session_id,)
        ).fetchall()

    return {
        "session": dict(session),
        "questions": [
            {
                "id": row["question_order"],
                "question": row["question"],
                "options": json.loads(row["options_json"]),
                "correct_answer": row["correct_answer"],
                "explanation": row["explanation"],
                "selected_answer": row["selected_answer"],
                "is_correct": (
                    bool(row["is_correct"])
                    if row["is_correct"] is not None
                    else None
                )
            }
            for row in rows
        ]
    }
