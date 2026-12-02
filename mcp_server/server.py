from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_connection, get_tracker_connection

mcp = MCPServer("AI Recruitment Agents")


@mcp.tool()
def system_status() -> str:
    """Check the status of the AI Recruitment Agents system."""
    return "AI Recruitment Agents is online."

@mcp.tool()
def get_candidate_profile(candidate_id: int) -> dict:
    """Retrieve one candidate's full profile with contacts and links."""

    with get_connection() as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    candidate_id,
                    first_name,
                    last_name,
                    email,
                    phone,
                    city,
                    country,
                    professional_summary,
                    linkedin_url,
                    github_url,
                    portfolio_url,
                    cv_url,
                    youtube_url,
                    xerj_url
                FROM candidate.profile
                WHERE candidate_id = %s;
            """, (candidate_id,))
            profile = cur.fetchone()

            if profile is None:
                raise ValueError("Candidate not found")

            return profile

@mcp.tool()
def get_candidate_skills(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's skills and proficiency levels."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    skill_id,
                    skill_name,
                    category,
                    proficiency_level,
                    commercial_experience,
                    practical_experience,
                    description
                FROM candidate.skills
                WHERE candidate_id = %s
                ORDER BY category, skill_name;
            """, (candidate_id,))

            return cur.fetchall()

@mcp.tool()
def get_candidate_work_experience(
    candidate_id: int
) -> list[dict]:
    """Retrieve the candidate's complete employment history."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    experience_id,
                    company_name,
                    job_title,
                    city,
                    start_date::text,
                    end_date::text,
                    start_date_precision,
                    end_date_precision,
                    description,
                    responsibilities,
                    achievements
                FROM candidate.work_experience
                WHERE candidate_id = %s
                ORDER BY start_date DESC;
            """, (candidate_id,))

            return cur.fetchall()

@mcp.tool()
def get_candidate_preferences(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's active job preferences and priorities."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    preference_id,
                    job_category,
                    target_positions,
                    preferred_locations,
                    preferred_work_modes,
                    preferred_contract_types,
                    minimum_salary_net,
                    expected_salary_net,
                    currency,
                    priority,
                    notes
                FROM candidate.preferences
                WHERE candidate_id = %s
                    AND is_active = TRUE
                ORDER BY priority;
            """, (candidate_id,))

            return cur.fetchall()

@mcp.tool()
def get_active_job_sources(candidate_id: int) -> list[dict]:
    """Return active job sources for an existing candidate."""

    with get_connection() as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM candidate.profile WHERE candidate_id = %s;",
                (candidate_id,)
            )

            if cur.fetchone() is None:
                raise ValueError("Candidate not found")

            cur.execute("""
                SELECT
                    source_id,
                    source_name,
                    base_url,
                    source_type,
                    priority
                FROM recruitment.job_sources
                WHERE is_active = TRUE
                ORDER BY priority, source_id;
            """)

            return cur.fetchall()

@mcp.tool()
def get_candidate_education(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's education history."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    education_id,
                    institution_name,
                    field_of_study,
                    education_level,
                    start_date::text,
                    end_date::text,
                    start_date_precision,
                    end_date_precision,
                    completed,
                    description
                FROM candidate.education
                WHERE candidate_id = %s
                ORDER BY start_date DESC;
            """, (candidate_id,))

            return cur.fetchall()

@mcp.tool()
def get_candidate_certifications(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's courses, certifications and licenses."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    certification_id,
                    certification_name,
                    certification_type,
                    issuer,
                    start_date::text,
                    end_date::text,
                    expiration_date::text,
                    duration_hours,
                    credential_id,
                    credential_url,
                    completed,
                    description
                FROM candidate.certifications
                WHERE candidate_id = %s
                ORDER BY start_date DESC;
            """, (candidate_id,))

            return cur.fetchall()

@mcp.tool()
def get_candidate_languages(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's languages and proficiency levels."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    language_id,
                    language_name,
                    proficiency_level,
                    is_native,
                    description
                FROM candidate.languages
                WHERE candidate_id = %s
                ORDER BY is_native DESC, language_name;
            """, (candidate_id,))

            return cur.fetchall()


