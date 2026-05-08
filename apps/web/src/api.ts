import type { Alert, DagEdge, DagNode, DagTemplate, EnrichmentRun, Job } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const api = {
  crawl: (query: string, location: string) =>
    request("/api/crawls", {
      method: "POST",
      body: JSON.stringify({ query, location, filters: { remote: true } }),
    }),
  listJobs: () => request<{ items: Job[] }>("/api/jobs"),
  listAlerts: () => request<{ items: Alert[] }>("/api/alerts"),
  listDags: () => request<DagTemplate[]>("/api/dags"),
  createDag: (name: string, nodes: DagNode[], edges: DagEdge[]) =>
    request<DagTemplate>("/api/dags", {
      method: "POST",
      body: JSON.stringify({ name, nodes, edges }),
    }),
  updateDag: (id: number, name: string, nodes: DagNode[], edges: DagEdge[]) =>
    request<DagTemplate>(`/api/dags/${id}`, {
      method: "PUT",
      body: JSON.stringify({ name, nodes, edges }),
    }),
  publishDag: (id: number) =>
    request<{ id: number }>(`/api/dags/${id}/publish`, {
      method: "POST",
    }),
  runDag: (jobId: number, dagVersionId: number) =>
    request<EnrichmentRun>(`/api/jobs/${jobId}/runs`, {
      method: "POST",
      body: JSON.stringify({ dag_version_id: dagVersionId }),
    }),
  listRuns: (jobId: number) => request<EnrichmentRun[]>(`/api/jobs/${jobId}/runs`),
};
