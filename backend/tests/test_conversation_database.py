
from app.db.database import (
    initialize_database,
    get_connection,
    DB_PATH
)


def test_conversation_tables():

    # Initialize all database tables.
    initialize_database()

    print("Database initialized successfully!")
    print("Database location:", DB_PATH)

    # Connect to the database.
    with get_connection() as connection:

        # Retrieve all table names.
        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        table_names = [row["name"] for row in tables]

        print("\nTables found:")

        for table in table_names:
            print("-", table)

        # Verify conversation tables.
        assert "conversations" in table_names
        assert "conversation_messages" in table_names

        # Verify existing tables still exist.
        assert "documents" in table_names
        assert "document_chunks" in table_names
        assert "embeddings" in table_names

    print("\nAll five database tables exist!")
    print("Conversation database test passed!")


if __name__ == "__main__":
    test_conversation_tables()