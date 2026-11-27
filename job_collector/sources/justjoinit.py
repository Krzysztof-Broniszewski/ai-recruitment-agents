def fetch_offers() -> list[dict]:
    return [
        {
            "job_title": "Junior Data Engineer",
            "company_name": "Test Company A",
            "location": "Krakow",
            "work_mode": "Hybrid",
            "description": "Python, SQL, PostgreSQL",
            "job_url": "https://example.com/job/101"
        },
        {
            "job_title": "Senior Java Developer",
            "company_name": "Test Company B",
            "location": "Warsaw",
            "work_mode": "On-site",
            "description": "Java, Spring Boot",
            "job_url": "https://example.com/job/102"
        }
    ]