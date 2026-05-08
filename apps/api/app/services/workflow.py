from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CrawlRun, DagVersion, EnrichmentRun, EnrichmentStepResult, Job, JobIntelligence
from app.seed_data import sample_jobs
from app.services.alerts import AlertService
from app.services.dag_executor import execute_node, topological_nodes


class WorkflowGateway(ABC):
    @abstractmethod
    def start_crawl(self, db: Session, crawl_run_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def start_enrichment(self, db: Session, enrichment_run_id: int) -> None:
        raise NotImplementedError


class InlineWorkflowGateway(WorkflowGateway):
    def __init__(self) -> None:
        self.alert_service = AlertService()

    def start_crawl(self, db: Session, crawl_run_id: int) -> None:
        crawl_run = db.get(CrawlRun, crawl_run_id)
        if not crawl_run:
            return
        crawl_run.status = "running"
        crawl_run.started_at = datetime.now(UTC)
        db.flush()

        for payload in sample_jobs(crawl_run.query, crawl_run.location):
            existing = db.scalar(select(Job).where(Job.linkedin_job_id == payload["linkedin_job_id"]))
            if existing:
                continue
            db.add(Job(crawl_run_id=crawl_run.id, **payload))

        crawl_run.pages_crawled = 2
        crawl_run.status = "completed"
        crawl_run.finished_at = datetime.now(UTC)
        db.commit()

    def start_enrichment(self, db: Session, enrichment_run_id: int) -> None:
        run = db.get(EnrichmentRun, enrichment_run_id)
        if not run:
            return

        dag_version = db.get(DagVersion, run.dag_version_id)
        job = db.get(Job, run.job_id)
        if not dag_version or not job:
            return

        run.status = "running"
        run.started_at = datetime.now(UTC)
        db.flush()

        try:
            ordered_nodes = topological_nodes(dag_version.nodes_json, dag_version.edges_json)
            previous_outputs: dict[str, dict[str, Any]] = {}
            for node in ordered_nodes:
                output = execute_node(node, {"description_raw": job.description_raw, "company_name": job.company_name, "location": job.location}, previous_outputs)
                previous_outputs[node["id"]] = output
                db.add(
                    EnrichmentStepResult(
                        enrichment_run_id=run.id,
                        node_key=node["id"],
                        status="completed",
                        input_json={"job_id": job.id},
                        output_json=output,
                    )
                )

            fit_score = previous_outputs.get("fit-score", {}).get("fit_score", 50.0)
            summary = previous_outputs.get("fit-score", {}).get("summary", "No summary")
            db.add(
                JobIntelligence(
                    job_id=job.id,
                    enrichment_run_id=run.id,
                    normalized_skills_json=previous_outputs.get("extract-skills", {}).get("skills", []),
                    salary_hints_json=previous_outputs.get("salary-hints", {}).get("salary_hints", {}),
                    company_metadata_json=previous_outputs.get("company-metadata", {}).get("company_metadata", {}),
                    fit_score=fit_score,
                    summary_json={"text": summary},
                )
            )
            run.final_score = fit_score
            run.status = "completed"
            run.finished_at = datetime.now(UTC)
            job.latest_enrichment_run_id = run.id
            self.alert_service.create_alert(
                db,
                alert_type="run.completed",
                severity="info",
                channel="in_app",
                message=f"Enrichment run {run.id} completed for job {job.title}",
                related_run_id=run.id,
            )
            self.alert_service.create_alert(
                db,
                alert_type="run.completed",
                severity="info",
                channel="email",
                message=f"Email sent for enrichment run {run.id}",
                related_run_id=run.id,
            )
            db.commit()
        except Exception as exc:
            run.status = "failed"
            run.finished_at = datetime.now(UTC)
            run.error_message = str(exc)
            self.alert_service.create_alert(
                db,
                alert_type="run.failed",
                severity="error",
                channel="in_app",
                message=f"Enrichment run {run.id} failed: {exc}",
                related_run_id=run.id,
            )
            self.alert_service.create_alert(
                db,
                alert_type="run.failed",
                severity="error",
                channel="email",
                message=f"Email sent for failed enrichment run {run.id}",
                related_run_id=run.id,
            )
            db.commit()
            raise


def get_workflow_gateway() -> WorkflowGateway:
    return InlineWorkflowGateway()
