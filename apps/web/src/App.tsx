import { useEffect, useState } from "react";
import ReactFlow, { Background, Controls, MarkerType, type Edge, type Node } from "reactflow";
import "reactflow/dist/style.css";
import { api } from "./api";
import type { Alert, DagEdge, DagNode, DagTemplate, EnrichmentRun, Job } from "./types";

const defaultNodes: DagNode[] = [
  { id: "extract-skills", type: "extract_skills", label: "Extract Skills", config: {} },
  { id: "salary-hints", type: "salary_hints", label: "Salary Hints", config: {} },
  { id: "company-metadata", type: "company_metadata", label: "Company Metadata", config: {} },
  { id: "fit-score", type: "fit_score", label: "Fit Score", config: {} },
];

const defaultEdges: DagEdge[] = [
  { id: "e1", source: "extract-skills", target: "fit-score" },
  { id: "e2", source: "salary-hints", target: "fit-score" },
  { id: "e3", source: "company-metadata", target: "fit-score" },
];

function toFlowNode(node: DagNode, index: number): Node {
  return {
    id: node.id,
    position: { x: 80 + (index % 2) * 260, y: 60 + Math.floor(index / 2) * 160 },
    data: { label: node.label },
    type: "default",
  };
}

function toFlowEdge(edge: DagEdge): Edge {
  return {
    ...edge,
    markerEnd: { type: MarkerType.ArrowClosed },
  };
}

export function App() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [dags, setDags] = useState<DagTemplate[]>([]);
  const [selectedDagId, setSelectedDagId] = useState<number | null>(null);
  const [dagName, setDagName] = useState("Default enrichment DAG");
  const [dagNodes, setDagNodes] = useState<DagNode[]>(defaultNodes);
  const [dagEdges] = useState<DagEdge[]>(defaultEdges);
  const [selectedRun, setSelectedRun] = useState<EnrichmentRun | null>(null);
  const [crawlQuery, setCrawlQuery] = useState("python");
  const [crawlLocation, setCrawlLocation] = useState("Remote");
  const [statusMessage, setStatusMessage] = useState("Ready");

  async function loadDashboard() {
    const [jobsResponse, alertsResponse, dagsResponse] = await Promise.all([
      api.listJobs(),
      api.listAlerts(),
      api.listDags(),
    ]);
    setJobs(jobsResponse.items);
    setAlerts(alertsResponse.items);
    setDags(dagsResponse);
    if (!selectedDagId && dagsResponse[0]?.id) {
      setSelectedDagId(dagsResponse[0].id);
    }
  }

  useEffect(() => {
    void loadDashboard();
  }, []);

  async function handleStartCrawl() {
    setStatusMessage("Starting crawl...");
    await api.crawl(crawlQuery, crawlLocation);
    await loadDashboard();
    setStatusMessage("Crawl completed and jobs refreshed.");
  }

  async function handleSaveDag() {
    if (selectedDagId) {
      await api.updateDag(selectedDagId, dagName, dagNodes, dagEdges);
      setStatusMessage("DAG draft updated.");
    } else {
      const dag = await api.createDag(dagName, dagNodes, dagEdges);
      setSelectedDagId(dag.id);
      setStatusMessage("DAG created.");
    }
    await loadDashboard();
  }

  async function handlePublishDag() {
    if (!selectedDagId) {
      return;
    }
    await api.publishDag(selectedDagId);
    setStatusMessage("DAG published.");
    await loadDashboard();
  }

  async function handleRunDag(jobId: number) {
    if (!selectedDagId) {
      setStatusMessage("Create and publish a DAG first.");
      return;
    }
    const dag = dags.find((item) => item.id === selectedDagId);
    if (!dag?.latest_version_id) {
      setStatusMessage("Selected DAG has no version.");
      return;
    }
    const run = await api.runDag(jobId, dag.latest_version_id);
    setSelectedRun(run);
    setStatusMessage(`Run ${run.id} finished with status ${run.status}.`);
    await loadDashboard();
  }

  async function handleViewRuns(jobId: number) {
    const runs = await api.listRuns(jobId);
    setSelectedRun(runs[0] ?? null);
  }

  const flowNodes = dagNodes.map(toFlowNode);
  const flowEdges = dagEdges.map(toFlowEdge);

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">LinkedIn Crawl + DAG Enrichment</p>
          <h1>Operator console for crawl runs, row enrichment, and alerts.</h1>
          <p className="subtitle">{statusMessage}</p>
        </div>
        <div className="hero-card">
          <label>
            Query
            <input value={crawlQuery} onChange={(event) => setCrawlQuery(event.target.value)} />
          </label>
          <label>
            Location
            <input value={crawlLocation} onChange={(event) => setCrawlLocation(event.target.value)} />
          </label>
          <button onClick={() => void handleStartCrawl()}>Start Crawl</button>
        </div>
      </header>

      <main className="grid">
        <section className="panel span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Jobs</p>
              <h2>Jobs table</h2>
            </div>
          </div>
          <table>
            <thead>
              <tr>
                <th>Role</th>
                <th>Company</th>
                <th>Location</th>
                <th>Status</th>
                <th>Score</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id}>
                  <td>
                    <a href={job.linkedin_job_url} target="_blank" rel="noreferrer">
                      {job.title}
                    </a>
                  </td>
                  <td>{job.company_name}</td>
                  <td>{job.location}</td>
                  <td>{job.normalized_status}</td>
                  <td>{job.latest_score ? job.latest_score.toFixed(1) : "Pending"}</td>
                  <td className="actions">
                    <button onClick={() => void handleRunDag(job.id)}>Run DAG</button>
                    <button className="ghost" onClick={() => void handleViewRuns(job.id)}>
                      View Run
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Editor</p>
              <h2>DAG builder</h2>
            </div>
          </div>
          <label>
            DAG name
            <input value={dagName} onChange={(event) => setDagName(event.target.value)} />
          </label>
          <div className="toolbar">
            <button onClick={() => void handleSaveDag()}>{selectedDagId ? "Save Draft" : "Create DAG"}</button>
            <button className="ghost" onClick={() => void handlePublishDag()}>
              Publish
            </button>
          </div>
          <div className="dag-list">
            {dags.map((dag) => (
              <button
                key={dag.id}
                className={dag.id === selectedDagId ? "dag-pill active" : "dag-pill"}
                onClick={() => setSelectedDagId(dag.id)}
              >
                {dag.name} · {dag.status}
              </button>
            ))}
          </div>
          <div className="flow-shell">
            <ReactFlow nodes={flowNodes} edges={flowEdges} fitView>
              <Background />
              <Controls />
            </ReactFlow>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Runs</p>
              <h2>Latest row run</h2>
            </div>
          </div>
          {selectedRun ? (
            <div className="run-card">
              <p>
                Run #{selectedRun.id} · {selectedRun.status}
              </p>
              <p>Triggered by {selectedRun.triggered_by}</p>
              <p>Final score: {selectedRun.final_score ?? "n/a"}</p>
              <ul>
                {selectedRun.step_results.map((step) => (
                  <li key={step.node_key}>
                    <strong>{step.node_key}</strong> · {step.status}
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="empty">Select a row run to inspect the latest step outputs.</p>
          )}
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Alerts</p>
              <h2>In-app alerts</h2>
            </div>
          </div>
          <div className="alerts">
            {alerts.map((alert) => (
              <article key={alert.id} className={`alert severity-${alert.severity}`}>
                <p>{alert.message}</p>
                <span>
                  {alert.channel} · {new Date(alert.created_at).toLocaleString()}
                </span>
              </article>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
