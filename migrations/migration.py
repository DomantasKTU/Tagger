import sqlite3
from pathlib import Path


DB_PATH = "new.sqlite"
MIGRATIONS_DIR = Path("./")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_current_version(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER NOT NULL
        )
    """)

    row = conn.execute(
        "SELECT version FROM schema_version LIMIT 1"
    ).fetchone()

    if row is None:
        conn.execute("INSERT INTO schema_version (version) VALUES (0)")
        return 0

    return row[0]


def migrate():
    with get_connection() as conn:
        current_version = get_current_version(conn)

        migrations = sorted(MIGRATIONS_DIR.glob("*.sql"))

        for migration in migrations:
            version = int(migration.stem.split("_")[0])

            if version <= current_version:
                continue

            print(f"Applying migration {migration.name}")

            sql = migration.read_text()
            conn.executescript(sql)

            conn.execute(
                "UPDATE schema_version SET version = ?",
                (version,)
            )

            current_version = version

        conn.commit()


if __name__ == "__main__":
    migrate()

