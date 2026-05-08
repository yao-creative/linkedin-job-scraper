import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "./App";

const fetchMock = vi.fn();
vi.stubGlobal("fetch", fetchMock);

function jsonResponse(body: unknown) {
  return Promise.resolve({
    ok: true,
    json: async () => body,
  });
}

beforeEach(() => {
  fetchMock.mockReset();
});

test("renders jobs and triggers crawl", async () => {
  fetchMock
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse([]))
    .mockImplementationOnce(() => jsonResponse({ id: 1, status: "completed", query: "python", location: "Remote", pages_crawled: 2 }))
    .mockImplementationOnce(() => jsonResponse({ items: [{ id: 1, title: "Python Engineer", company_name: "Acme", location: "Remote", normalized_status: "crawled", linkedin_job_url: "https://example.com", latest_enrichment_run_id: null, latest_score: null }] }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse([]));

  render(<App />);

  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3));
  fireEvent.click(screen.getByRole("button", { name: "Start Crawl" }));

  await waitFor(() => expect(screen.getByText("Python Engineer")).toBeInTheDocument());
});

test("creates and publishes a dag", async () => {
  fetchMock
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse([]))
    .mockImplementationOnce(() => jsonResponse({ id: 1, name: "Default enrichment DAG", status: "draft", latest_version_id: 10 }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse([{ id: 1, name: "Default enrichment DAG", status: "draft", latest_version_id: 10 }]))
    .mockImplementationOnce(() => jsonResponse({ id: 10 }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse({ items: [] }))
    .mockImplementationOnce(() => jsonResponse([{ id: 1, name: "Default enrichment DAG", status: "published", latest_version_id: 10 }]));

  render(<App />);
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3));

  fireEvent.click(screen.getByRole("button", { name: "Create DAG" }));
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(7));

  fireEvent.click(screen.getByRole("button", { name: "Publish" }));
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(11));
});
