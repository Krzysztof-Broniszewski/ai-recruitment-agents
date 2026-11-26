import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row
    )


if __name__ == "__main__":
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    has_table_privilege('candidate.profile', 'SELECT') AS can_select,
                    has_table_privilege('candidate.profile', 'INSERT') AS can_insert,
                    has_table_privilege('candidate.profile', 'UPDATE') AS can_update,
                    has_table_privilege('candidate.profile', 'DELETE') AS can_delete;
            """)

            print(cur.fetchone())

            cur.execute("""
                SELECT first_name, last_name
                FROM candidate.profile;
            """)
            print(cur.fetchall())