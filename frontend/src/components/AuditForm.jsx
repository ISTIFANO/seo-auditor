import { useState } from "react";

export default function AuditForm({ onSubmit, disabled }) {
  const [url, setUrl] = useState("");
  const [maxPages, setMaxPages] = useState(50);
  const [delay, setDelay] = useState(1);
  const [obeyRobots, setObeyRobots] = useState(true);

  function submit(e) {
    e.preventDefault();
    if (!url.trim()) return;
    onSubmit({
      url: url.trim(),
      max_pages: Number(maxPages),
      delay: Number(delay),
      obey_robots: obeyRobots,
    });
  }

  return (
    <form className="glass form" onSubmit={submit}>
      <div className="field">
        <i className="ti ti-world-www fi" />
        <input
          type="url"
          placeholder=" "
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
        />
        <label>Website URL</label>
      </div>

      <div className="form-row">
        <div className="field">
          <i className="ti ti-stack-2 fi" />
          <input
            type="number"
            min="1"
            max="5000"
            placeholder=" "
            value={maxPages}
            onChange={(e) => setMaxPages(e.target.value)}
          />
          <label>Max pages</label>
        </div>

        <div className="field">
          <i className="ti ti-clock fi" />
          <input
            type="number"
            min="0"
            step="0.1"
            placeholder=" "
            value={delay}
            onChange={(e) => setDelay(e.target.value)}
          />
          <label>Delay (s)</label>
        </div>

        <label className="check">
          <input
            type="checkbox"
            checked={obeyRobots}
            onChange={(e) => setObeyRobots(e.target.checked)}
          />
          Obey robots.txt
        </label>
      </div>

      <button className="btn btn-primary" type="submit" disabled={disabled} style={{ width: "100%" }}>
        {disabled ? (
          <>
            <i className="ti ti-loader-2" style={{ animation: "spin 0.8s linear infinite" }} /> Running…
          </>
        ) : (
          <>
            <i className="ti ti-radar-2" /> Run audit
          </>
        )}
      </button>
    </form>
  );
}
