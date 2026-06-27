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
    <form className="card form" onSubmit={submit}>
      <label className="field field--wide">
        <span>Website URL</span>
        <input
          type="url"
          placeholder="https://your-domain.com"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
        />
      </label>

      <label className="field">
        <span>Max pages</span>
        <input
          type="number"
          min="1"
          max="5000"
          value={maxPages}
          onChange={(e) => setMaxPages(e.target.value)}
        />
      </label>

      <label className="field">
        <span>Delay (s)</span>
        <input
          type="number"
          min="0"
          step="0.1"
          value={delay}
          onChange={(e) => setDelay(e.target.value)}
        />
      </label>

      <label className="field field--check">
        <input
          type="checkbox"
          checked={obeyRobots}
          onChange={(e) => setObeyRobots(e.target.checked)}
        />
        <span>Obey robots.txt</span>
      </label>

      <button className="btn btn--primary" type="submit" disabled={disabled}>
        {disabled ? "Running…" : "Run audit"}
      </button>
    </form>
  );
}
