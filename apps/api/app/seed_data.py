from datetime import UTC, datetime


def sample_jobs(query: str, location: str) -> list[dict]:
    now = datetime.now(UTC)
    return [
        {
            "linkedin_job_id": f"{query.lower().replace(' ', '-')}-001",
            "linkedin_job_url": f"https://www.linkedin.com/jobs/view/{query.lower().replace(' ', '-')}-001",
            "title": f"Senior {query.title()} Engineer",
            "company_name": "Acme AI",
            "location": location,
            "description_raw": "Build Python and FastAPI systems with PostgreSQL, React, and cloud tooling.",
            "employment_type": "Full-time",
            "seniority": "Senior",
            "posted_at": now,
        },
        {
            "linkedin_job_id": f"{query.lower().replace(' ', '-')}-002",
            "linkedin_job_url": f"https://www.linkedin.com/jobs/view/{query.lower().replace(' ', '-')}-002",
            "title": f"{query.title()} Platform Engineer",
            "company_name": "Vector Labs",
            "location": location,
            "description_raw": "Own ETL pipelines, Kubernetes workers, alerts, Temporal workflows, and TypeScript frontends.",
            "employment_type": "Full-time",
            "seniority": "Mid-Senior",
            "posted_at": now,
        },
    ]
