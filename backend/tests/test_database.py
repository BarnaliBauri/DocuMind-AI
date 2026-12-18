
from app.db.database import (
    initialize_database,
    get_connection,
    DB_PATH
)


def test_database_initialization():
    # Create database tables if they do not exist
    initialize_database()

    # Check database file
    assert DB_PATH.exists(), "Database file was not created!"

    # Check both tables
    with get_connection() as connection:
        result = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name IN ('documents', 'document_chunks')
            ORDER BY name
        """).fetchall()

    table_names = [row["name"] for row in result]

    assert "documents" in table_names, "documents table was not created!"
    assert "document_chunks" in table_names, "document_chunks table is missing!"

    print("Database initialized successfully!")
    print(f"Database location: {DB_PATH}")
    print("\nTables found:")

    for table in table_names:
        print(f"- {table}")

    print("\nBoth database tables exist!")


if __name__ == "__main__":
    test_database_initialization()