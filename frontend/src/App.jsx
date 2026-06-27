import { useEffect, useRef, useState } from "react";
import { getAudit, reportUrl, startAudit } from "./api";
import AuditForm from "./components/AuditForm.jsx";
import Summary from "./components/Summary.jsx";
import IssueList from "./components/IssueList.jsx";
import PagesTable from "./components/PagesTable.jsx";
import Keywords from "./components/Keywords.jsx";
import Tutorial from "./components/Tutorial.jsx";
import { downloadRobots, downloadSitemap } from "./sitemap";

const REPO = "https://github.com/ISTIFANO/seo-auditor";

// Lazy-load the (heavy) jsPDF bundle only when the user actually downloads.
async function handleDownloadPdf(result) {
  const { downloadReportPdf } = await import("./pdf");
  downloadReportPdf(result);
}

export default function App() {
  const [job, setJob] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [booted, setBooted] = useState(false);
  const [tutorialOpen, setTutorialOpen] = useState(false);
  const pollRef = useRef(null);

  useEffect(() => {
    const t = setTimeout(() => setBooted(true), 800);
    let t2;
    if (!localStorage.getItem("seo_tutorial_seen")) {
      t2 = setTimeout(() => setTutorialOpen(true), 1100);
    }
    return () => {
      clearTimeout(t);
      clearTimeout(t2);
      clearInterval(pollRef.current);
    };
  }, []);

  function closeTutorial() {
    setTutorialOpen(false);
    localStorage.setItem("seo_tutorial_seen", "1");
  }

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
    <>
      <div className={`app-loader ${booted ? "hide" : ""}`} aria-hidden="true">
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <img className="loader-logo" src="/imgs/logo.png" alt="SEO Auditor" />
          <div className="pl"><i /></div>
        </div>
      </div>

      <Tutorial open={tutorialOpen} onClose={closeTutorial} />

      <div className="page">
        <header className="appbar">
          <div className="brand-logo">
            <img src="/imgs/logo.png" alt="SEO Auditor" />
          </div>
          <div className="spacer" />
          <button className="btn btn-glass" onClick={() => setTutorialOpen(true)}>
            <i className="ti ti-help-circle" /> How it works
          </button>
          <a className="icon-btn" href={REPO} target="_blank" rel="noreferrer" aria-label="Source on GitHub">
            <i className="ti ti-brand-github" />
          </a>
        </header>

        <section className="hero glass">
          <span className="eyebrow"><i className="ti ti-sparkles" /> Self-audit, done right</span>
          <h2>Audit your site's<br /><span className="g">SEO health in seconds.</span></h2>
          <p>
            Crawl a site you own and review titles, links, alt text, schema and more —
            politely rate-limited and rendered in one clean report.
          </p>
        </section>

        <AuditForm onSubmit={handleStart} disabled={submitting || running} />

        <p className="disclaimer">
          <i className="ti ti-shield-check" style={{ fontSize: 16 }} />
          Only audit domains you own or are authorised to test. Keep the delay polite.
        </p>

        {error && (
          <div className="alert alert--error">
            <i className="ti ti-alert-triangle" /> {error}
          </div>
        )}

        {running && (
          <div className="glass progress">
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
          <div className="alert alert--error">
            <i className="ti ti-alert-triangle" /> Audit failed: {job.error}
          </div>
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
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <button className="btn btn-primary" onClick={() => handleDownloadPdf(result)}>
                  <i className="ti ti-file-type-pdf" /> Download PDF
                </button>
                <button className="btn btn-glass" onClick={() => downloadSitemap(result)}>
                  <i className="ti ti-sitemap" /> sitemap.xml
                </button>
                <button className="btn btn-glass" onClick={() => downloadRobots(result)}>
                  <i className="ti ti-robot" /> robots.txt
                </button>
                <a className="btn btn-glass" href={reportUrl(job.id)} target="_blank" rel="noreferrer">
                  <i className="ti ti-external-link" /> HTML report
                </a>
              </div>
            </div>
            <Summary summary={result.summary} />
            <IssueList issues={result.issues} />
            {result.keywords && <Keywords data={result.keywords} />}
            <PagesTable pages={result.pages} />
          </>
        )}

        <footer className="site-foot">
          Have a question?{" "}
          <a href="https://www.instagram.com/aamir_el_amiri/" target="_blank" rel="noreferrer">
            Ask me on Instagram <i className="ti ti-brand-instagram" />
          </a>
        </footer>
      </div>
    </>
  );
}
