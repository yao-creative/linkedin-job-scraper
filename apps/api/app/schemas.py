from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class CrawlCreate(BaseModel):
    name: str | None = None
    query: str
    location: str
    filters: dict[str, Any] = Field(default_factory=dict)
    schedule_enabled: bool = False


class CrawlRead(BaseModel):
    id: int
    status: str
    query: str
    location: str
    pages_crawled: int
    started_at: datetime | None
    finished_at: datetime | None

    class Config:
        from_attributes = True


class DagNode(BaseModel):
    id: str
    type: str
    label: str
    config: dict[str, Any] = Field(default_factory=dict)


class DagEdge(BaseModel):
    id: str
    source: str
    target: str


class DagTemplateCreate(BaseModel):
    name: str
    nodes: list[DagNode]
    edges: list[DagEdge]


class DagTemplateUpdate(BaseModel):
    name: str | None = None
    nodes: list[DagNode] | None = None
    edges: list[DagEdge] | None = None


class DagTemplateRead(BaseModel):
    id: int
    name: str
    status: str
    latest_version_id: int | None

    class Config:
        from_attributes = True


class DagVersionRead(BaseModel):
    id: int
    dag_template_id: int
    version: int
    status: str
    nodes_json: list[dict[str, Any]]
    edges_json: list[dict[str, Any]]
    published_at: datetime | None

    class Config:
        from_attributes = True


class JobRead(BaseModel):
    id: int
    title: str
    company_name: str
    location: str
    normalized_status: str
    linkedin_job_url: str
    latest_enrichment_run_id: int | None
    latest_score: float | None = None


class JobListResponse(BaseModel):
    items: list[JobRead]


class RunCreate(BaseModel):
    dag_version_id: int
    triggered_by: EmailStr | str = "operator@example.com"


class StepResultRead(BaseModel):
    node_key: str
    status: str
    output_json: dict[str, Any]

    class Config:
        from_attributes = True


class RunRead(BaseModel):
    id: int
    job_id: int
    dag_version_id: int
    status: str
    triggered_by: str
    final_score: float | None
    error_message: str | None
    step_results: list[StepResultRead] = []

    class Config:
        from_attributes = True


class AlertRead(BaseModel):
    id: int
    type: str
    severity: str
    channel: str
    message: str
    related_run_id: int | None
    created_at: datetime

    class Config:
        from_attributes = True


class AlertsResponse(BaseModel):
    items: list[AlertRead]