@mcp.tool()
def get_candidate_projects(candidate_id: int) -> list[dict]:
    """Retrieve the candidate's professional and portfolio projects."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    project_id,
                    project_name,
                    category,
                    description,
                    technologies,
                    methodology,
                    results,
                    github_url,
                    demo_url,
                    portfolio_url,
                    start_date::text,
                    end_date::text,
                    status,
                    commercial_project
                FROM candidate.projects
                WHERE candidate_id = %s
                ORDER BY project_id;
            """, (candidate_id,))

            return cur.fetchall()

def _require_candidate(cur, candidate_id: int) -> None:
    cur.execute(
        "SELECT candidate_id FROM candidate.profile WHERE candidate_id = %s;",
        (candidate_id,)
    )

    if cur.fetchone() is None:
        raise ValueError("Candidate not found")


# Only the date of an application matters. Noon in Warsaw keeps the same
# calendar day in other time zones.
APPLIED_AT_SQL = (
    "((%(applied_on)s::date + TIME '12:00') AT TIME ZONE 'Europe/Warsaw')"
)


@mcp.tool()
def get_applications(candidate_id: int) -> list[dict]:
    """Retrieve a candidate's job applications with offer details."""

    with get_tracker_connection() as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            _require_candidate(cur, candidate_id)
            cur.execute("""
                SELECT
                    a.application_id,
                    a.job_id,
                    a.application_status,
                    (a.applied_at AT TIME ZONE 'Europe/Warsaw')::date::text
                        AS applied_on,
                    o.source_id,
                    o.company_name,
                    o.job_title,
                    o.job_url,
                    o.location,
                    o.work_mode,
                    o.contract_types,
                    a.cv_path,
                    a.cv_language,
                    a.cover_letter,
                    a.response_at::text,
                    a.interview_at::text,
                    a.contact_name,
                    a.contact_email,
                    a.offered_salary::text,
                    a.salary_currency,
                    a.salary_type,
                    a.salary_period,
                    a.rejection_reason,
                    a.notes
                FROM recruitment.applications AS a
                JOIN recruitment.job_offers AS o USING (job_id)
                WHERE a.candidate_id = %s
                ORDER BY a.applied_at NULLS LAST, a.application_id;
            """, (candidate_id,))

            return cur.fetchall()


