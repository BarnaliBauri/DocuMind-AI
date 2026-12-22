
import os
import re
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
BACKEND_DIR_FOR_ENV = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR_FOR_ENV / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


# Get the backend directory
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Database storage directory
STORAGE_DIR = BACKEND_DIR / "storage"

# Create storage directory if it doesn't exist
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# SQLite database file location
DB_PATH = STORAGE_DIR / "documind.db"


class ClosingConnection(sqlite3.Connection):
    """SQLite connection that closes after its context manager exits."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


class PostgresConnection:
    """Small compatibility adapter for the repository's qmark SQL."""
    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql, params=()):
        sql = sql.strip()
        pragma = re.fullmatch(r"PRAGMA\s+table_info\((\w+)\)", sql, re.I)
        if pragma:
            table = pragma.group(1)
            return self.raw.execute(
                "SELECT column_name AS name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = %s",
                (table,),
            )
        sql = re.sub(r"\s+COLLATE\s+NOCASE", "", sql, flags=re.I)
        sql = re.sub(r"INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", sql, flags=re.I)
        sql = sql.replace("?", "%s")
        return self.raw.execute(sql, params)

    def executemany(self, sql, params_seq):
        sql = re.sub(r"\s+COLLATE\s+NOCASE", "", sql, flags=re.I)
        sql = sql.replace("?", "%s")
        return self.raw.executemany(sql, params_seq)

    def commit(self):
        self.raw.commit()

    def __getattr__(self, name):
        return getattr(self.raw, name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type:
                self.raw.rollback()
            else:
                self.raw.commit()
        finally:
            self.raw.close()
        return False


def get_connection():
    if DATABASE_URL:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL mode requires psycopg[binary].") from exc
        database_url = DATABASE_URL
        if "sslmode=" not in database_url:
            database_url += "&sslmode=require" if "?" in database_url else "?sslmode=require"
        raw = psycopg.connect(database_url, row_factory=dict_row, connect_timeout=15)
        return PostgresConnection(raw)

    connection = sqlite3.connect(
        DB_PATH,
        timeout=30,
        factory=ClosingConnection,
    )

    # Enable foreign-key constraints for this connection
    connection.execute("PRAGMA foreign_keys = ON")

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """
    Create and initialize all DocuMind AI database tables.
    Also apply safe migrations to existing databases.
    """

    if DATABASE_URL:
        _initialize_postgres_database()
        return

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
        # FLASHCARD SETS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS flashcard_sets (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id),
                document_id TEXT NOT NULL REFERENCES documents(id)
                    ON DELETE CASCADE,
                difficulty TEXT NOT NULL
                    CHECK(difficulty IN ('easy', 'medium', 'hard')),
                total_cards INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # FLASHCARDS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                set_id TEXT NOT NULL REFERENCES flashcard_sets(id)
                    ON DELETE CASCADE,
                card_order INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                UNIQUE(set_id, card_order)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_flashcard_sets_user_id
            ON flashcard_sets(user_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_flashcards_set_id
            ON flashcards(set_id)
        """)

        # ------------------------------------------
        # RESEARCH REPORTS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS research_reports (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id)
                    ON DELETE CASCADE,
                title TEXT NOT NULL,
                document_ids TEXT NOT NULL,
                report_type TEXT NOT NULL DEFAULT 'comprehensive',
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # RESEARCH REPORTS INDEX
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_research_reports_user_id
            ON research_reports(user_id)
        """)

        # ------------------------------------------
        # COLLECTIONS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS collections (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id)
                    ON DELETE CASCADE,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, name)
            )
        """)

        # ------------------------------------------
        # COLLECTION DOCUMENTS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS collection_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                collection_id TEXT NOT NULL
                    REFERENCES collections(id) ON DELETE CASCADE,
                document_id TEXT NOT NULL
                    REFERENCES documents(id) ON DELETE CASCADE,
                added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(collection_id, document_id)
            )
        """)

        # ------------------------------------------
        # COLLECTIONS INDEXES
        # ------------------------------------------

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_collections_user_id
            ON collections(user_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_collection_documents_collection_id
            ON collection_documents(collection_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_collection_documents_document_id
            ON collection_documents(document_id)
        """)

        # ------------------------------------------
        # SAVE DATABASE CHANGES
        # ------------------------------------------

        connection.commit()


def _initialize_postgres_database():
    """Create the same application schema on Supabase PostgreSQL."""
    statements = [
        "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE TABLE IF NOT EXISTS document_chunks (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, document_id TEXT NOT NULL, chunk_index INTEGER NOT NULL, page_number INTEGER, text TEXT NOT NULL, created_at TEXT DEFAULT (CURRENT_TIMESTAMP::text), UNIQUE(document_id, chunk_index))",
        "CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), original_filename TEXT NOT NULL, stored_filename TEXT NOT NULL, file_type TEXT NOT NULL, file_size BIGINT NOT NULL, total_pages INTEGER, total_chunks INTEGER NOT NULL DEFAULT 0, processing_status TEXT NOT NULL DEFAULT 'completed', uploaded_at TEXT DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE INDEX IF NOT EXISTS idx_documents_user_id ON documents(user_id)",
        "CREATE TABLE IF NOT EXISTS embeddings (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, document_id TEXT NOT NULL, chunk_index INTEGER NOT NULL, embedding TEXT NOT NULL, model_name TEXT NOT NULL, created_at TEXT DEFAULT (CURRENT_TIMESTAMP::text), UNIQUE(document_id, chunk_index), FOREIGN KEY (document_id, chunk_index) REFERENCES document_chunks(document_id, chunk_index) ON DELETE CASCADE)",
        "CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks(document_id)",
        "CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, created_at TEXT DEFAULT (CURRENT_TIMESTAMP::text), updated_at TEXT DEFAULT (CURRENT_TIMESTAMP::text), user_id TEXT REFERENCES users(id))",
        "CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id)",
        "CREATE TABLE IF NOT EXISTS conversation_messages (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role TEXT NOT NULL CHECK(role IN ('user','assistant')), content TEXT NOT NULL, created_at TEXT DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE INDEX IF NOT EXISTS idx_conversation_messages_conversation_id ON conversation_messages(conversation_id)",
        "CREATE TABLE IF NOT EXISTS summarization_jobs (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','processing','completed','failed')), progress INTEGER NOT NULL DEFAULT 0 CHECK(progress >= 0 AND progress <= 100), summary TEXT, error TEXT, created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE INDEX IF NOT EXISTS idx_summarization_jobs_user_id ON summarization_jobs(user_id)",
        "CREATE TABLE IF NOT EXISTS quiz_sessions (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, difficulty TEXT NOT NULL, total_questions INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','submitted')), score INTEGER, created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), submitted_at TEXT)",
        "CREATE TABLE IF NOT EXISTS quiz_questions (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, session_id TEXT NOT NULL REFERENCES quiz_sessions(id) ON DELETE CASCADE, question_order INTEGER NOT NULL, question TEXT NOT NULL, options_json TEXT NOT NULL, correct_answer TEXT NOT NULL, explanation TEXT NOT NULL, selected_answer TEXT, is_correct INTEGER, UNIQUE(session_id, question_order))",
        "CREATE INDEX IF NOT EXISTS idx_quiz_sessions_user_id ON quiz_sessions(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_quiz_questions_session_id ON quiz_questions(session_id)",
        "CREATE TABLE IF NOT EXISTS flashcard_sets (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, difficulty TEXT NOT NULL CHECK(difficulty IN ('easy','medium','hard')), total_cards INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE TABLE IF NOT EXISTS flashcards (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, set_id TEXT NOT NULL REFERENCES flashcard_sets(id) ON DELETE CASCADE, card_order INTEGER NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL, UNIQUE(set_id, card_order))",
        "CREATE INDEX IF NOT EXISTS idx_flashcard_sets_user_id ON flashcard_sets(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_flashcards_set_id ON flashcards(set_id)",
        "CREATE TABLE IF NOT EXISTS research_reports (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, title TEXT NOT NULL, document_ids TEXT NOT NULL, report_type TEXT NOT NULL DEFAULT 'comprehensive', content TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text))",
        "CREATE INDEX IF NOT EXISTS idx_research_reports_user_id ON research_reports(user_id)",
        "CREATE TABLE IF NOT EXISTS collections (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), UNIQUE(user_id, name))",
        "CREATE TABLE IF NOT EXISTS collection_documents (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, added_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text), UNIQUE(collection_id, document_id))",
        "CREATE INDEX IF NOT EXISTS idx_collection_documents_collection_id ON collection_documents(collection_id)",
        "CREATE INDEX IF NOT EXISTS idx_collection_documents_document_id ON collection_documents(document_id)",
        "CREATE INDEX IF NOT EXISTS idx_collections_user_id ON collections(user_id)",
    ]
    with get_connection() as connection:
        for statement in statements:
            connection.execute(statement)
