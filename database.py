import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


def _create_connection(user, password):
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=user,
        password=password,
        row_factory=dict_row
    )


def get_connection():
    return _create_connection(
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


def get_collector_connection():
    return _create_connection(
        user=os.getenv("COLLECTOR_DB_USER"),
        password=os.getenv("COLLECTOR_DB_PASSWORD")
    )

def get_manager_connection():
    return _create_connection(
        user=os.getenv("MANAGER_DB_USER"),
        password=os.getenv("MANAGER_DB_PASSWORD")
    )

def get_tracker_connection():
    return _create_connection(
        user=os.getenv("TRACKER_DB_USER"),
        password=os.getenv("TRACKER_DB_PASSWORD")
    )


# def get_tracker_connection():
#     user = os.getenv("TRACKER_DB_USER")
#     password = os.getenv("TRACKER_DB_PASSWORD")

#     # Without this check psycopg would fall back to the OS user name.
#     if not user or not password:
#         raise RuntimeError(
#             "TRACKER_DB_USER and TRACKER_DB_PASSWORD are not configured"
#         )

#     return _create_connection(user=user, password=password)


if __name__ == "__main__":

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_user;")
            print("AI Agent:", cur.fetchone())

    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    has_table_privilege('recruitment.job_offers', 'SELECT') AS can_select,
                    has_table_privilege('recruitment.job_offers', 'INSERT') AS can_insert,
                    has_table_privilege('recruitment.job_offers', 'UPDATE') AS can_update,
                    has_table_privilege('recruitment.job_offers', 'DELETE') AS can_delete;
            """)

            print(cur.fetchone())
            print("Job Collector:", cur.fetchone())