@mcp.tool()
def create_application(
    candidate_id: int,
    job_title: str,
    application_status: str,
    source_id: int | None = None,
    job_url: str | None = None,
    applied_on: str | None = None,
    company_name: str | None = None,
    location: str | None = None,
    work_mode: str | None = None,
    contract_types: list[str] | None = None
) -> dict:
    """Record an application. Never overwrites an existing one.

    Unknown values stay NULL. Without job_url, company_name is required.
    """

    if not job_title.strip():
        raise ValueError("job_title is required")

    if job_url is not None and not job_url.strip():
        raise ValueError("job_url must be omitted when unknown")

    if job_url is None and not (company_name or "").strip():
        raise ValueError("company_name is required without job_url")

    params = {
        "candidate_id": candidate_id,
        "source_id": source_id,
        "job_title": job_title,
        "job_url": job_url,
        "application_status": application_status,
        "applied_on": applied_on,
        "company_name": company_name,
        "location": location,
        "work_mode": work_mode,
        "contract_types": contract_types
    }

    # Both inserts share one transaction: an error rolls back the offer too.
    with get_tracker_connection() as conn:
        with conn.cursor() as cur:
            _require_candidate(cur, candidate_id)

            # NULL job_url never triggers ON CONFLICT, so without this check
            # a repeated import would create duplicates.
            if job_url is None:
                cur.execute("""
                    SELECT a.application_id, a.job_id
                    FROM recruitment.applications AS a
                    JOIN recruitment.job_offers AS o USING (job_id)
                    WHERE a.candidate_id = %(candidate_id)s
                        AND lower(btrim(o.company_name))
                            = lower(btrim(%(company_name)s))
                        AND lower(btrim(o.job_title))
                            = lower(btrim(%(job_title)s))
                    ORDER BY a.application_id
                    LIMIT 1;
                """, params)
                existing = cur.fetchone()

                if existing is not None:
                    return {
                        "application_id": existing["application_id"],
                        "job_id": existing["job_id"],
                        "application_created": False,
                        "offer_created": False
                    }

            # is_active is FALSE: nobody confirmed that the offer is open.
            cur.execute("""
                INSERT INTO recruitment.job_offers (
                    source_id, job_title, company_name, location,
                    work_mode, contract_types, job_url, is_active
                )
                VALUES (
                    %(source_id)s, %(job_title)s, %(company_name)s,
                    %(location)s, %(work_mode)s, %(contract_types)s,
                    %(job_url)s, FALSE
                )
                ON CONFLICT (job_url) DO NOTHING
                RETURNING job_id;
            """, params)
            offer = cur.fetchone()
            offer_created = offer is not None

            if offer is None:
                cur.execute(
                    "SELECT job_id FROM recruitment.job_offers "
                    "WHERE job_url = %(job_url)s;",
                    params
                )
                offer = cur.fetchone()

            params["job_id"] = offer["job_id"]
            cur.execute(f"""
                INSERT INTO recruitment.applications (
                    job_id, candidate_id, application_status, applied_at
                )
                VALUES (
                    %(job_id)s, %(candidate_id)s,
                    %(application_status)s, {APPLIED_AT_SQL}
                )
                ON CONFLICT (job_id, candidate_id) DO NOTHING
                RETURNING application_id;
            """, params)
            application = cur.fetchone()
            created = application is not None

            if application is None:
                cur.execute("""
                    SELECT application_id
                    FROM recruitment.applications
                    WHERE job_id = %(job_id)s
                        AND candidate_id = %(candidate_id)s;
                """, params)
                application = cur.fetchone()

            return {
                "application_id": application["application_id"],
                "job_id": params["job_id"],
                "application_created": created,
                "offer_created": offer_created
            }


