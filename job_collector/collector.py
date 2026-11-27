from job_collector.repository import (
    get_candidate_preferences,
    get_active_sources,
    save_job_offer,
    start_search_run,
    finish_search_run,
    update_source_last_checked
)
from job_collector.sources.solidjobs import fetch_offers
from job_collector.filters import (
    filter_offers,
    get_matching_categories
)

def generate_search_queries(preferences: list[dict]) -> list[str]:
    queries = []

    for preference in preferences:
        queries.extend(preference["target_positions"])

    return list(dict.fromkeys(queries))

def run_collector(candidate_id: int) -> None:

    preferences = get_candidate_preferences(candidate_id)
    queries = generate_search_queries(preferences)
    sources = get_active_sources()

    for source in sources:

        if source["source_name"] != "SOLID.Jobs":
            continue

        source_id = source["source_id"]

        run_id = start_search_run(
            candidate_id,
            source_id,
            ", ".join(queries)
        )

        offers = []
        new_count = 0
        duplicate_count = 0

        try:
            offers = fetch_offers()
            filtered_offers = filter_offers(offers, queries)

            for offer in filtered_offers:

                offer["source_id"] = source_id
                offer["processing_status"] = "QUALIFIED"

                job_id = save_job_offer(offer)

                if job_id is None:
                    duplicate_count += 1
                else:
                    new_count += 1

            update_source_last_checked(source_id)

            finish_search_run(
                run_id,
                run_status="COMPLETED",
                offers_found=len(offers),
                offers_new=new_count,
                offers_duplicate=duplicate_count,
                http_requests=1
            )

            print(f"Source: {source['source_name']}")
            print(f"Fetched: {len(offers)}")
            print(f"Qualified: {len(filtered_offers)}")
            print(f"Filtered out: {len(offers) - len(filtered_offers)}")
            print(f"New: {new_count}")
            print(f"Duplicates: {duplicate_count}")

        except Exception as error:

            finish_search_run(
                run_id,
                run_status="FAILED",
                offers_found=len(offers),
                offers_new=new_count,
                offers_duplicate=duplicate_count,
                error_message=str(error)
            )

            raise

if __name__ == "__main__":
    run_collector(1)