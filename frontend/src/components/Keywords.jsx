import { useMemo, useState } from "react";

function scoreClass(s) {
  if (s >= 80) return "good";
  if (s >= 55) return "warn";
  return "bad";
}

export default function Keywords({ data }) {
  const [q, setQ] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [open, setOpen] = useState(null);

  const ql = q.trim().toLowerCase();

  const topKw = useMemo(
    () => (data?.site_index || []).filter((k) => !ql || k.keyword.includes(ql)),
    [data, ql]
  );
  const maxDensity = useMemo(
    () => Math.max(1, ...(data?.site_index || []).map((k) => k.avg_density)),
    [data]
  );
  const pages = useMemo(
    () =>
      (data?.pages || [])
        .filter((p) => p.seo_score >= minScore)
        .filter(
          (p) =>
            !ql ||
            (p.focus_keyword || "").includes(ql) ||
            p.url.toLowerCase().includes(ql)
        )
        .sort((a, b) => a.seo_score - b.seo_score),
    [data, ql, minScore]
  );

  if (!data || !data.pages?.length) return null;
  const top = data.site_index[0];
  const sum = data.summary;

  return (
    <section className="section">
      <div className="kw-head">
        <h3>Inferred keywords</h3>
        <span className="kw-disclaimer">
          <i className="ti ti-info-circle" /> On-page signals only — not Google ranking data
        </span>
      </div>

      {/* Focus + summary */}
      <div className="kw-top">
        <div className="glass kw-focus">
          <span className="kw-focus__label">Primary inferred keyword</span>
          <span className="kw-focus__kw">{top ? top.keyword : "—"}</span>
          {top && (
            <span className="kw-focus__meta">
              on {top.pages} page(s) · {top.avg_density}% avg density
            </span>
          )}
        </div>
        <div className="kw-chips">
          <div className="glass kw-chip"><b>{sum.pages_analyzed}</b><span>Pages analyzed</span></div>
          <div className="glass kw-chip"><b>{sum.unique_keywords}</b><span>Unique keywords</span></div>
          <div className="glass kw-chip"><b>{sum.cannibalized_keywords}</b><span>Cannibalized</span></div>
        </div>
      </div>

      {/* Explorer filters */}
      <div className="kw-filters glass">
        <div className="kw-search">
          <i className="ti ti-search" />
          <input
            placeholder="Search a keyword or page…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
        <label className="kw-min">
          Min SEO score
          <select value={minScore} onChange={(e) => setMinScore(Number(e.target.value))}>
            <option value={0}>Any</option>
            <option value={50}>50+</option>
            <option value={70}>70+</option>
            <option value={85}>85+</option>
          </select>
        </label>
      </div>

      {/* Density chart */}
      {topKw.length > 0 && (
        <div className="glass kw-card">
          <h4 className="kw-card__title">Keyword density (top inferred)</h4>
          <div className="kw-bars">
            {topKw.slice(0, 12).map((k) => (
              <div className="kw-bar" key={k.keyword}>
                <span className="kw-bar__label" title={k.keyword}>{k.keyword}</span>
                <div className="kw-bar__track">
                  <i style={{ width: `${Math.max(4, (k.avg_density / maxDensity) * 100)}%` }} />
                </div>
                <span className="kw-bar__val">{k.avg_density}% · {k.pages}p</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Cannibalization */}
      {data.cannibalization.length > 0 && (
        <div className="glass table-wrap">
          <div className="cat__head"><span>Keyword cannibalization</span>
            <span className="count">{data.cannibalization.length}</span></div>
          <div className="table-scroll">
            <table>
              <thead><tr><th>Focus keyword</th><th>Pages</th><th>Similarity</th><th>Suggested primary</th></tr></thead>
              <tbody>
                {data.cannibalization.map((c) => (
                  <tr key={c.keyword + c.primary}>
                    <td style={{ color: "var(--text-1)", fontWeight: 600 }}>{c.keyword}</td>
                    <td>{c.pages.length}</td>
                    <td><span className={`pill ${c.similarity >= 0.5 ? "pill--bad" : "pill--good"}`}>{Math.round(c.similarity * 100)}%</span></td>
                    <td className="url"><a href={c.primary} target="_blank" rel="noreferrer">{c.primary}</a></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Per-page explorer */}
      <div className="glass table-wrap">
        <div className="cat__head"><span>Per-page focus keyword &amp; SEO score</span>
          <span className="count">{pages.length}</span></div>
        <div className="table-scroll">
          <table>
            <thead><tr><th></th><th>URL</th><th>Focus keyword</th><th>SEO score</th><th>Words</th><th>Issues</th></tr></thead>
            <tbody>
              {pages.map((p) => (
                <PageRow key={p.url} p={p} open={open === p.url} onToggle={() => setOpen(open === p.url ? null : p.url)} />
              ))}
              {pages.length === 0 && (
                <tr><td colSpan={6} style={{ color: "var(--text-3)" }}>No pages match your filters.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function PageRow({ p, open, onToggle }) {
  return (
    <>
      <tr onClick={onToggle} style={{ cursor: "pointer" }}>
        <td><i className={`ti ti-chevron-${open ? "down" : "right"}`} style={{ color: "var(--text-3)" }} /></td>
        <td className="url"><a href={p.url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>{p.url}</a></td>
        <td style={{ color: "var(--text-1)" }}>{p.focus_keyword || <span style={{ color: "var(--text-3)" }}>none</span>}</td>
        <td><span className={`pill pill--${scoreClass(p.seo_score)}`}>{p.seo_score}</span></td>
        <td>{p.word_count}</td>
        <td>{p.issues.length}</td>
      </tr>
      {open && (
        <tr className="kw-expand">
          <td></td>
          <td colSpan={5}>
            {p.secondary_keywords.length > 0 && (
              <div className="kw-tags">
                {p.secondary_keywords.map((k) => <span key={k} className="kw-tag">{k}</span>)}
              </div>
            )}
            {p.issues.length > 0 && (
              <ul className="rec-list rec-list--issue">
                {p.issues.map((i, idx) => <li key={idx}><i className="ti ti-alert-triangle" /> {i}</li>)}
              </ul>
            )}
            {p.recommendations.length > 0 && (
              <ul className="rec-list">
                {p.recommendations.map((r, idx) => <li key={idx}><i className="ti ti-bulb" /> {r}</li>)}
              </ul>
            )}
          </td>
        </tr>
      )}
    </>
  );
}
