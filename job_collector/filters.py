import re

def filter_offers(
    offers: list[dict],
    queries: list[str]
) -> list[dict]:

    filtered_offers = []
    normalized_queries = {query.lower() for query in queries}

    for offer in offers:
        job_title = offer["job_title"].lower()

        if not any(query in job_title for query in normalized_queries):
            continue

        if not matches_location(offer):
            continue

        seniority = (offer.get("seniority") or "").lower()

        if seniority in {"senior", "lead", "principal", "staff"}:
            continue

        if is_senior_position(offer["job_title"]):
            continue

        filtered_offers.append(offer)

    return filtered_offers

def is_senior_position(job_title: str) -> bool:
    pattern = r"\b(senior|lead|principal|staff|sr)\b"

    return bool(re.search(pattern, job_title, re.IGNORECASE))

def matches_location(offer: dict) -> bool:
    location = (offer.get("location") or "").lower()
    work_mode = (offer.get("work_mode") or "").lower()

    if work_mode == "remote":
        return True

    if work_mode in ["hybrid", "on-site"]:
        return "krakow" in location or "kraków" in location

    return False

def get_matching_categories(
    offer: dict,
    preferences: list[dict]
) -> list[str]:

    matching_categories = []
    job_title = offer["job_title"].lower()

    for preference in preferences:
        target_positions = preference["target_positions"]

        if any(
            position.lower() in job_title
            for position in target_positions
        ):
            matching_categories.append(
                preference["job_category"]
            )

    return matching_categories

if __name__ == "__main__":
    print(matches_location({
        "location": "Krakow",
        "work_mode": "Hybrid"
    }))

    print(matches_location({
        "location": "Warsaw",
        "work_mode": "On-site"
    }))

    print(matches_location({
        "location": "Warsaw",
        "work_mode": "Remote"
    }))