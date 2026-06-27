export default function IssueList({ issues }) {
  if (!issues.length) {
    return <div className="card empty">No issues found. 🎉</div>;
  }

  const byCategory = {};
  for (const issue of issues) {
    (byCategory[issue.category] ||= []).push(issue);
  }

  return (
    <section className="section">
      <h3>Findings ({issues.length})</h3>
      {Object.entries(byCategory).map(([category, items]) => (
        <div className="card cat" key={category}>
          <div className="cat__head">
            <span>{category}</span>
            <span>{items.length}</span>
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
