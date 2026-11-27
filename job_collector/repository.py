from database import get_collector_connection
from psycopg.types.json import Jsonb


def get_active_sources() -> list[dict]:
    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *
                FROM recruitment.job_sources
                WHERE is_active = TRUE
                ORDER BY priority ASC;
            """)

            return cur.fetchall()

def get_candidate_preferences(candidate_id: int) -> list[dict]:
    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *
                FROM candidate.preferences
                WHERE candidate_id = %s
                    AND is_active = TRUE
                ORDER BY priority ASC;
            """, (candidate_id,))

            return cur.fetchall()

def job_exists(job_url: str) -> bool:
    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM recruitment.job_offers
                    WHERE job_url = %s
                ) AS job_exists;
            """, (job_url,))

            return cur.fetchone()["job_exists"]

def save_job_offer(job: dict) -> int | None:

    query = """
        INSERT INTO recruitment.job_offers (
            source_id,
            external_id,
            job_title,
            company_name,
            location,
            work_mode,
            seniority,
            contract_types,
            salary_min,
            salary_max,
            salary_currency,
            salary_period,
            description,
            job_url,
            published_at,
            expires_at,
            processing_status,
            raw_data
        )
        VALUES (
            %(source_id)s,
            %(external_id)s,
            %(job_title)s,
            %(company_name)s,
            %(location)s,
            %(work_mode)s,
            %(seniority)s,
            %(contract_types)s,
            %(salary_min)s,
            %(salary_max)s,
            %(salary_currency)s,
            %(salary_period)s,
            %(description)s,
            %(job_url)s,
            %(published_at)s,
            %(expires_at)s,
            %(processing_status)s,
            %(raw_data)s
        )
        ON CONFLICT DO NOTHING
        RETURNING job_id;
    """

    params = {
        **job,
        "raw_data": Jsonb(job["raw_data"])
    }

    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            result = cur.fetchone()

            return result["job_id"] if result else None

def start_search_run(
    candidate_id: int,
    source_id: int,
    search_query: str
) -> int:

    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO recruitment.search_runs (
                    candidate_id,
                    source_id,
                    search_query
                )
                VALUES (%s, %s, %s)
                RETURNING run_id;
            """, (candidate_id, source_id, search_query))

            return cur.fetchone()["run_id"]

def finish_search_run(
    run_id: int,
    run_status: str,
    offers_found: int = 0,
    offers_new: int = 0,
    offers_duplicate: int = 0,
    http_requests: int = 0,
    error_message: str | None = None
) -> None:

    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE recruitment.search_runs
                SET
                    finished_at = NOW(),
                    run_status = %s,
                    offers_found = %s,
                    offers_new = %s,
                    offers_duplicate = %s,
                    http_requests = %s,
                    error_message = %s
                WHERE run_id = %s;
            """, (
                run_status,
                offers_found,
                offers_new,
                offers_duplicate,
                http_requests,
                error_message,
                run_id
            ))

def update_source_last_checked(source_id: int) -> None:
    with get_collector_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE recruitment.job_sources
                SET last_checked_at = NOW()
                WHERE source_id = %s;
            """, (source_id,))

if __name__ == "__main__":
    update_source_last_checked(1)