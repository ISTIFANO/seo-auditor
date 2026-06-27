function YesNo({ value }) {
  return (
    <span className={`pill ${value ? "pill--good" : "pill--bad"}`}>
      {value ? "yes" : "no"}
    </span>
  );
}

export default function PagesTable({ pages }) {
  return (
    <section className="section">
      <div className="section-head">
        <h3>Crawled pages ({pages.length})</h3>
      </div>
      <div className="glass table-wrap">
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>URL</th>
                <th>Status</th>
                <th>Time</th>
                <th>Title</th>
                <th>Meta</th>
                <th>Schema</th>
                <th>Imgs</th>
              </tr>
            </thead>
            <tbody>
              {pages.map((p) => (
                <tr key={p.url}>
                  <td className="url">
                    <a href={p.url} target="_blank" rel="noreferrer">{p.url}</a>
                  </td>
                  <td>
                    <span className={`pill ${p.ok ? "pill--good" : "pill--bad"}`}>
                      {p.error ? "ERR" : p.status_code}
                    </span>
                  </td>
                  <td>{p.load_time.toFixed(2)}s</td>
                  <td><YesNo value={p.has_title} /></td>
                  <td><YesNo value={p.has_meta_description} /></td>
                  <td><YesNo value={p.has_schema} /></td>
                  <td>
                    {p.image_count}
                    {p.images_missing_alt ? ` (${p.images_missing_alt} no-alt)` : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
