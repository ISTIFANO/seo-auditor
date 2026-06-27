import { useEffect, useRef, useState } from "react";
import { getAudit, reportUrl, startAudit } from "./api";
import AuditForm from "./components/AuditForm.jsx";
import Summary from "./components/Summary.jsx";
import IssueList from "./components/IssueList.jsx";
import PagesTable from "./components/PagesTable.jsx";

export default function App() {
  const [job, setJob] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const pollRef = useRef(null);

  // Clean up the polling interval on unmount.
  useEffect(() => () => clearInterval(pollRef.current), []);

  function stopPolling() {
    clearInterval(pollRef.current);
    pollRef.current = null;
  }

  function poll(id) {
    pollRef.current = setInterval(async () => {
      try {
        const data = await getAudit(id);
        setJob(data);
        if (data.status === "done" || data.status === "error") stopPolling();
      } catch (e) {
        setError(e.message);
        stopPolling();
      }
    }, 1500);
  }

  async function handleStart(payload) {
    setError(null);
    setJob(null);
    setSubmitting(true);
    stopPolling();
    try {
      const created = await startAudit(payload);
      setJob(created);
      poll(created.id);
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  const running = job && (job.status === "pending" || job.status === "running");
  const result = job?.status === "done" ? job.result : null;

  return (
    <div className="app">
      <header className="app__header">
        <h1>🔍 SEO Auditor</h1>
        <p>Crawl a site you own and review its SEO health — titles, links, alt text, schema and more.</p>
      </header>

      <AuditForm onSubmit={handleStart} disabled={submitting || running} />

      <p className="disclaimer">
        Only audit domains you own or are authorised to test. Keep the delay polite.
      </p>

      {error && <div className="alert alert--error">{error}</div>}

      {running && (
        <div className="card progress">
          <span className="spinner" aria-hidden="true" />
          <div>
            <strong>{job.status === "pending" ? "Queued…" : "Crawling…"}</strong>
            <div className="muted">
              {job.progress?.crawled || 0} page(s) fetched
              {job.progress?.last_url ? ` · ${job.progress.last_url}` : ""}
            </div>
          </div>
        </div>
      )}

      {job?.status === "error" && (
        <div className="alert alert--error">Audit failed: {job.error}</div>
      )}

      {result && (
        <>
          <div className="result-head">
            <div>
              <h2>{result.domain}</h2>
              <div className="muted">
                {result.start_url} · {result.started_at} → {result.finished_at}
              </div>
            </div>
            <a className="btn" href={reportUrl(job.id)} target="_blank" rel="noreferrer">
              Open full HTML report ↗
            </a>
          </div>
          <Summary summary={result.summary} />
          <IssueList issues={result.issues} />
          <PagesTable pages={result.pages} />
        </>
      )}
    </div>
  );
}
