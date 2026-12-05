import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { PageHeader } from '../components/moca'
import { useLang } from '../hooks/useLanguage'
import { carrierLabel } from '../data/carrierLabels'

/* ────────────────────────────────────────────────────────────────────────
   Bill statistics (route: /admin/bill-stats, super-admin only). Aggregates
   of the bills read or typed on /mobile-deals "ניתוח חשבון": what a household
   and a line pay, what the plans hold, who could save and where they would
   go. Anonymous by construction (bill_stats.py): no name, number, IP, session
   or time of day - only the date. Data: GET /api/mobile/bill-stats.
   ──────────────────────────────────────────────────────────────────────── */

const BAR = '#5c3317'   // single series -> one hue (the brand bolt)

const nf = (n, d = 0) => (n == null ? '–' : Number(n).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d }))
const ils = (n, d = 1) => (n == null ? '–' : `₪${nf(n, d)}`)
const pct = (n) => (n == null ? '–' : `${Math.round(n * 100)}%`)
const gb = (n) => (n == null ? '–' : `${nf(n, n < 10 ? 1 : 0)}GB`)

function StatCard({ label, value, hint }) {
  return (
    <div className="bg-moca-cream rounded-xl p-4">
      <div className="text-xs text-[#8b6b52] font-medium mb-1">{label}</div>
      <div className="text-2xl font-bold text-moca-bolt" dir="ltr" style={{ textAlign: 'right' }}>{value}</div>
      {hint && <div className="text-[11px] text-[#7d5f40] mt-0.5">{hint}</div>}
    </div>
  )
}

function Card({ title, children, note }) {
  return (
    <section className="bg-white rounded-xl border border-[#e0cdb5] p-4">
      <h3 className="text-sm font-bold text-moca-bolt mb-3">{title}</h3>
      {children}
      {note && <p className="text-[11px] text-[#7d5f40] mt-3 leading-relaxed">{note}</p>}
    </section>
  )
}

// Horizontal single-hue bars: label | bar | count. Thin, 4px rounded data end,
// anchored at the start edge; the number is text ink, never the bar color.
function Bars({ rows, unit }) {
  const max = Math.max(1, ...rows.map((r) => r.value))
  if (!rows.some((r) => r.value)) return <p className="text-xs text-[#7d5f40]">–</p>
  return (
    <div className="space-y-1.5">
      {rows.map((r) => (
        <div key={r.key} className="grid items-center gap-2" style={{ gridTemplateColumns: 'minmax(4rem, 38%) minmax(0,1fr) 2.25rem' }}
          title={`${r.label}: ${nf(r.value)} ${unit}`}>
          {/* dir=auto: "500+GB" / "₪100+" read left to right, Hebrew labels right to left */}
          <span className="text-xs text-[#3b1f0d] truncate" dir="auto" style={{ textAlign: 'right' }}>{r.label}</span>
          <span className="block h-3 relative">
            <span className="absolute inset-y-0 right-0 rounded-l-[4px]"
              style={{ width: `${(r.value / max) * 100}%`, minWidth: r.value ? 3 : 0, background: BAR }} />
          </span>
          <span className="text-xs text-[#3b1f0d] tabular-nums" dir="ltr" style={{ textAlign: 'left' }}>{nf(r.value)}</span>
        </div>
      ))}
    </div>
  )
}

function Facts({ rows }) {
  return (
    <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1.5 text-sm">
      {rows.map(([k, v]) => (
        <div key={k} className="flex items-baseline justify-between gap-3 border-b border-[#f5ede0] py-1">
          <dt className="text-[#7d5f40] text-xs">{k}</dt>
          <dd className="font-semibold text-[#3b1f0d] tabular-nums" dir="ltr">{v}</dd>
        </div>
      ))}
    </dl>
  )
}

