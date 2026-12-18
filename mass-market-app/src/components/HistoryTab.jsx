import { useState, useEffect, useMemo } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import * as XLSX from 'xlsx'
import { api } from '../lib/api'
import { useLang } from '../hooks/useLanguage'
import Spinner from './ui/Spinner'
import SearchableSelect from './ui/SearchableSelect'

const DOMESTIC_CARRIERS = [
  { id: 'partner',   label: 'פרטנר' },
  { id: 'pelephone', label: 'פלאפון' },
  { id: 'hotmobile', label: 'הוט מובייל' },
  { id: 'cellcom',   label: 'סלקום' },
  { id: 'mobile019', label: '019' },
  { id: 'xphone',    label: 'XPhone' },
  { id: 'wecom',     label: 'We-Com' },
  { id: 'neptucom',  label: 'Neptucom' },
  { id: 'golan',     label: 'גולן טלקום' },
  { id: 'rami_levy', label: 'רמי לוי' },
]

const GLOBAL_CARRIERS = [
  { id: 'tuki',             label: 'Tuki' },
  { id: 'terminalesim',     label: 'Terminal eSIM' },
  { id: 'airalo',           label: 'Airalo' },
  { id: 'pelephone_global', label: 'GlobalSIM' },
  { id: 'esimo',            label: 'eSIMo' },
  { id: 'simtlv',           label: 'SimTLV' },
  { id: 'world8',           label: '8 World' },
  { id: 'xphone_global',    label: 'XPhone Global' },
  { id: 'saily',            label: 'Saily' },
  { id: 'holafly',          label: 'Holafly' },
  { id: 'esimio',           label: 'eSIM.io' },
  { id: 'sparks',           label: 'Sparks' },
  { id: 'voye',             label: 'VOYE' },
  { id: 'orbit',            label: 'Orbit' },
  { id: 'travelsim',        label: 'Travel Sim' },
  { id: 'gomoworld',        label: 'GoMoWorld' },
  { id: 'tasim',            label: 'Tasim' },
  { id: 'maya',             label: 'Maya Mobile' },
  { id: 'bcengi',         label: 'Bcengi' },
  { id: 'esim70',         label: 'eSIM70' },
  { id: 'jetpack',        label: 'Jetpack' },
  { id: 'breez',          label: 'Breeze' },
  { id: 'bytesim',        label: 'ByteSim' },
  { id: 'besim',          label: 'Besim' },
  { id: 'yesim',          label: 'Yesim' },
  { id: 'nomad',          label: 'Nomad' },
  { id: 'ubigi',          label: 'Ubigi' },
  { id: 'alosim',         label: 'aloSIM' },
]

const CARRIERS_BY_TYPE = {
  domestic: DOMESTIC_CARRIERS,
  abroad:   DOMESTIC_CARRIERS,
  global:   GLOBAL_CARRIERS,
  content:  DOMESTIC_CARRIERS,
}

const PLAN_TYPE_LABELS = {
  domestic: { he: 'מקומי',   en: 'Domestic' },
  abroad:   { he: 'חו"ל',    en: 'Roaming' },
  global:   { he: 'גלובלי',  en: 'Global' },
  content:  { he: 'תוכן',    en: 'Content' },
}

const LINE_COLORS = [
  '#5c3317','#b06030','#e0956a','#d4845a',
  '#c87040','#a05828','#8a4820','#6e3818','#521e08','#3a0e00',
]

const BADGE_CONFIG = {
  price_change: {
    up:   { he: '⬆ עלייה', en: '⬆ Up',      cls: 'bg-red-100 text-red-700' },
    down: { he: '⬇ ירידה', en: '⬇ Down',    cls: 'bg-green-100 text-green-700' },
  },
  new_plan:      { he: '✦ חדש',    en: '✦ New',      cls: 'bg-blue-100 text-blue-700' },
  removed_plan:  { he: '✕ הוסר',   en: '✕ Removed',  cls: 'bg-orange-100 text-orange-700' },
  extras_change: { he: '✎ פרטים',  en: '✎ Details',  cls: 'bg-gray-100 text-gray-600' },
  details_change:{ he: '✎ פרטים',  en: '✎ Details',  cls: 'bg-gray-100 text-gray-600' },
}

function rangeToFrom(range) {
  const now = new Date()
  if (range === '30d')  { const d = new Date(now); d.setDate(d.getDate() - 30);        return d.toISOString().slice(0, 10) }
  if (range === '90d')  { const d = new Date(now); d.setDate(d.getDate() - 90);        return d.toISOString().slice(0, 10) }
  if (range === 'year') { const d = new Date(now); d.setFullYear(d.getFullYear() - 1); return d.toISOString().slice(0, 10) }
  return ''
}

function PriceTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-white border border-moca-border rounded-lg p-2 text-xs shadow-sm">
      <div className="font-semibold text-moca-text mb-1">{label}</div>
      {payload.map(p => (
        <div key={p.dataKey} style={{ color: p.color }}>
          {p.name}: ₪{p.value}
        </div>
      ))}
    </div>
  )
}

function Badge({ change }) {
  const { tt } = useLang()
  if (change.change_type === 'price_change') {
    const up = parseFloat(change.new_val) > parseFloat(change.old_val)
    const b = BADGE_CONFIG.price_change[up ? 'up' : 'down']
    return <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${b.cls}`}>{tt(b.he, b.en)}</span>
  }
  const b = BADGE_CONFIG[change.change_type]
  if (!b) return <span className="inline-block px-2 py-0.5 rounded-full text-xs font-semibold bg-gray-100 text-gray-500">{change.change_type}</span>
  return <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${b.cls}`}>{tt(b.he, b.en)}</span>
}

// Before / After cells. Numbers get ₪ and never wrap. Text (details_change
// "שם: ...", extras_change lists stored as a Python repr "['a', 'b']") is
// cleaned up, kept to a fixed width and clamped to two lines, so a long
// benefits list can no longer squeeze the plan-name column; the full text
// stays in the tooltip.
function textOf(v) {
  const s = String(v).trim()
  if (s.startsWith('[') && s.endsWith(']')) {
    const items = s.slice(1, -1).split(/['"]\s*,\s*['"]/)
      .map(x => x.replace(/^\s*['"]|['"]\s*$/g, '').trim())
      .filter(Boolean)
    return items.length ? items.join(' · ') : '-'
  }
  return s
}

function ValCell({ v }) {
  if (v === null || v === undefined || v === '') return <span>-</span>
  const n = Number(String(v).replace(/[₪,\s]/g, ''))
  if (Number.isFinite(n)) return <span className="whitespace-nowrap">₪{v}</span>
  const t = textOf(v)
  return <span title={t} className="w-36 whitespace-normal break-words line-clamp-2 leading-snug">{t}</span>
}

function Delta({ change }) {
  if (change.change_type !== 'price_change') return <span>-</span>
  try {
    const d = parseFloat(change.new_val) - parseFloat(change.old_val)
    const cls = d > 0 ? 'text-red-600 font-semibold' : 'text-green-600 font-semibold'
    return <span className={cls}>{d > 0 ? '+' : ''}₪{d.toFixed(0)}</span>
  } catch {
    return <span>-</span>
  }
}

export default function HistoryTab() {
  const { tt } = useLang()
  const [planType, setPlanType] = useState('domestic')
  const [carrier,  setCarrier]  = useState('pelephone')
  const [planName, setPlanName] = useState('all')
  const [range,    setRange]    = useState('year')
  const [changes,  setChanges]  = useState([])
  const [series,   setSeries]   = useState([])
  const [summary,  setSummary]  = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [analysis,       setAnalysis]       = useState(null)
  const [analyzeLoading, setAnalyzeLoading] = useState(false)
  // Currently-active plan names for the selected carrier+type. Sourced from the
  // plans tables (not the changes log) so the dropdown is populated even for
  // carriers that haven't had any detected changes yet.
  const [activePlanNames, setActivePlanNames] = useState([])

  // Reset plan selection when carrier or plan type changes
  useEffect(() => {
    setPlanName('all')
    setAnalysis(null)
    setAnalyzeLoading(false)
  }, [carrier, planType])

  // When the type changes to a category where the current carrier isn't
  // available (e.g. switching from domestic→global keeps `pelephone` selected
  // even though it isn't in GLOBAL_CARRIERS), reset to the first valid carrier
  // for that type. Prevents showing an invalid empty selection.
  useEffect(() => {
    const list = CARRIERS_BY_TYPE[planType] || []
    if (list.length && !list.some(c => c.id === carrier)) {
      setCarrier(list[0].id)
    }
  }, [planType, carrier])

  // Fetch the active plan list for the dropdown. Runs only on carrier/planType
  // change — independent of `planName`/`range`, which only affect the history.
  useEffect(() => {
    if (!carrier) { setActivePlanNames([]); return }
    let cancelled = false
    const fetchByType = {
      domestic: () => api.getPlans({ carrier }),
      abroad:   () => api.getAbroadPlans({ carrier }),
      global:   () => api.getGlobalPlans({ carrier }),
      content:  () => api.getContentPlans({ carrier }),
    }
    const fn = fetchByType[planType]
    if (!fn) { setActivePlanNames([]); return }
    fn()
      .then(rows => {
        if (cancelled) return
        const names = (Array.isArray(rows) ? rows : [])
          .map(r => r.plan_name || r.service)
          .filter(Boolean)
        setActivePlanNames(names)
      })
      .catch(() => { if (!cancelled) setActivePlanNames([]) })
    return () => { cancelled = true }
  }, [carrier, planType])

  useEffect(() => {
    if (!carrier) return
    setAnalysis(null)
    setLoading(true)
    const from = rangeToFrom(range)
    Promise.all([
      api.getHistoryChanges(carrier, planType, from),
      api.getHistoryPriceSeries(carrier, planType, planName === 'all' ? '' : planName, from),
    ])
      .then(([changesRes, seriesRes]) => {
        setChanges(changesRes.changes  || [])
        setSummary(changesRes.summary  || null)
        setSeries(seriesRes.series     || [])
      })
      .catch(() => { setChanges([]); setSummary(null); setSeries([]) })
      .finally(() => setLoading(false))
  }, [carrier, planType, planName, range])

  // Plan names for the drill-down dropdown. Union of currently-active plans
  // (so newly-added carriers show up before any change is detected) and plan
  // names that appear in the changes log (so removed/renamed plans with
  // historical data remain selectable).
  const planOptions = useMemo(() => {
    const fromChanges = changes.map(c => c.plan_name).filter(Boolean)
    return [...new Set([...activePlanNames, ...fromChanges])].sort()
  }, [activePlanNames, changes])

  // Reset planName when options change and current selection is no longer valid
  useEffect(() => {
    if (planName !== 'all' && !planOptions.includes(planName)) {
      setPlanName('all')
    }
  }, [planOptions, planName])

  // Merge all series onto a shared date axis for Recharts
  const chartData = useMemo(() => {
    if (!series.length) return []
    const dateSet = new Set()
    series.forEach(s => s.points.forEach(p => dateSet.add(p.date)))
    return [...dateSet].sort().map(date => {
      const row = { date }
      series.forEach(s => {
        const before = s.points.filter(p => p.date <= date)
        if (before.length) row[s.plan_name] = before[before.length - 1].price
      })
      return row
    })
  }, [series])

  async function handleAnalyze() {
    setAnalyzeLoading(true)
    try {
      const from = rangeToFrom(range)
      const res = await api.analyzeHistory(carrier, planType, from)
      setAnalysis(
        res.analysis ?? tt('אין מספיק נתונים לניתוח עבור הפילטרים הנבחרים.', 'Not enough data to analyze for the selected filters.')
      )
    } catch {
      setAnalysis(tt('שגיאה בניתוח. נסה שוב.', 'Analysis error. Please try again.'))
    } finally {
      setAnalyzeLoading(false)
    }
  }

  function exportToExcel() {
    const rows = changes.map(c => ({
      [tt('תאריך', 'Date')]:  c.changed_at?.slice(0, 10),
      [tt('חבילה', 'Plan')]:  c.plan_name,
      [tt('שינוי', 'Change')]:  c.change_type,
      [tt('לפני', 'Before')]:   c.old_val,
      [tt('אחרי', 'After')]:   c.new_val,
      [tt('הערה', 'Note')]:    c.note || '',
    }))
    const ws = XLSX.utils.json_to_sheet(rows)
    const wb = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(wb, ws, tt('היסטוריה', 'History'))
    XLSX.writeFile(wb, `history-${carrier}-${planType}.xlsx`)
    api.trackActivity('export', null, JSON.stringify({ tab: 'history', carrier, count: changes.length })).catch(() => {})
  }

  const carriers = CARRIERS_BY_TYPE[planType] || DOMESTIC_CARRIERS
  const planSelectOptions = useMemo(
    () => planOptions.map(n => ({ value: n, label: n })),
    [planOptions]
  )

  return (
    <div>
      {/* Filter bar — RTL flow: סוג → מפעיל → חבילה (right to left) */}
      <div className="flex flex-wrap gap-3 items-end mb-4 bg-white border border-moca-border/60 rounded-xl p-3">
        <div className="flex flex-col gap-1">
          <span className="text-[10px] font-semibold uppercase text-moca-muted tracking-wide">{tt('סוג', 'Type')}</span>
          <select
            value={planType}
            onChange={e => setPlanType(e.target.value)}
            className="border border-moca-border rounded-lg px-2 py-1.5 text-sm bg-moca-cream text-moca-text"
          >
            {Object.entries(PLAN_TYPE_LABELS).map(([id, label]) => (
              <option key={id} value={id}>{tt(label.he, label.en)}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <span className="text-[10px] font-semibold uppercase text-moca-muted tracking-wide">{tt('מפעיל', 'Carrier')}</span>
          <select
            value={carrier}
            onChange={e => setCarrier(e.target.value)}
            className="border border-moca-border rounded-lg px-2 py-1.5 text-sm bg-moca-cream text-moca-text"
          >
            {carriers.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
          </select>
        </div>

        <div className="flex flex-col gap-1 min-w-[200px]">
          <span className="text-[10px] font-semibold uppercase text-moca-muted tracking-wide">{tt('חבילה', 'Plan')}</span>
          <SearchableSelect
            value={planName}
            onChange={setPlanName}
            options={planSelectOptions}
            placeholder={tt('כל החבילות', 'All plans')}
            size="md"
          />
        </div>

        <div className="flex gap-1.5 items-center">
          {[['30d', tt('30י׳', '30d')], ['90d', tt('90י׳', '90d')], ['year', tt('שנה', 'Year')], ['all', tt('הכל', 'All')]].map(([val, lbl]) => (
            <button
              key={val}
              onClick={() => setRange(val)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                range === val
                  ? 'bg-moca-text text-white border-moca-text'
                  : 'border-moca-border text-moca-sub hover:border-moca-bolt hover:text-moca-bolt'
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>

        <button
          onClick={handleAnalyze}
          disabled={analyzeLoading || loading || changes.length === 0}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-moca-border text-moca-sub hover:text-moca-text hover:bg-moca-cream transition-all disabled:opacity-40 mr-auto"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
               stroke="currentColor" strokeWidth="2"
               strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="11" width="18" height="10" rx="2"/>
            <circle cx="12" cy="5" r="2"/>
            <path d="M12 7v4"/>
            <line x1="8" y1="16" x2="8" y2="16"/>
            <line x1="16" y1="16" x2="16" y2="16"/>
          </svg>
          {analyzeLoading ? tt('מנתח...', 'Analyzing...') : tt('ניתוח AI', 'AI Analysis')}
        </button>
      </div>

      {loading && (
        <div className="flex justify-center py-10"><Spinner /></div>
      )}

      {!loading && (
        <>
          {/* Summary cards */}
          {summary && (
            <div className="grid grid-cols-4 gap-3 mb-4">
              {[
                { label: tt('כל השינויים', 'All changes'), value: summary.total,        sub: tt('בתקופה הנבחרת', 'In selected period'), cls: '' },
                { label: tt('עליות', 'Increases'),        value: summary.price_up,     sub: tt('מחיר עלה', 'Price rose'),      cls: 'text-red-600' },
                { label: tt('ירידות', 'Decreases'),       value: summary.price_down,   sub: tt('מחיר ירד', 'Price fell'),      cls: 'text-green-600' },
                { label: tt('חדש / הוסר', 'New / Removed'),  value: `${summary.new_plans} / ${summary.removed_plans}`, sub: tt('חבילות', 'Plans'), cls: '' },
              ].map(({ label, value, sub, cls }) => (
                <div key={label} className="bg-white border border-moca-border/60 rounded-xl p-3">
                  <div className="text-[10px] font-semibold uppercase text-moca-muted tracking-wide mb-1">{label}</div>
                  <div className={`text-2xl font-bold ${cls || 'text-moca-text'}`}>{value}</div>
                  <div className="text-[11px] text-moca-muted mt-0.5">{sub}</div>
                </div>
              ))}
            </div>
          )}

          {/* AI Analysis panel */}
          {analysis !== null && (
            <div className="bg-moca-cream border border-moca-border/60 rounded-xl p-4 mb-4 text-right">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2 text-moca-text font-semibold text-sm">
                  <span>{tt('ניתוח AI', 'AI Analysis')}</span>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                       stroke="currentColor" strokeWidth="2"
                       strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 3l1.88 5.76a1 1 0 0 0 .95.69h6.06l-4.9 3.56a1 1 0 0 0-.36 1.12L17.5 20l-4.9-3.56a1 1 0 0 0-1.18 0L6.5 20l1.88-5.87a1 1 0 0 0-.36-1.12L3.11 9.45h6.06a1 1 0 0 0 .95-.69L12 3z"/>
                  </svg>
                </div>
                <button
                  onClick={() => setAnalysis(null)}
                  className="text-moca-muted hover:text-moca-text transition-colors"
                  aria-label={tt('סגור ניתוח', 'Close analysis')}
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                       stroke="currentColor" strokeWidth="2"
                       strokeLinecap="round" strokeLinejoin="round">
                    <line x1="18" y1="6" x2="6" y2="18"/>
                    <line x1="6" y1="6" x2="18" y2="18"/>
                  </svg>
                </button>
              </div>
              <p className="text-moca-text text-sm leading-relaxed">{analysis}</p>
            </div>
          )}

          {/* Price chart — shown only when series data exists */}
          {series.length > 0 && (
            <div className="bg-white border border-moca-border/60 rounded-xl p-4 mb-4">
              <div className="text-sm font-bold text-moca-text mb-0.5">{tt('מגמת מחיר (₪)', 'Price trend (₪)')}</div>
              <div className="text-xs text-moca-muted mb-3">{tt('כל נקודה = שינוי מחיר שזוהה', 'Each point = a detected price change')}</div>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0e8de" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis tickFormatter={v => `₪${v}`} tick={{ fontSize: 10 }} width={45} />
                  <Tooltip content={<PriceTooltip />} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  {series.map((s, i) => (
                    <Line
                      key={s.plan_name}
                      type="stepAfter"
                      dataKey={s.plan_name}
                      stroke={LINE_COLORS[i % LINE_COLORS.length]}
                      strokeWidth={2}
                      dot={{ r: 4 }}
                      activeDot={{ r: 6 }}
                      connectNulls
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Empty state — no changes at all */}
          {changes.length === 0 && (
            <div className="bg-white border border-moca-border/60 rounded-xl p-8 text-center mb-4">
              <div className="text-moca-muted text-sm">{tt('אין נתוני שינויים לתקופה הנבחרת.', 'No change data for the selected period.')}</div>
              <div className="text-moca-muted text-xs mt-1">{tt('הנתונים יצטברו עם הזמן עם כל סריקה.', 'Data accumulates over time with each scrape.')}</div>
            </div>
          )}

          {/* Change log table */}
          {changes.length > 0 && (
            <div className="bg-white border border-moca-border/60 rounded-xl p-4">
              <div className="flex justify-between items-center mb-3">
                <div className="text-sm font-bold text-moca-text">{tt('לוג שינויים', 'Change log')}</div>
                <button
                  onClick={exportToExcel}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium text-moca-sub hover:text-moca-text hover:bg-moca-cream transition-all"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                    <polyline points="7 10 12 15 17 10"/>
                    <line x1="12" y1="15" x2="12" y2="3"/>
                  </svg>
                  Excel
                </button>
              </div>
              <div className="-mx-4 px-4 overflow-x-auto md:mx-0 md:px-0">
                <table className="w-full text-sm min-w-[520px] md:min-w-0">
                  <thead>
                    <tr className="border-b-2 border-moca-border">
                      {[['תאריך','Date'],['חבילה','Plan'],['שינוי','Change'],['לפני','Before'],['אחרי','After'],['דלתא','Delta']].map(([he, en]) => (
                        <th key={he} className="text-right pb-2 px-2 text-[11px] font-semibold uppercase text-moca-muted tracking-wide whitespace-nowrap">{tt(he, en)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {changes.map((c, i) => (
                      <tr key={i} className="border-b border-moca-bg hover:bg-moca-bg/50">
                        <td className="py-2 px-2 text-xs text-moca-muted whitespace-nowrap">{c.changed_at?.slice(0, 10)}</td>
                        <td className="py-2 px-2 font-medium leading-snug min-w-[10rem] md:min-w-[12rem]">
                          {c.plan_name}
                          {/* Classification note from the scrape (rename, promo next to
                              a live plan, a price that returned) - data, shown as-is */}
                          {c.note && (
                            <div className="mt-0.5 text-[11px] font-normal leading-snug text-moca-muted">{c.note}</div>
                          )}
                        </td>
                        <td className="py-2 px-2 whitespace-nowrap"><Badge change={c} /></td>
                        <td className="py-2 px-2 text-xs line-through text-moca-muted"><ValCell v={c.old_val} /></td>
                        <td className="py-2 px-2 font-semibold"><ValCell v={c.new_val} /></td>
                        <td className="py-2 px-2 whitespace-nowrap"><Delta change={c} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
