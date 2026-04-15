from pathlib import Path

import pymysql

from config import DB_CONFIG


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SQL_FILE = PROJECT_ROOT / "groupX_insert_sql.txt"


def get_connection(use_database=True):
    """Create and return a PyMySQL connection."""
    connection_kwargs = {
        "host": DB_CONFIG["host"],
        "port": DB_CONFIG["port"],
        "user": DB_CONFIG["user"],
        "password": DB_CONFIG["password"],
        "charset": DB_CONFIG["charset"],
        "cursorclass": pymysql.cursors.DictCursor,
        "autocommit": False,
    }

    if use_database:
        connection_kwargs["database"] = DB_CONFIG["database"]

    return pymysql.connect(**connection_kwargs)


def split_sql_statements(sql_text):
    """Split SQL text into executable statements."""
    cleaned_lines = []

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()

        if not stripped or stripped.startswith("--"):
            continue

        cleaned_lines.append(raw_line)

    statements = []
    current = []
    in_single_quote = False
    in_double_quote = False

    for char in "\n".join(cleaned_lines):
        if char == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
        elif char == '"' and not in_single_quote:
            in_double_quote = not in_double_quote

        if char == ";" and not in_single_quote and not in_double_quote:
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
            continue

        current.append(char)

    tail = "".join(current).strip()
    if tail:
        statements.append(tail)

    return statements


def initialize_database(sql_file_path=None):
    """
    Rebuild the database from the shared SQL file.

    This drops and recreates the schema, so it is intended for
    first-time setup or reset on each teammate's computer.
    """
    sql_path = Path(sql_file_path) if sql_file_path else DEFAULT_SQL_FILE

    if not sql_path.exists():
        raise FileNotFoundError(f"SQL file not found: {sql_path}")

    sql_text = sql_path.read_text(encoding="utf-8")
    statements = split_sql_statements(sql_text)

    connection = get_connection(use_database=False)
    try:
        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def database_exists():
    """Check whether the configured database already exists."""
    connection = get_connection(use_database=False)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT SCHEMA_NAME
                FROM INFORMATION_SCHEMA.SCHEMATA
                WHERE SCHEMA_NAME = %s
                """,
                (DB_CONFIG["database"],),
            )
            return cursor.fetchone() is not None
    finally:
        connection.close()