function Chip({ on, onClick, children }) {
  return (
    <button onClick={onClick} aria-pressed={on}
      className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors
        ${on ? 'bg-moca-bolt text-white border-moca-bolt' : 'bg-white text-moca-bolt border-[#d4bfa8] hover:bg-moca-cream'}`}>
      {children}
    </button>
  )
}

export default function BillStatsPage() {
  const { tt } = useLang()
  const [days, setDays] = useState(90)
  const [source, setSource] = useState('all')
  const [test, setTest] = useState(false)
  // The answer is kept with the filters it was fetched for, so a filter change
  // shows "loading" until its own answer arrives (no reset inside the effect).
  const [res, setRes] = useState({ key: null, data: null, error: null })
  const [exportError, setExportError] = useState(null)
  const [exporting, setExporting] = useState(false)

  const params = { days, source, test: test ? 1 : 0 }
  const key = `${days}|${source}|${test}`
  const data = res.key === key ? res.data : null
  const error = exportError || (res.key === key ? res.error : null)

  useEffect(() => {
    let alive = true
    api.getBillStats({ days, source, test: test ? 1 : 0 })
      .then((d) => { if (alive) setRes({ key, data: d, error: null }) })
      .catch((e) => { if (alive) setRes({ key, data: null, error: e.message || 'error' }) })
    return () => { alive = false }
  }, [days, source, test, key])

  const carrierName = (id) => {
    if (id === 'other') return tt('ספק אחר', 'Other carrier')
    if (id === 'unknown' || !id) return tt('לא זוהה', 'Not identified')
    return carrierLabel(id)
  }

  const exportCsv = async () => {
    setExporting(true)
    setExportError(null)
    try {
      const d = await api.getBillStats({ ...params, rows: 1 })
      const billCols = ['day', 'source', 'corrected', 'carrier', 'billing_period', 'lines', 'total_amount',
        'plans_monthly', 'addons_monthly', 'devices_monthly', 'roaming_amount', 'current_annual',
        'best_annual', 'saving_annual', 'verdict', 'best_single_carrier', 'best_single_saving', 'confidence', 'lang']
      const lineCols = ['idx', 'line_type', 'plan_name', 'monthly_price', 'list_price', 'discount_end',
        'data_allowance_gb', 'data_unlimited', 'data_used_gb', 'minutes_used', 'is_5g', 'addons_count',
        'addons_monthly', 'addon_names', 'device_installment', 'device_installments_left', 'roaming_charges',
        'need_gb', 'verdict', 'rec_carrier', 'rec_plan', 'rec_reason', 'rec_annual', 'current_annual', 'saving_annual']
      const byId = Object.fromEntries((d.bills || []).map((b) => [b.id, b]))
      const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
      const out = [['bill', ...billCols, ...lineCols.map((c) => `line_${c}`)].join(',')]
      // bill numbers are re-counted 1..n so the export carries no database id
      const seq = new Map((d.bills || []).map((b, i) => [b.id, i + 1]))
      for (const ln of d.lines || []) {
        const b = byId[ln.bill_id] || {}
        out.push([seq.get(ln.bill_id), ...billCols.map((c) => b[c]), ...lineCols.map((c) => ln[c])].map(esc).join(','))
      }
      const blob = new Blob(['﻿' + out.join('\n')], { type: 'text/csv;charset=utf-8' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `moca-bill-stats-${new Date().toISOString().slice(0, 10)}.csv`
      a.click()
      URL.revokeObjectURL(a.href)
    } catch (e) {
      setExportError(e.message || 'error')
    } finally {
      setExporting(false)
    }
  }

  const s = data?.summary
  const c = s?.counts || {}
  const h = s?.household || {}
  const l = s?.line || {}
  const sv = s?.savings || {}
  const verdicts = sv.verdicts || {}
  const VERDICT = {
    switch: tt('כדאי לעבור ספק', 'Switch carrier'),
    change_plan: tt('להחליף מסלול באותו ספק', 'Change plan, same carrier'),
    stay: tt('להישאר', 'Stay'),
    unknown: tt('לא חושב', 'Not computed'),
  }
  const BUCKET = { '<30': tt('עד ₪30', 'Under ₪30'), '<50': tt('עד 50GB', 'Under 50GB'), unlimited: tt('ללא הגבלה', 'Unlimited') }
  const bucketLabel = (label, kind) => BUCKET[label] || (kind === 'price' ? `₪${label}` : `${label}GB`)

  return (
    <div className="max-w-6xl mx-auto px-4 py-6">
      <PageHeader kicker="B2C · Mobile" title={tt('סטטיסטיקת חשבונות', 'Bill statistics')}
        subtitle={tt('כמה משלמים, מה יש במסלולים ומי יכול לחסוך, מכל החשבונות שנותחו בדף השוואת המסלולים. נתונים אנונימיים בלבד.',
          'What people pay, what their plans hold and who could save, across every bill checked on the plan-comparison page. Anonymous data only.')} />

      <div className="flex flex-wrap items-center gap-2 my-4" role="group" aria-label={tt('סינון', 'Filters')}>
        {[[30, tt('30 יום', '30 days')], [90, tt('90 יום', '90 days')], [365, tt('שנה', 'Year')], [0, tt('הכול', 'All')]].map(([v, label]) => (
          <Chip key={v} on={days === v} onClick={() => setDays(v)}>{label}</Chip>
        ))}
        <span className="w-px h-5 bg-[#e0cdb5] mx-1" aria-hidden="true" />
        {[['all', tt('סריקה + ידני', 'Scan + typed')], ['scan', tt('סריקה', 'Scanned')], ['manual', tt('הזנה ידנית', 'Typed')]].map(([v, label]) => (
          <Chip key={v} on={source === v} onClick={() => setSource(v)}>{label}</Chip>
        ))}
        <span className="w-px h-5 bg-[#e0cdb5] mx-1" aria-hidden="true" />
        <Chip on={test} onClick={() => setTest((t) => !t)}>{tt('כולל בדיקות שלי', 'Include my tests')}</Chip>
        <button onClick={exportCsv} disabled={!c.bills || exporting}
          className="mr-auto px-4 py-1.5 rounded-full text-xs font-bold bg-moca-bolt text-white disabled:opacity-50">
          {exporting ? tt('מכין…', 'Preparing…') : tt('יצוא CSV', 'Export CSV')}
        </button>
      </div>

      {error && <div className="text-sm text-red-700 bg-red-50 rounded-lg p-3 my-4">{error}</div>}

      {!data && !error && <p className="text-sm text-[#7d5f40] p-6 text-center" role="status">{tt('טוען…', 'Loading…')}</p>}

      {s && c.bills === 0 && (
        <div className="bg-white rounded-xl border border-[#e0cdb5] p-8 text-center text-sm text-[#7d5f40]" role="status">
          {tt('עוד לא נותחו חשבונות בטווח הזה. כל חשבון שייסרק או יוזן בלשונית "ניתוח חשבון" יופיע כאן.',
            'No bills checked in this range yet. Every bill scanned or typed in the "Bill check" tab will show up here.')}
        </div>
      )}

      {s && c.bills > 0 && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatCard label={tt('חשבונות שנותחו', 'Bills checked')} value={nf(c.bills)}
              hint={tt(`${nf(c.scan)} סריקות · ${nf(c.manual)} ידני · ${nf(c.corrected)} תוקנו`,
                `${nf(c.scan)} scanned · ${nf(c.manual)} typed · ${nf(c.corrected)} corrected`)} />
            <StatCard label={tt('חשבון חודשי ממוצע', 'Average monthly bill')} value={ils(h.avg_total)}
              hint={tt(`חציון ${ils(h.median_total)} · סך החשבון כפי שנקרא`, `Median ${ils(h.median_total)} · bill total as read`)} />
            <StatCard label={tt('מחיר מסלול ממוצע לקו', 'Average plan price per line')} value={ils(l.avg_price)}
              hint={tt(`חציון ${ils(l.median_price)} · חצי מהקווים בין ${ils(l.p25_price, 0)} ל-${ils(l.p75_price, 0)}`,
                `Median ${ils(l.median_price)} · half the lines between ${ils(l.p25_price, 0)} and ${ils(l.p75_price, 0)}`)} />
            <StatCard label={tt('קווים בחשבון', 'Lines per bill')} value={nf(h.avg_lines, 1)}
              hint={tt(`${nf(c.lines)} קווים · ${pct(h.multi_line_share)} עם 2 קווים ומעלה`,
                `${nf(c.lines)} lines · ${pct(h.multi_line_share)} with 2+ lines`)} />
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatCard label={tt('סכום המסלולים למשק בית', 'Plans total per household')} value={ils(h.avg_plans_monthly)}
              hint={tt(`חציון ${ils(h.median_plans_monthly)} · בלי מכשיר, חו"ל ותוספות`, `Median ${ils(h.median_plans_monthly)} · no device, roaming or add-ons`)} />
            <StatCard label={tt('יכולים לחסוך', 'Could save')} value={pct(sv.save_share)}
              hint={tt('מהחשבונות עם מחיר מלא', 'of bills with full prices')} />
            <StatCard label={tt('חיסכון שנתי ממוצע', 'Average yearly saving')} value={ils(sv.avg_saving, 0)}
              hint={tt(`חציון ${ils(sv.median_saving, 0)} · למי שיכול לחסוך`, `Median ${ils(sv.median_saving, 0)} · among those who can save`)} />
            <StatCard label={tt('סך החיסכון האפשרי', 'Total possible saving')} value={ils(sv.total_saving, 0)}
              hint={tt('בשנה, לכל החשבונות בטווח', 'per year, all bills in range')} />
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <Card title={tt('מחיר מסלול לקו', 'Plan price per line')}>
              <Bars unit={tt('קווים', 'lines')} rows={(s.price_buckets || []).map((b) => ({ key: b.label, label: bucketLabel(b.label, 'price'), value: b.lines }))} />
            </Card>
            <Card title={tt('נפח גלישה במסלול', 'Data allowance')}
              note={tt('בלי קווים כשרים.', 'Kosher lines left out.')}>
              <Bars unit={tt('קווים', 'lines')} rows={(s.allowance_buckets || []).map((b) => ({ key: b.label, label: bucketLabel(b.label, 'gb'), value: b.lines }))} />
            </Card>
          </div>

          <Card title={tt('מה יש בחשבונות', 'What the bills hold')}
            note={tt('ניצול = שימוש בפועל חלקי הנפח, לקווים עם נפח מוגבל ששימושם מופיע בחשבון.',
              'Utilization = data used divided by allowance, for capped lines whose usage is on the bill.')}>
            <Facts rows={[
              [tt('מסלולים ללא הגבלת גלישה', 'Unlimited-data plans'), pct(l.unlimited_share)],
              [tt('נפח חציוני (מסלול מוגבל)', 'Median allowance (capped)'), gb(l.median_allowance)],
              [tt('שימוש חודשי חציוני', 'Median monthly usage'), gb(l.median_used)],
              [tt('ניצול נפח חציוני', 'Median utilization'), pct(l.median_utilization)],
              [tt('מסלולי 5G', '5G plans'), pct(l.five_g_share)],
              [tt('קווים כשרים', 'Kosher lines'), pct(l.kosher_share)],
              [tt('גלישה בלבד', 'Data-only lines'), pct(l.data_only_share)],
              [tt('עם הנחה זמנית', 'With a temporary discount'), `${pct(l.discount_share)} · ${ils(l.avg_discount)}`],
              [tt('ההנחה נגמרת תוך שנה', 'Discount ends within a year'), pct(l.discount_ending_share)],
              [tt('תשלומי מכשיר', 'Device installments'), `${pct(l.device_share)} · ${ils(l.avg_device)}`],
              [tt('שירותים בתוספת תשלום', 'Paid add-ons'), `${pct(l.addons_share)} · ${ils(l.avg_addons)}`],
              [tt('חיובי חו"ל בחודש החשבון', 'Roaming charges that month'), `${pct(l.roaming_share)} · ${ils(l.avg_roaming)}`],
            ]} />
          </Card>

          <Card title={tt('לפי הספק שהנפיק את החשבון', 'By issuing carrier')}
            note={tt(`ספק עם פחות מ-${s.min_group} חשבונות מוצג במספרים בלבד, בלי ממוצעים.`,
              `A carrier with fewer than ${s.min_group} bills shows counts only, no averages.`)}>
            <div className="overflow-x-auto">
              <table className="w-full text-sm min-w-[680px]">
                <thead>
                  <tr className="text-[#7d5f40] text-right text-xs border-b border-[#f5ede0]">
                    {[tt('ספק', 'Carrier'), tt('חשבונות', 'Bills'), tt('קווים', 'Lines'), tt('מסלול ממוצע', 'Avg plan'),
                      tt('חציון', 'Median'), tt('חשבון ממוצע', 'Avg bill'), tt('נפח חציוני', 'Median GB'),
                      tt('ללא הגבלה', 'Unlimited'), '5G', tt('כדאי לעבור', 'Should switch'), tt('חיסכון שנתי ממוצע', 'Avg yearly saving')]
                      .map((x) => <th key={x} className="font-medium px-2 py-2 whitespace-nowrap">{x}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {(s.by_carrier || []).map((r) => (
                    <tr key={r.carrier} className="border-b border-[#faf5ee]">
                      <td className="px-2 py-1.5 font-medium whitespace-nowrap">{carrierName(r.carrier)}</td>
                      <td className="px-2 py-1.5 tabular-nums">{nf(r.bills)}</td>
                      <td className="px-2 py-1.5 tabular-nums">{nf(r.lines)}</td>
                      {r.suppressed ? (
                        <td colSpan={8} className="px-2 py-1.5 text-xs text-[#7d5f40]">{tt('מעט מדי חשבונות לממוצע', 'Too few bills for averages')}</td>
                      ) : (
                        <>
                          <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(r.avg_price)}</td>
                          <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(r.median_price)}</td>
                          <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(r.avg_total)}</td>
                          <td className="px-2 py-1.5 tabular-nums" dir="ltr">{gb(r.median_allowance)}</td>
                          <td className="px-2 py-1.5 tabular-nums">{pct(r.unlimited_share)}</td>
                          <td className="px-2 py-1.5 tabular-nums">{pct(r.five_g_share)}</td>
                          <td className="px-2 py-1.5 tabular-nums">{pct(r.switch_share)}</td>
                          <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(r.avg_saving, 0)}</td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <div className="grid md:grid-cols-3 gap-4">
            <Card title={tt('ההמלצה למשק הבית', 'Household verdict')}>
              <Bars unit={tt('חשבונות', 'bills')} rows={['switch', 'change_plan', 'stay', 'unknown']
                .filter((k) => verdicts[k] || k !== 'unknown')
                .map((k) => ({ key: k, label: VERDICT[k], value: verdicts[k] || 0 }))} />
            </Card>
            <Card title={tt('לאן מומלץ לעבור', 'Recommended destination')}
              note={tt('קווים שההמלצה שלהם היא מעבר ספק.', 'Lines whose recommendation is a carrier switch.')}>
              <Bars unit={tt('קווים', 'lines')} rows={(s.recommended_to || []).slice(0, 10).map((r) => ({ key: r.carrier, label: carrierName(r.carrier), value: r.lines }))} />
            </Card>
            <Card title={tt('מעברים מומלצים: מאיפה לאן', 'Recommended moves: from, to')}>
              {(s.flows || []).length ? (
                <ul className="space-y-1 text-xs">
                  {s.flows.slice(0, 10).map((f) => (
                    <li key={`${f.from}-${f.to}`} className="flex justify-between gap-2 border-b border-[#faf5ee] py-1">
                      <span>{carrierName(f.from)} ← {carrierName(f.to)}</span>
                      <span className="tabular-nums font-semibold">{nf(f.lines)}</span>
                    </li>
                  ))}
                </ul>
              ) : <p className="text-xs text-[#7d5f40]">–</p>}
            </Card>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <Card title={tt('שירותים בתוספת תשלום', 'Paid add-ons')}>
              <Bars unit={tt('קווים', 'lines')} rows={(s.addons_top || []).map((a) => ({ key: a.name, label: a.name, value: a.lines }))} />
            </Card>
            <Card title={tt('לפי שבוע', 'By week')}>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-[#7d5f40] text-right text-xs border-b border-[#f5ede0]">
                      {[tt('שבוע מ-', 'Week of'), tt('חשבונות', 'Bills'), tt('מסלול ממוצע', 'Avg plan'), tt('חשבון ממוצע', 'Avg bill')]
                        .map((x) => <th key={x} className="font-medium px-2 py-2">{x}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {(s.weekly || []).slice(-12).reverse().map((w) => (
                      <tr key={w.week} className="border-b border-[#faf5ee]">
                        <td className="px-2 py-1.5 tabular-nums" dir="ltr" style={{ textAlign: 'right' }}>{w.week.split('-').reverse().join('/')}</td>
                        <td className="px-2 py-1.5 tabular-nums">{nf(w.bills)}</td>
                        <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(w.avg_line_price)}</td>
                        <td className="px-2 py-1.5 tabular-nums" dir="ltr">{ils(w.avg_total)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        </div>
      )}

      <p className="text-[11px] text-[#7d5f40] mt-4 leading-relaxed">
        {tt('הנתונים אנונימיים: נשמרים רק פרטי התוכנית מהחשבון והתאריך. אין שם, מספר טלפון, ת"ז, כתובת IP, מזהה דפדפן או שעה, ואין דרך לקשר חשבון לאדם (מדיניות פרטיות, סעיף 5א). בדיקות מהמחשב הזה או מהרשת הביתית מסומנות ולא נספרות, אלא אם בוחרים "כולל בדיקות שלי".',
          'The data is anonymous: only the plan details from the bill and the date are kept. No name, phone number, ID, IP address, browser id or time of day, and no way to tie a bill to a person (privacy policy, section 5a). Tests from this computer or the home network are flagged and left out unless "Include my tests" is on.')}
      </p>
    </div>
  )
}
