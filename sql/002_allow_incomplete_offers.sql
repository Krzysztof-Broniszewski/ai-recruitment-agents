-- Pozwala zapisać ofertę bez linku lub bez źródła (ręcznie zgłoszone aplikacje).
-- Uruchom raz jako administrator w bazie ai_agents.
-- Nie zmienia ani nie usuwa istniejących rekordów.

BEGIN;

ALTER TABLE recruitment.job_offers
    ALTER COLUMN source_id DROP NOT NULL,
    ALTER COLUMN job_url DROP NOT NULL;

-- Oferta bez linku musi dać się rozpoznać po nazwie firmy.
ALTER TABLE recruitment.job_offers
    ADD CONSTRAINT chk_job_offer_identifiable
    CHECK (job_url IS NOT NULL OR company_name IS NOT NULL);

COMMIT;
