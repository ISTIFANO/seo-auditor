export default function IssueList({ issues }) {
  if (!issues.length) {
    return (
      <div className="glass empty">
        <div className="orb"><i className="ti ti-circle-check" /></div>
        <h4>No issues found</h4>
        <p className="muted">This site looks healthy. Nicely done.</p>
      </div>
    );
  }

  const byCategory = {};
  for (const issue of issues) {
    (byCategory[issue.category] ||= []).push(issue);
  }

  return (
    <section className="section">
      <div className="section-head">
        <h3>Findings ({issues.length})</h3>
      </div>
      {Object.entries(byCategory).map(([category, items]) => (
        <div className="glass cat" key={category}>
          <div className="cat__head">
            <span>{category}</span>
            <span className="count">{items.length}</span>
          </div>
          {items.map((it, idx) => (
            <div className="issue" key={idx}>
              <div className="issue__msg">
                <span className={`badge badge--${it.severity}`}>{it.severity}</span>
                <span>{it.message}</span>
              </div>
              {it.url && (
                <a className="issue__url" href={it.url} target="_blank" rel="noreferrer">
                  {it.url}
                </a>
              )}
              {it.detail && <div className="issue__detail">{it.detail}</div>}
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}
