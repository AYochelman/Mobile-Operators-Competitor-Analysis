/* API client of the US plan-comparison page. Deliberately separate from
 * lib/api.js: the standalone US site (vite.us.config.js) must not carry the
 * Israeli dashboard's endpoints, auth headers or Hebrew strings.
 *
 * Two modes:
 *  - API (inside MOCA, /us-plans): Flask endpoints /api/us/*.
 *  - STATIC (the standalone site, VITE_US_STATIC=true): files baked at build
 *    time by scripts/export_us_static.py - /data/us-compare.json and
 *    /data/cov/<first 3 ZIP digits>.json - so the public site never calls the
 *    box at home. The usage beacon is off in this mode (no server to receive it). */
const API_BASE = import.meta.env.VITE_API_URL || ''
const STATIC = import.meta.env.VITE_US_STATIC === 'true'
const HEADERS = { 'Content-Type': 'application/json', 'ngrok-skip-browser-warning': 'true' }

const NOT_FOUND = { ok: false, status: 404, data: { error: 'not_found', reason: 'no_zip_area' } }

async function staticCoverage(zip) {
  const z = String(zip || '').trim()
  if (!/^\d{5}$/.test(z)) return { ok: false, status: 400, data: { error: 'zip must be 5 digits' } }
  const res = await fetch(`/data/cov/${z.slice(0, 3)}.json`)
  // No shard = no ZIP area starts with these digits. (The SPA fallback may
  // answer 200 with index.html instead of 404, hence the JSON check below.)
  if (res.status === 404) return NOT_FOUND
  if (!res.ok) return { ok: false, status: res.status, data: null }
  let shard = null
  try { shard = await res.json() } catch { return NOT_FOUND }
  const row = shard?.z?.[z]
  if (!row) return NOT_FOUND
  const vals = Object.fromEntries((shard.layers || []).map((k, i) => [k, row[i]]))
  const networks = {}
  for (const n of ['verizon', 'att', 'tmobile']) networks[n] = { '4g': vals[`${n}_4g`] ?? null, '5g': vals[`${n}_5g`] ?? null }
  return { ok: true, status: 200, data: { zip: z, as_of: shard.as_of, source: shard.source, networks } }
}

export const usApi = {
  getUsCompare: async () => {
    const res = STATIC
      ? await fetch('/data/us-compare.json')
      : await fetch(`${API_BASE}/api/us/compare`, { headers: HEADERS })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  },
  // Coverage by ZIP (FCC data). API mode POSTs so the ZIP stays out of URLs
  // and logs; static mode fetches only the 3-digit shard. Resolves to
  // { ok, status, data } so a 404 (no ZIP area / no data yet) is a normal
  // answer, not an exception.
  getUsCoverage: async (zip) => {
    if (STATIC) return staticCoverage(zip)
    const res = await fetch(`${API_BASE}/api/us/coverage`, { method: 'POST', headers: HEADERS, body: JSON.stringify({ zip }) })
    let data = null
    try { data = await res.json() } catch { /* empty body */ }
    return { ok: res.ok, status: res.status, data }
  },
  // Anonymous traffic beacon (page_view / lines_pick / carrier_click). Fire-and-forget.
  trackUs: (payload) => {
    if (STATIC) return Promise.resolve()
    return fetch(`${API_BASE}/api/us/event`, {
      method: 'POST', headers: HEADERS, body: JSON.stringify(payload), keepalive: true,
    }).catch(() => {})
  },
}
