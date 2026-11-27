import requests
from bs4 import BeautifulSoup


def normalize_offer(offer: dict) -> dict:

    salary = offer.get("salary") or {}

    if offer.get("isRemote"):
        work_mode = "Remote"
    elif offer.get("isHybrid"):
        work_mode = "Hybrid"
    else:
        work_mode = "On-site"

    description = BeautifulSoup(
        offer.get("description") or "",
        "html.parser"
    ).get_text(separator=" ", strip=True)

    return {
        "external_id": offer.get("jobOfferKey"),
        "job_title": offer.get("title"),
        "company_name": offer.get("company"),
        "location": ", ".join(offer.get("locations") or []),
        "work_mode": work_mode,
        "seniority": offer.get("experienceLevel"),
        "salary_min": salary.get("from"),
        "salary_max": salary.get("to"),
        "salary_currency": salary.get("currency"),
        "salary_period": salary.get("period"),
        "contract_types": (
            [salary["employmentType"]]
            if salary.get("employmentType")
            else []
        ),
        "description": description,
        "job_url": offer.get("url"),
        "published_at": offer.get("validFrom"),
        "expires_at": offer.get("validTo"),
        "raw_data": offer
    }


def fetch_offers() -> list[dict]:

    url = "https://solid.jobs/public-api/offers/IT"

    response = requests.get(
        url,
        params={"campaign": "ai-recruitment-agents"},
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return [
        normalize_offer(offer)
        for offer in data["jobs"]
    ]


if __name__ == "__main__":
    offers = fetch_offers()

    print(f"Fetched offers: {len(offers)}")

    for offer in offers[:10]:
        print(
            offer["job_title"],
            offer["seniority"],
            offer["location"],
            offer["work_mode"],
            sep=" | "
        )