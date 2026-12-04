/* API client of the US plan-comparison page. Deliberately separate from
 * lib/api.js: the standalone US site (vite.us.config.js) must not carry the
 * Israeli dashboard's endpoints, auth headers or Hebrew strings. */
const API_BASE = import.meta.env.VITE_API_URL || ''
const HEADERS = { 'Content-Type': 'application/json', 'ngrok-skip-browser-warning': 'true' }

export const usApi = {
  getUsCompare: async () => {
    const res = await fetch(`${API_BASE}/api/us/compare`, { headers: HEADERS })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  },
  // Coverage by ZIP (FCC data). POST so the ZIP stays out of URLs and logs.
  // Resolves to { ok, status, data } so a 404 (no ZIP area / no data yet) is
  // a normal answer, not an exception.
  getUsCoverage: async (zip) => {
    const res = await fetch(`${API_BASE}/api/us/coverage`, { method: 'POST', headers: HEADERS, body: JSON.stringify({ zip }) })
    let data = null
    try { data = await res.json() } catch { /* empty body */ }
    return { ok: res.ok, status: res.status, data }
  },
  // Anonymous traffic beacon (page_view / lines_pick / carrier_click). Fire-and-forget.
  trackUs: (payload) =>
    fetch(`${API_BASE}/api/us/event`, {
      method: 'POST', headers: HEADERS, body: JSON.stringify(payload), keepalive: true,
    }).catch(() => {}),
}
