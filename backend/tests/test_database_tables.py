from app.db.database import get_connection


def test_database_tables():
    connection = get_connection()

    tables = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' ORDER BY name"
    ).fetchall()

    print("Database tables:")

    for table in tables:
        print(table["name"])

    connection.close()


if __name__ == "__main__":
    test_database_tables()