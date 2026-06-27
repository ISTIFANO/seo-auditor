export default function Summary({ summary }) {
  const cards = [
    { label: "Pages crawled", value: summary.pages_crawled, kind: "ok", icon: "ti-file-search" },
    { label: "Errors", value: summary.errors, kind: "error", icon: "ti-alert-octagon" },
    { label: "Warnings", value: summary.warnings, kind: "warn", icon: "ti-alert-triangle" },
    { label: "Notices", value: summary.notices, kind: "info", icon: "ti-info-circle" },
    {
      label: "Failed requests",
      value: summary.failed_requests,
      kind: summary.failed_requests ? "error" : "ok",
      icon: "ti-plug-connected-x",
    },
  ];

  return (
    <div className="cards">
      {cards.map((c) => (
        <div key={c.label} className={`glass stat stat--${c.kind}`}>
          <div className="ico"><i className={`ti ${c.icon}`} /></div>
          <div className="stat__n">{c.value}</div>
          <div className="stat__l">{c.label}</div>
        </div>
      ))}
    </div>
  );
}
