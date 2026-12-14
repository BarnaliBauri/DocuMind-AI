
import sqlite3
from pathlib import Path


# Get the backend directory
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Database storage directory
STORAGE_DIR = BACKEND_DIR / "storage"

# Create storage directory if it doesn't exist
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# SQLite database file location
DB_PATH = STORAGE_DIR / "documind.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)

    # Enable foreign-key constraints for this connection
    connection.execute("PRAGMA foreign_keys = ON")

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """
    Create and initialize all DocuMind AI database tables.
    Also apply safe migrations to existing databases.
    """

    with get_connection() as connection:

        # ------------------------------------------
        # USERS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # DOCUMENT CHUNKS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                page_number INTEGER,
                text TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(document_id, chunk_index)
            )
        """)

        # ------------------------------------------
        # DOCUMENTS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users(id),
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                total_pages INTEGER,
                total_chunks INTEGER NOT NULL DEFAULT 0,
                processing_status TEXT NOT NULL DEFAULT 'completed',
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # DOCUMENT OWNERSHIP MIGRATION
        # ------------------------------------------

        document_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
        }

        if "user_id" not in document_columns:
            connection.execute("""
                ALTER TABLE documents
                ADD COLUMN user_id TEXT REFERENCES users(id)
            """)

        # ------------------------------------------
        # DOCUMENT OWNERSHIP INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_documents_user_id
            ON documents(user_id)
        """)

        # ------------------------------------------
        # EMBEDDINGS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                embedding TEXT NOT NULL,
                model_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(document_id, chunk_index),

                FOREIGN KEY (document_id, chunk_index)
                REFERENCES document_chunks (document_id, chunk_index)
                ON DELETE CASCADE
            )
        """)

        # ------------------------------------------
        # DOCUMENT CHUNKS INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_document_chunks_document_id
            ON document_chunks(document_id)
        """)

        # ------------------------------------------
        # CONVERSATIONS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # CONVERSATION OWNERSHIP MIGRATION
        # ------------------------------------------

        conversation_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()
        }

        if "user_id" not in conversation_columns:
            connection.execute("""
                ALTER TABLE conversations
                ADD COLUMN user_id TEXT REFERENCES users(id)
            """)

        # ------------------------------------------
        # CONVERSATION OWNERSHIP INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_conversations_user_id
            ON conversations(user_id)
        """)

        # ------------------------------------------
        # CONVERSATION MESSAGES TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
            )
        """)

        # ------------------------------------------
        # SUMMARIZATION JOBS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS summarization_jobs (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                document_id TEXT NOT NULL REFERENCES documents(id)
                    ON DELETE CASCADE,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending',
                        'processing',
                        'completed',
                        'failed'
                    )),
                progress INTEGER NOT NULL DEFAULT 0
                    CHECK(progress >= 0 AND progress <= 100),
                summary TEXT,
                error TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # SUMMARIZATION JOBS INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_summarization_jobs_user_id
            ON summarization_jobs(user_id)
        """)

        # ------------------------------------------
        # CONVERSATION MESSAGES INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_conversation_messages_conversation_id
            ON conversation_messages(conversation_id)
        """)

        # ------------------------------------------
        # QUIZ SESSIONS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS quiz_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                document_id TEXT NOT NULL REFERENCES documents(id)
                    ON DELETE CASCADE,
                difficulty TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'submitted')),
                score INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                submitted_at TEXT
            )
        """)

        # ------------------------------------------
        # QUIZ QUESTIONS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL REFERENCES quiz_sessions(id)
                    ON DELETE CASCADE,
                question_order INTEGER NOT NULL,
                question TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                explanation TEXT NOT NULL,
                selected_answer TEXT,
                is_correct INTEGER,
                UNIQUE(session_id, question_order)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_quiz_sessions_user_id
            ON quiz_sessions(user_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_quiz_questions_session_id
            ON quiz_questions(session_id)
        """)

        # ------------------------------------------
        # SAVE DATABASE CHANGES
        # ------------------------------------------

        connection.commit()