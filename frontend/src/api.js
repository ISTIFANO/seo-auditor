// Tiny API client. Uses a relative /api base so the Vite dev proxy (or any
// reverse proxy in production) forwards calls to the FastAPI backend.

const BASE = "/api";

async function safeJson(res) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

export async function startAudit(payload) {
  const res = await fetch(`${BASE}/audits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const body = await safeJson(res);
    throw new Error(detailToMessage(body) || `Request failed (HTTP ${res.status})`);
  }
  return res.json();
}

export async function getAudit(id) {
  const res = await fetch(`${BASE}/audits/${id}`);
  if (!res.ok) throw new Error(`Could not load audit (HTTP ${res.status})`);
  return res.json();
}

export function reportUrl(id) {
  return `${BASE}/audits/${id}/report`;
}

// FastAPI validation errors arrive as { detail: [...] }; flatten to a string.
function detailToMessage(body) {
  if (!body || !body.detail) return null;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) {
    return body.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  return null;
}
