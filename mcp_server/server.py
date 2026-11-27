from mcp.server.mcpserver import MCPServer
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_connection

mcp = MCPServer("AI Recruitment Agents")


@mcp.tool()
def system_status() -> str:
    """Check the status of the AI Recruitment Agents system."""
    return "AI Recruitment Agents is online."

@mcp.tool()
def get_candidate_profile() -> list[dict]:
    """Retrieve the candidate's professional profile from PostgreSQL."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    candidate_id,
                    first_name,
                    last_name,
                    city,
                    country,
                    professional_summary
                FROM candidate.profile;
            """)

            return cur.fetchall()

@mcp.tool()
def get_candidate_skills(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's skills and proficiency levels."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
    candidate_id: int = 1
) -> list[dict]:
    """Retrieve the candidate's complete employment history."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
def get_candidate_preferences(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's active job preferences and priorities."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
def get_candidate_education(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's education history."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
def get_candidate_certifications(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's courses, certifications and licenses."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
def get_candidate_languages(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's languages and proficiency levels."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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
def get_candidate_projects(candidate_id: int = 1) -> list[dict]:
    """Retrieve the candidate's professional and portfolio projects."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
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

if __name__ == "__main__":
    mcp.run(transport="stdio")