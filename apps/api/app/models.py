from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class LinkedInSearch(TimestampMixin, Base):
    __tablename__ = "linkedin_searches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    query: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(255))
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    schedule_enabled: Mapped[bool] = mapped_column(default=False)

    crawl_runs: Mapped[list["CrawlRun"]] = relationship(back_populates="search")


class CrawlRun(TimestampMixin, Base):
    __tablename__ = "crawl_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    search_id: Mapped[int | None] = mapped_column(ForeignKey("linkedin_searches.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="queued")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pages_crawled: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    query: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(255))
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    search: Mapped[LinkedInSearch | None] = relationship(back_populates="crawl_runs")
    jobs: Mapped[list["Job"]] = relationship(back_populates="crawl_run")


class DagTemplate(TimestampMixin, Base):
    __tablename__ = "dag_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    status: Mapped[str] = mapped_column(String(50), default="draft")
    latest_version_id: Mapped[int | None] = mapped_column(ForeignKey("dag_versions.id"), nullable=True)

    versions: Mapped[list["DagVersion"]] = relationship(
        back_populates="dag_template", foreign_keys="DagVersion.dag_template_id"
    )
    latest_version: Mapped["DagVersion | None"] = relationship(foreign_keys=[latest_version_id], post_update=True)


class DagVersion(TimestampMixin, Base):
    __tablename__ = "dag_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    dag_template_id: Mapped[int] = mapped_column(ForeignKey("dag_templates.id"))
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(50), default="draft")
    nodes_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    edges_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    dag_template: Mapped[DagTemplate] = relationship(back_populates="versions", foreign_keys=[dag_template_id])
    runs: Mapped[list["EnrichmentRun"]] = relationship(back_populates="dag_version")


class Job(TimestampMixin, Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    linkedin_job_url: Mapped[str] = mapped_column(String(500), unique=True)
    linkedin_job_id: Mapped[str] = mapped_column(String(255), unique=True)
    crawl_run_id: Mapped[int | None] = mapped_column(ForeignKey("crawl_runs.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    company_name: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(255))
    description_raw: Mapped[str] = mapped_column(Text)
    employment_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    seniority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    normalized_status: Mapped[str] = mapped_column(String(50), default="crawled")
    latest_enrichment_run_id: Mapped[int | None] = mapped_column(ForeignKey("enrichment_runs.id"), nullable=True)

    crawl_run: Mapped[CrawlRun | None] = relationship(back_populates="jobs")
    enrichment_runs: Mapped[list["EnrichmentRun"]] = relationship(
        back_populates="job", foreign_keys="EnrichmentRun.job_id"
    )
    latest_enrichment_run: Mapped["EnrichmentRun | None"] = relationship(
        foreign_keys=[latest_enrichment_run_id], post_update=True
    )
    intelligence_records: Mapped[list["JobIntelligence"]] = relationship(back_populates="job")


class EnrichmentRun(TimestampMixin, Base):
    __tablename__ = "enrichment_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    dag_version_id: Mapped[int] = mapped_column(ForeignKey("dag_versions.id"))
    status: Mapped[str] = mapped_column(String(50), default="queued")
    triggered_by: Mapped[str] = mapped_column(String(255), default="operator")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    final_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    job: Mapped[Job] = relationship(back_populates="enrichment_runs", foreign_keys=[job_id])
    dag_version: Mapped[DagVersion] = relationship(back_populates="runs")
    step_results: Mapped[list["EnrichmentStepResult"]] = relationship(back_populates="enrichment_run")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="related_run")


class EnrichmentStepResult(TimestampMixin, Base):
    __tablename__ = "enrichment_step_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    enrichment_run_id: Mapped[int] = mapped_column(ForeignKey("enrichment_runs.id"))
    node_key: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50))
    input_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    output_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    enrichment_run: Mapped[EnrichmentRun] = relationship(back_populates="step_results")


class JobIntelligence(TimestampMixin, Base):
    __tablename__ = "job_intelligence"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    enrichment_run_id: Mapped[int] = mapped_column(ForeignKey("enrichment_runs.id"))
    normalized_skills_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    salary_hints_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    company_metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    fit_score: Mapped[float] = mapped_column(Float)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    job: Mapped[Job] = relationship(back_populates="intelligence_records")


class Alert(TimestampMixin, Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(100))
    severity: Mapped[str] = mapped_column(String(50))
    related_run_id: Mapped[int | None] = mapped_column(ForeignKey("enrichment_runs.id"), nullable=True)
    channel: Mapped[str] = mapped_column(String(50))
    message: Mapped[str] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    related_run: Mapped[EnrichmentRun | None] = relationship(back_populates="alerts")
