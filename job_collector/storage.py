"""Save search results for the MCP tools, using the job_collector role.

Nothing here deletes rows, changes existing offers or touches the structure.
"""

import re
from urllib.parse import urlsplit, urlunsplit

from psycopg.types.json import Jsonb

from database import get_collector_connection

FINAL_STATUSES = ("COMPLETED", "PARTIAL", "FAILED", "CANCELLED")
OFFER_STATUSES = ("NEW", "FILTERED_OUT", "QUALIFIED", "ANALYZED")
COUNTERS = (
    "offers_found", "offers_new", "offers_duplicate", "offers_filtered",
    "offers_qualified", "offers_analyzed", "http_requests",
)
TEXT_FIELDS = (
    "external_id", "company_name", "location", "work_mode", "seniority",
    "salary_currency", "salary_type", "salary_period", "description",
    "published_at", "expires_at",
)
MAX_OFFERS = 200


def should_advance_checkpoint(run_status: str, counters: dict) -> bool:
    """May this finished run move job_sources.last_checked_at forward?

    Only a COMPLETED run: after a PARTIAL one, offers on unread pages must
    still count as unseen. counters is not used by this rule.
    """

    return run_status == "COMPLETED"


def normalize_url(url: str, base_url: str) -> str:
    """Drop query and fragment; the URL must belong to the source's site."""

    parts = urlsplit((url or "").strip())
    site = (urlsplit(base_url).hostname or "").removeprefix("www.")
    host = parts.hostname or ""

    if parts.scheme != "https" or not site:
        raise ValueError("job_url must be an https address")

    if host != site and not host.endswith("." + site):
        raise ValueError(f"job_url is not on {site}")

    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _external_id(url: str) -> str | None:
    match = re.search(r",oferta,(\d+)", url)
    return match.group(1) if match else None


def _prepare_offer(offer: dict, source: dict) -> dict:
    title = (offer.get("job_title") or "").strip()

    if not title:
        raise ValueError("job_title is required")

    status = offer.get("processing_status") or "NEW"

    if status not in OFFER_STATUSES:
        raise ValueError(f"processing_status must be one of {OFFER_STATUSES}")

    url = normalize_url(offer.get("job_url"), source["base_url"])
    contracts = offer.get("contract_types")

    if contracts is not None and not isinstance(contracts, list):
        raise ValueError("contract_types must be a list")

    row = {name: offer.get(name) or None for name in TEXT_FIELDS}
    row.update(
        source_id=source["source_id"], job_title=title, job_url=url,
        external_id=row["external_id"] or _external_id(url),
        contract_types=contracts, salary_min=offer.get("salary_min"),
        salary_max=offer.get("salary_max"), processing_status=status,
        raw_data=Jsonb(offer),
    )
    return row


def _source(cur, source_id: int) -> dict:
    cur.execute(
        "SELECT source_id, source_name, base_url, is_active, last_checked_at, "
        "updated_at FROM recruitment.job_sources WHERE source_id = %s;",
        (source_id,)
    )
    source = cur.fetchone()

    if source is None:
        raise ValueError("Job source not found")

    return source


def _active_source(cur, source_id: int) -> dict:
    source = _source(cur, source_id)

    if not source["is_active"]:
        raise ValueError(f"{source['source_name']} is not an active source")

    return source


def _iso(value):
    return value.isoformat() if value else None


def source_state(source_id: int, connect=get_collector_connection) -> dict:
    with connect() as conn:
        with conn.cursor() as cur:
            source = _source(cur, source_id)

    return {
        **source,
        "last_checked_at": _iso(source["last_checked_at"]),
        "updated_at": _iso(source["updated_at"]),
    }


def start_run(
    candidate_id: int, source_id: int, search_query: str,
    connect=get_collector_connection
) -> dict:
    with connect() as conn:
        with conn.cursor() as cur:
            source = _active_source(cur, source_id)
            cur.execute("""
                INSERT INTO recruitment.search_runs (
                    candidate_id, source_id, search_query
                )
                VALUES (%s, %s, %s)
                RETURNING run_id;
            """, (candidate_id, source_id, search_query))
            run_id = cur.fetchone()["run_id"]

    return {
        "run_id": run_id,
        "source_name": source["source_name"],
        "previous_last_checked_at": _iso(source["last_checked_at"]),
    }


# Both unique keys are covered, and URLs saved earlier with tracking
# parameters still count as the same offer.
FIND_OFFER_SQL = """
    SELECT job_id FROM recruitment.job_offers
    WHERE split_part(job_url, '?', 1) = %(job_url)s
        OR (source_id = %(source_id)s AND external_id = %(external_id)s)
    ORDER BY job_id
    LIMIT 1;
"""

