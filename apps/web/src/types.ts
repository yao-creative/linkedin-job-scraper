export type Job = {
  id: number;
  title: string;
  company_name: string;
  location: string;
  normalized_status: string;
  linkedin_job_url: string;
  latest_enrichment_run_id: number | null;
  latest_score: number | null;
};

export type Alert = {
  id: number;
  type: string;
  severity: string;
  channel: string;
  message: string;
  related_run_id: number | null;
  created_at: string;
};

export type DagNode = {
  id: string;
  type: string;
  label: string;
  config: Record<string, unknown>;
};

export type DagEdge = {
  id: string;
  source: string;
  target: string;
};

export type DagTemplate = {
  id: number;
  name: string;
  status: string;
  latest_version_id: number | null;
};

export type EnrichmentRun = {
  id: number;
  job_id: number;
  dag_version_id: number;
  status: string;
  triggered_by: string;
  final_score: number | null;
  error_message: string | null;
  step_results: Array<{ node_key: string; status: string; output_json: Record<string, unknown> }>;
};
