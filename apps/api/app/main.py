from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import Base, engine, get_db
from app.models import Alert, CrawlRun, DagTemplate, DagVersion, EnrichmentRun, Job, JobIntelligence, LinkedInSearch
from app.schemas import (
    AlertsResponse,
    AlertRead,
    CrawlCreate,
    CrawlRead,
    DagTemplateCreate,
    DagTemplateRead,
    DagTemplateUpdate,
    DagVersionRead,
    JobListResponse,
    JobRead,
    RunCreate,
    RunRead,
)
from app.services.workflow import WorkflowGateway, get_workflow_gateway
from app.settings import get_settings

app = FastAPI(title=get_settings().app_name)
Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/crawls", response_model=CrawlRead, status_code=201)
def create_crawl(
    payload: CrawlCreate,
    db: Session = Depends(get_db),
    workflow: WorkflowGateway = Depends(get_workflow_gateway),
) -> CrawlRun:
    search = LinkedInSearch(
        name=payload.name or f"{payload.query} in {payload.location}",
        query=payload.query,
        location=payload.location,
        filters_json=payload.filters,
        schedule_enabled=payload.schedule_enabled,
    )
    db.add(search)
    db.flush()
    crawl_run = CrawlRun(
        search_id=search.id,
        query=payload.query,
        location=payload.location,
        filters_json=payload.filters,
        status="queued",
    )
    db.add(crawl_run)
    db.commit()
    db.refresh(crawl_run)
    workflow.start_crawl(db, crawl_run.id)
    db.refresh(crawl_run)
    return crawl_run


@app.get("/api/jobs", response_model=JobListResponse)
def list_jobs(db: Session = Depends(get_db)) -> JobListResponse:
    jobs = db.scalars(select(Job).order_by(Job.created_at.desc())).all()
    items = []
    for job in jobs:
        latest_score = db.scalar(
            select(JobIntelligence.fit_score).where(JobIntelligence.enrichment_run_id == job.latest_enrichment_run_id)
        )
        items.append(
            JobRead(
                id=job.id,
                title=job.title,
                company_name=job.company_name,
                location=job.location,
                normalized_status=job.normalized_status,
                linkedin_job_url=job.linkedin_job_url,
                latest_enrichment_run_id=job.latest_enrichment_run_id,
                latest_score=latest_score,
            )
        )
    return JobListResponse(items=items)


@app.post("/api/dags", response_model=DagTemplateRead, status_code=201)
def create_dag(payload: DagTemplateCreate, db: Session = Depends(get_db)) -> DagTemplate:
    dag = DagTemplate(name=payload.name, status="draft")
    db.add(dag)
    db.flush()
    version = DagVersion(
        dag_template_id=dag.id,
        version=1,
        status="draft",
        nodes_json=[node.model_dump() for node in payload.nodes],
        edges_json=[edge.model_dump() for edge in payload.edges],
    )
    db.add(version)
    db.flush()
    dag.latest_version_id = version.id
    db.commit()
    db.refresh(dag)
    return dag


@app.get("/api/dags", response_model=list[DagTemplateRead])
def list_dags(db: Session = Depends(get_db)) -> list[DagTemplate]:
    return db.scalars(select(DagTemplate).order_by(DagTemplate.updated_at.desc())).all()


@app.put("/api/dags/{dag_id}", response_model=DagTemplateRead)
def update_dag(dag_id: int, payload: DagTemplateUpdate, db: Session = Depends(get_db)) -> DagTemplate:
    dag = db.get(DagTemplate, dag_id)
    if not dag:
        raise HTTPException(status_code=404, detail="DAG not found")
    if payload.name:
        dag.name = payload.name

    latest_version = db.get(DagVersion, dag.latest_version_id) if dag.latest_version_id else None
    next_version_num = (latest_version.version if latest_version else 0) + 1
    version = DagVersion(
        dag_template_id=dag.id,
        version=next_version_num,
        status="draft",
        nodes_json=payload.nodes and [node.model_dump() for node in payload.nodes] or latest_version.nodes_json,
        edges_json=payload.edges and [edge.model_dump() for edge in payload.edges] or latest_version.edges_json,
    )
    db.add(version)
    db.flush()
    dag.latest_version_id = version.id
    db.commit()
    db.refresh(dag)
    return dag


@app.post("/api/dags/{dag_id}/publish", response_model=DagVersionRead)
def publish_dag(dag_id: int, db: Session = Depends(get_db)) -> DagVersion:
    dag = db.get(DagTemplate, dag_id)
    if not dag or not dag.latest_version_id:
        raise HTTPException(status_code=404, detail="DAG not found")
    version = db.get(DagVersion, dag.latest_version_id)
    if not version:
        raise HTTPException(status_code=404, detail="DAG version not found")
    version.status = "published"
    version.published_at = datetime.now(UTC)
    dag.status = "published"
    db.commit()
    db.refresh(version)
    return version


@app.post("/api/jobs/{job_id}/runs", response_model=RunRead, status_code=201)
def create_run(
    job_id: int,
    payload: RunCreate,
    db: Session = Depends(get_db),
    workflow: WorkflowGateway = Depends(get_workflow_gateway),
) -> RunRead:
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    dag_version = db.get(DagVersion, payload.dag_version_id)
    if not dag_version or dag_version.status != "published":
        raise HTTPException(status_code=400, detail="DAG version must be published")
    run = EnrichmentRun(job_id=job.id, dag_version_id=dag_version.id, triggered_by=str(payload.triggered_by))
    db.add(run)
    db.commit()
    db.refresh(run)
    workflow.start_enrichment(db, run.id)
    run = db.scalar(
        select(EnrichmentRun)
        .options(selectinload(EnrichmentRun.step_results))
        .where(EnrichmentRun.id == run.id)
    )
    assert run is not None
    return RunRead.model_validate(run)


@app.get("/api/jobs/{job_id}/runs", response_model=list[RunRead])
def list_runs(job_id: int, db: Session = Depends(get_db)) -> list[RunRead]:
    runs = db.scalars(
        select(EnrichmentRun)
        .options(selectinload(EnrichmentRun.step_results))
        .where(EnrichmentRun.job_id == job_id)
        .order_by(EnrichmentRun.created_at.desc())
    ).all()
    return [RunRead.model_validate(run) for run in runs]


@app.get("/api/alerts", response_model=AlertsResponse)
def list_alerts(db: Session = Depends(get_db)) -> AlertsResponse:
    alerts = db.scalars(select(Alert).order_by(Alert.created_at.desc())).all()
    return AlertsResponse(items=[AlertRead.model_validate(alert) for alert in alerts])
