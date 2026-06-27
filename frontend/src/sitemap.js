// Build sitemap.xml / robots.txt from an audit result and download them.

function esc(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export function buildSitemap(result) {
  const urls = [...new Set(result.pages.filter((p) => p.ok && p.is_html).map((p) => p.url))].sort();
  const lastmod = new Date().toISOString().slice(0, 10);
  const body = urls
    .map((u) => `  <url><loc>${esc(u)}</loc><lastmod>${lastmod}</lastmod></url>`)
    .join("\n");
  return (
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    body +
    "\n</urlset>\n"
  );
}

export function buildRobots(result) {
  let origin = "";
  try {
    origin = new URL(result.start_url).origin;
  } catch {
    origin = "";
  }
  return `User-agent: *\nAllow: /\n\nSitemap: ${origin}/sitemap.xml\n`;
}

export function downloadText(filename, text, type) {
  const blob = new Blob([text], { type: type || "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function downloadSitemap(result) {
  downloadText("sitemap.xml", buildSitemap(result), "application/xml");
}

export function downloadRobots(result) {
  downloadText("robots.txt", buildRobots(result), "text/plain");
}