@mcp.tool()
def update_application(
    candidate_id: int,
    application_id: int,
    application_status: str | None = None,
    applied_on: str | None = None,
    cv_path: str | None = None,
    cv_language: str | None = None,
    cover_letter: str | None = None,
    response_at: str | None = None,
    interview_at: str | None = None,
    contact_name: str | None = None,
    contact_email: str | None = None,
    offered_salary: float | None = None,
    salary_currency: str | None = None,
    salary_type: str | None = None,
    salary_period: str | None = None,
    rejection_reason: str | None = None,
    notes: str | None = None
) -> dict:
    """Update the given fields of one application. Omitted fields stay."""

    fields = {
        "application_status": application_status,
        "cv_path": cv_path,
        "cv_language": cv_language,
        "cover_letter": cover_letter,
        "response_at": response_at,
        "interview_at": interview_at,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "offered_salary": offered_salary,
        "salary_currency": salary_currency,
        "salary_type": salary_type,
        "salary_period": salary_period,
        "rejection_reason": rejection_reason,
        "notes": notes
    }
    changes = {
        name: value for name, value in fields.items() if value is not None
    }

    if not changes and applied_on is None:
        raise ValueError("No fields to update")

    # Column names come only from the fixed dictionary above.
    assignments = [f"{name} = %({name})s" for name in changes]

    if applied_on is not None:
        assignments.append(f"applied_at = {APPLIED_AT_SQL}")

    assignments.append("updated_at = NOW()")

    params = {
        **changes,
        "applied_on": applied_on,
        "candidate_id": candidate_id,
        "application_id": application_id
    }

    with get_tracker_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                UPDATE recruitment.applications
                SET {", ".join(assignments)}
                WHERE application_id = %(application_id)s
                    AND candidate_id = %(candidate_id)s
                RETURNING application_id, application_status;
            """, params)
            result = cur.fetchone()

            if result is None:
                raise ValueError("Application not found for this candidate")

            return result


def _explain(function, *args):
    """Let the caller see why a CV tool failed.

    The SDK hides messages of ordinary exceptions. Validation messages are
    safe to show; for other errors only the type is revealed.
    """

    try:
        return function(*args)
    except (ValueError, FileExistsError) as error:
        raise ToolError(str(error)) from error
    except KeyError as error:
        raise ToolError(f"Missing field in content: {error}") from error
    except Exception as error:
        raise ToolError(f"Internal error: {type(error).__name__}") from error


@mcp.tool()
def get_source_state(source_id: int) -> dict:
    """Read one job source, including last_checked_at and updated_at."""

    from job_collector import storage

    return _explain(storage.source_state, source_id)


@mcp.tool()
def start_search_run(
    candidate_id: int, source_id: int, search_query: str
) -> dict:
    """Record the start of a search on an active source."""

    from job_collector import storage

    return _explain(storage.start_run, candidate_id, source_id, search_query)


@mcp.tool()
def save_job_offers(source_id: int, offers: list[dict]) -> dict:
    """Insert collected offers; duplicates are reported, never overwritten.

    Each offer: job_title, job_url (required, on the source's site) and
    optionally external_id, company_name, location, work_mode, seniority,
    contract_types [list], salary_min, salary_max, salary_currency,
    salary_type, salary_period, description, published_at, expires_at (ISO),
    processing_status (NEW, FILTERED_OUT, QUALIFIED, ANALYZED).
    """

    from job_collector import storage

    return _explain(storage.save_offers, source_id, offers)


@mcp.tool()
def finish_search_run(
    candidate_id: int,
    run_id: int,
    run_status: str,
    counters: dict | None = None,
    error_message: str | None = None
) -> dict:
    """Close a search run: COMPLETED, PARTIAL, FAILED or CANCELLED.

    counters: offers_found, offers_new, offers_duplicate, offers_filtered,
    offers_qualified, offers_analyzed, http_requests. FAILED needs
    error_message and never advances last_checked_at.
    """

    from job_collector import storage

    return _explain(
        storage.finish_run, candidate_id, run_id, run_status, counters,
        error_message
    )


@mcp.tool()
def generate_cv(
    candidate_id: int,
    content: dict,
    job_id: int | None = None,
    new_version: bool = False
) -> dict:
    """Render a CV (PDF and ZIP) for an accepted offer, or a general CV
    (job_id omitted) that the user explicitly requested.

    content: language ('pl'|'en'), headline, summary, experience [{experience_id, bullets} or
    {experience_ids, title, bullets} for similar jobs merged into one],
    skill_groups [{title, skill_ids, show_levels, technical}], projects
    [{project_id, bullets (joined into one paragraph)}], certification_ids,
    certification_notes [{certification_id, text}], education_ids,
    additional_experience [text], key_skills [skill_ids, max 8, highlighted
    under the header], section_order, consent_clause, translations
    (non-Polish CV only: {job_titles: {experience_id: text}, institutions,
    fields_of_study: {education_id: text}, course_names:
    {certification_id: text}}). Sections: summary,
    experience, skills, technical_skills, projects, additional_experience,
    education, languages. A CV longer than 2 pages is rejected. Names, employers, job titles, dates,
    levels, languages, contacts and links are taken from the database.
    """

    # Imported here so other tools work without the PDF libraries.
    from cv_documents.service import generate

    return _explain(generate, candidate_id, content, job_id, new_version)


@mcp.tool()
def check_cv(
    candidate_id: int, file_name: str, job_id: int | None = None
) -> dict:
    """Re-run quality checks and page previews for an existing CV PDF."""

    from cv_documents.service import verify

    return _explain(verify, candidate_id, file_name, job_id)


if __name__ == "__main__":
    mcp.run(transport="stdio")