export default function Summary({ summary }) {
  const cards = [
    { label: "Pages crawled", value: summary.pages_crawled, kind: "ok" },
    { label: "Errors", value: summary.errors, kind: "error" },
    { label: "Warnings", value: summary.warnings, kind: "warn" },
    { label: "Notices", value: summary.notices, kind: "info" },
    {
      label: "Failed requests",
      value: summary.failed_requests,
      kind: summary.failed_requests ? "error" : "ok",
    },
  ];

  return (
    <div className="cards">
      {cards.map((c) => (
        <div key={c.label} className={`card stat stat--${c.kind}`}>
          <div className="stat__n">{c.value}</div>
          <div className="stat__l">{c.label}</div>
        </div>
      ))}
    </div>
  );
}
