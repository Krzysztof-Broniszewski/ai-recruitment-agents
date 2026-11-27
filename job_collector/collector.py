from job_collector.repository import (
    get_active_sources,
    get_candidate_preferences
)

from job_collector.sources.justjoinit import fetch_offers
from job_collector.filters import (
    filter_offers,
    get_matching_categories
)

def run_collector(candidate_id: int) -> None:
    sources = get_active_sources()
    preferences = get_candidate_preferences(candidate_id)

    print(f"Active sources: {len(sources)}")
    print(f"Preferences: {len(preferences)}")

    queries = generate_search_queries(preferences)

    print(f"Search queries: {len(queries)}")
    print(queries)

    for source in sources:
        for query in queries:
            print(f"Source: {source['source_name']} Query: {query}")

    offers = fetch_offers()
    print(f"Fetched offers: {len(offers)}")
    for offer in offers:
        print(f"Offert name: {offer['job_title']}")

    filtered_offers = filter_offers(offers, queries)

    print(f"Filtered offers: {len(filtered_offers)}")

    for offer in filtered_offers:
        categories = get_matching_categories(offer, preferences)

        print(f"Job: {offer['job_title']}")
        print(f"Categories: {categories}")

def generate_search_queries(preferences: list[dict]) -> list[str]:
    queries = []
    for preference in preferences:
        queries.extend(preference["target_positions"])

    return list(dict.fromkeys(queries))

if __name__ == "__main__":
    run_collector(1)