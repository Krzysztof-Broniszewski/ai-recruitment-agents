-- Rola Application Trackera. Uruchom raz jako administrator w bazie ai_agents.
-- Skrypt nie zawiera hasła. Ustaw je osobno, np. w psql:
--   \password agent_tracker
-- Rola nie dostaje uprawnień DELETE ani TRUNCATE.

BEGIN;

CREATE ROLE agent_tracker
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

GRANT CONNECT ON DATABASE ai_agents TO agent_tracker;
GRANT USAGE ON SCHEMA recruitment, candidate TO agent_tracker;

-- Walidacja kandydata: tylko identyfikator.
GRANT SELECT (candidate_id) ON candidate.profile TO agent_tracker;

GRANT SELECT (source_id, source_name, base_url)
    ON recruitment.job_sources TO agent_tracker;

-- Oferty: odczyt i dodanie brakującej oferty, bez modyfikacji istniejących.
GRANT SELECT ON recruitment.job_offers TO agent_tracker;
GRANT INSERT (
    source_id, job_title, company_name, location, work_mode,
    contract_types, job_url, is_active
) ON recruitment.job_offers TO agent_tracker;

-- Aplikacje: odczyt, dodawanie i modyfikacja. Bez zmiany kandydata i oferty.
GRANT SELECT, INSERT ON recruitment.applications TO agent_tracker;
GRANT UPDATE (
    application_status, cv_path, cv_language, cover_letter, applied_at,
    response_at, interview_at, contact_name, contact_email, offered_salary,
    salary_currency, salary_type, salary_period, rejection_reason, notes,
    updated_at
) ON recruitment.applications TO agent_tracker;

COMMIT;
