"""Read-only loading of the facts that may appear in a CV."""

from database import get_connection

TABLES = {
    "work_experience": "experience_id",
    "skills": "skill_id",
    "education": "education_id",
    "certifications": "certification_id",
    "languages": "language_id",
    "projects": "project_id",
}


def load_facts(candidate_id: int, job_id: int | None) -> dict:
    """job_id=None means a general CV that targets no offer."""

    with get_connection() as conn:
        conn.read_only = True

        profile = conn.execute(
            "SELECT * FROM candidate.profile WHERE candidate_id = %s;",
            (candidate_id,)
        ).fetchone()

        if profile is None:
            raise ValueError("Candidate not found")

        job = None

        if job_id is not None:
            job = conn.execute(
                "SELECT job_id, job_title, company_name "
                "FROM recruitment.job_offers WHERE job_id = %s;",
                (job_id,)
            ).fetchone()

            if job is None:
                raise ValueError("Job offer not found")

            if not job["company_name"]:
                raise ValueError("Job offer has no company name")

        facts = {"profile": profile, "job": job}

        # Table and key names come only from the constant above.
        for table, key in TABLES.items():
            rows = conn.execute(
                f"SELECT * FROM candidate.{table} WHERE candidate_id = %s;",
                (candidate_id,)
            ).fetchall()
            facts[table] = {row[key]: row for row in rows}

        return facts
