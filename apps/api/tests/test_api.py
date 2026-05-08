from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


def make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def cleanup_client(client):
    client.close()
    app.dependency_overrides.clear()


def test_crawl_creates_jobs():
    client = make_client()
    response = client.post("/api/crawls", json={"query": "python", "location": "Remote", "filters": {"remote": True}})
    assert response.status_code == 201
    jobs = client.get("/api/jobs")
    assert jobs.status_code == 200
    assert len(jobs.json()["items"]) == 2
    cleanup_client(client)


def test_dag_publish_and_run_flow():
    client = make_client()
    client.post("/api/crawls", json={"query": "backend", "location": "New York", "filters": {}})
    jobs = client.get("/api/jobs").json()["items"]
    job_id = jobs[0]["id"]

    dag_response = client.post(
        "/api/dags",
        json={
            "name": "default-enrichment",
            "nodes": [
                {"id": "extract-skills", "type": "extract_skills", "label": "Extract Skills", "config": {}},
                {"id": "salary-hints", "type": "salary_hints", "label": "Salary Hints", "config": {}},
                {"id": "company-metadata", "type": "company_metadata", "label": "Company Metadata", "config": {}},
                {"id": "fit-score", "type": "fit_score", "label": "Fit Score", "config": {}},
            ],
            "edges": [
                {"id": "e1", "source": "extract-skills", "target": "fit-score"},
                {"id": "e2", "source": "salary-hints", "target": "fit-score"},
                {"id": "e3", "source": "company-metadata", "target": "fit-score"},
            ],
        },
    )
    assert dag_response.status_code == 201
    dag_id = dag_response.json()["id"]
    publish_response = client.post(f"/api/dags/{dag_id}/publish")
    assert publish_response.status_code == 200
    dag_version_id = publish_response.json()["id"]

    run_response = client.post(f"/api/jobs/{job_id}/runs", json={"dag_version_id": dag_version_id})
    assert run_response.status_code == 201
    run_payload = run_response.json()
    assert run_payload["status"] == "completed"
    assert run_payload["final_score"] >= 55
    assert len(run_payload["step_results"]) == 4

    alerts_response = client.get("/api/alerts")
    assert alerts_response.status_code == 200
    assert len(alerts_response.json()["items"]) >= 2
    cleanup_client(client)


def test_run_rejects_unpublished_dag():
    client = make_client()
    client.post("/api/crawls", json={"query": "data", "location": "SF", "filters": {}})
    job_id = client.get("/api/jobs").json()["items"][0]["id"]
    dag_response = client.post(
        "/api/dags",
        json={
            "name": "draft-dag",
            "nodes": [{"id": "extract-skills", "type": "extract_skills", "label": "Extract Skills", "config": {}}],
            "edges": [],
        },
    )
    dag_id = dag_response.json()["latest_version_id"]
    run_response = client.post(f"/api/jobs/{job_id}/runs", json={"dag_version_id": dag_id})
    assert run_response.status_code == 400
    cleanup_client(client)