INSERT_OFFER_SQL = """
    INSERT INTO recruitment.job_offers (
        source_id, external_id, job_title, company_name, location,
        work_mode, seniority, contract_types, salary_min, salary_max,
        salary_currency, salary_type, salary_period, description, job_url,
        published_at, expires_at, processing_status, raw_data
    )
    VALUES (
        %(source_id)s, %(external_id)s, %(job_title)s, %(company_name)s,
        %(location)s, %(work_mode)s, %(seniority)s, %(contract_types)s,
        %(salary_min)s, %(salary_max)s, %(salary_currency)s,
        %(salary_type)s, %(salary_period)s, %(description)s, %(job_url)s,
        %(published_at)s, %(expires_at)s, %(processing_status)s,
        %(raw_data)s
    )
    ON CONFLICT DO NOTHING
    RETURNING job_id;
"""


def save_offers(
    source_id: int, offers: list[dict], connect=get_collector_connection
) -> dict:
    """Insert new offers. Existing ones are reported, never changed."""

    if not offers or len(offers) > MAX_OFFERS:
        raise ValueError(f"offers must hold 1 to {MAX_OFFERS} items")

    created, duplicates, invalid = [], [], []

    with connect() as conn:
        with conn.cursor() as cur:
            source = _active_source(cur, source_id)

            for index, offer in enumerate(offers):
                try:
                    row = _prepare_offer(offer, source)
                except ValueError as error:
                    invalid.append({"index": index, "reason": str(error)})
                    continue

                cur.execute(FIND_OFFER_SQL, row)
                existing = cur.fetchone()

                if existing is None:
                    cur.execute(INSERT_OFFER_SQL, row)
                    inserted = cur.fetchone()

                    if inserted is not None:
                        created.append({"index": index,
                                        "job_id": inserted["job_id"]})
                        continue

                duplicates.append({
                    "index": index,
                    "job_id": existing["job_id"] if existing else None,
                })

    return {"created": created, "duplicates": duplicates, "invalid": invalid}


def finish_run(
    candidate_id: int, run_id: int, run_status: str,
    counters: dict | None = None, error_message: str | None = None,
    connect=get_collector_connection
) -> dict:
    """Close a RUNNING run and, if the rule allows, move the checkpoint."""

    if run_status not in FINAL_STATUSES:
        raise ValueError(f"run_status must be one of {FINAL_STATUSES}")

    counters = counters or {}
    unknown = set(counters) - set(COUNTERS)

    if unknown:
        raise ValueError(f"unknown counters: {sorted(unknown)}")

    values = {name: counters.get(name, 0) for name in COUNTERS}

    if any(not isinstance(v, int) or v < 0 for v in values.values()):
        raise ValueError("counters must be non-negative integers")

    if run_status == "FAILED" and not (error_message or "").strip():
        raise ValueError("a failed run needs error_message")

    assignments = ", ".join(f"{name} = %({name})s" for name in COUNTERS)

    # One transaction: the run and the checkpoint change together or not.
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                UPDATE recruitment.search_runs
                SET finished_at = NOW(), run_status = %(run_status)s,
                    error_message = %(error_message)s, {assignments}
                WHERE run_id = %(run_id)s
                    AND candidate_id = %(candidate_id)s
                    AND run_status = 'RUNNING'
                RETURNING source_id, started_at;
            """, {**values, "run_status": run_status, "run_id": run_id,
                  "candidate_id": candidate_id,
                  "error_message": error_message})
            run = cur.fetchone()

            if run is None:
                raise ValueError("No running search with this run_id")

            advanced = (
                run_status != "FAILED"
                and should_advance_checkpoint(run_status, values)
            )
            updated_at_set = False

            if advanced:
                cur.execute(
                    "SELECT has_column_privilege('recruitment.job_sources', "
                    "'updated_at', 'UPDATE') AS allowed;"
                )
                updated_at_set = cur.fetchone()["allowed"]
                extra = ", updated_at = NOW()" if updated_at_set else ""
                # The start time, so offers published during the run are
                # looked at again next time. Never moves backwards.
                cur.execute(f"""
                    UPDATE recruitment.job_sources
                    SET last_checked_at =
                        GREATEST(last_checked_at, %s){extra}
                    WHERE source_id = %s;
                """, (run["started_at"], run["source_id"]))

    return {
        "run_id": run_id,
        "run_status": run_status,
        "last_checked_at_advanced": advanced,
        "updated_at_changed": updated_at_set,
        "note": None if updated_at_set or not advanced else
                "updated_at not changed: the role has no UPDATE right on it",
    }
