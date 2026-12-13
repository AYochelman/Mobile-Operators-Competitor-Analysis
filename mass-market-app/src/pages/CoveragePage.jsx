import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useLang } from '../hooks/useLanguage'
import { api } from '../lib/api'
import { CarrierChip, PageHeader } from '../components/moca'
import { getCarrierName } from '../components/moca/carrierMeta'
import Spinner from '../components/ui/Spinner'

/**
 * /coverage - coverage check by address ("בדיקת כיסוי לפי כתובת").
 *
 * Type an address (or use the device location) and see, per network and per
 * retail carrier, whether active cellular sites are within reach and which
 * generation (5G / 4G / 3G / 2G) they carry. Backend: GET /api/coverage/check
 * (coverage.py). It is an ESTIMATE from site locations in the government
 * registry and a modelled reach per site type, not measured reception - the
 * page says so next to every result.
 */

const TECHS = ['5G', '4G', '3G', '2G']
const NETWORKS = ['partner', 'cellcom', 'pelephone', 'hotmobile']

const STATUS = {
  covered:     { he: 'יש כיסוי',            en: 'Covered',            tone: 'win' },
  fringe:      { he: 'כיסוי בשוליים',        en: 'Edge of coverage',   tone: 'warn' },
  likely_none: { he: 'כנראה אין כיסוי',      en: 'Likely no coverage', tone: 'loss' },
  no_data:     { he: 'אין מספיק נתונים',     en: 'Not enough data',    tone: 'muted' },
  host_unknown:{ he: 'הרשת המארחת לא ידועה', en: 'Host network unknown', tone: 'muted' },
}

const STATUS_RANK = { covered: 0, fringe: 1, likely_none: 2, no_data: 3, host_unknown: 4 }

/** '2026-12-04T14:09:54+00:00' or '2026-12-04' -> '04.12.2026' */
function fmtDate(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '')
  return m ? `${m[3]}.${m[2]}.${m[1]}` : null
}

const LEVEL = {
  strong:   { he: 'חזק',        en: 'Strong',    tone: 'win' },
  ok:       { he: 'סביר',       en: 'OK',        tone: 'win' },
  fringe:   { he: 'בשוליים',    en: 'Edge',      tone: 'warn' },
  not_seen: { he: 'לא נמצא אתר', en: 'No site found', tone: 'muted' },
}

const ERRORS = {
  'address not found in Israel': ['הכתובת לא נמצאה בישראל. נסו לכתוב רחוב, מספר ועיר.', 'Address not found in Israel. Try street, number and city.'],
  'geocoder unavailable':        ['שירות איתור הכתובות לא זמין כרגע. נסו שוב בעוד דקה.', 'The address lookup service is unavailable. Try again in a minute.'],
  'no tower data ingested yet':  ['נתוני האתרים עוד לא נטענו לשרת.', 'Site data has not been loaded on the server yet.'],
  'point outside Israel':        ['המיקום מחוץ לישראל.', 'The location is outside Israel.'],
}

const EXAMPLES = ['דיזנגוף 50, תל אביב', 'מצפה רמון', 'קריית שמונה', 'שדרות התמרים, אילת']

function Num({ children }) {
  return <span className="tnum" style={{ direction: 'ltr', unicodeBidi: 'isolate', display: 'inline-block' }}>{children}</span>
}

function dist(m, tt) {
  if (m == null) return null
  if (m < 1000) return tt(`${Math.round(m / 10) * 10} מ׳`, `${Math.round(m / 10) * 10} m`)
  return tt(`${(m / 1000).toFixed(1)} ק״מ`, `${(m / 1000).toFixed(1)} km`)
}

function Pill({ tone, children }) {
  return <span className={`cov-pill ${tone}`}>{children}</span>
}

function networkLabel(id, tt) {
  return tt(`רשת ${getCarrierName(id)}`, `${getCarrierName(id)} network`)
}

/** "4G (strong)" / "at least 2G" - never claims a generation that was not seen. */
function bestText(best, tt) {
  if (!best?.tech) return tt('לא נמצא אתר בטווח', 'No site in reach')
  const lvl = LEVEL[best.level]
  const label = lvl ? ` (${tt(lvl.he, lvl.en)})` : ''
  return `${best.tech}${label}`
}

function NetworkCard({ id, net, tt, sharedNote }) {
  const st = STATUS[net.status] || STATUS.no_data
  return (
    <section className="cov-card">
      <header className="cov-net-head">
        <CarrierChip id={id} size={28} />
        <div style={{ minWidth: 0, flex: 1 }}>
          <h3 className="cov-net-name">{networkLabel(id, tt)}</h3>
          {sharedNote && <div className="cov-sub">{sharedNote}</div>}
        </div>
        <Pill tone={st.tone}>{tt(st.he, st.en)}</Pill>
      </header>
      <ul className="cov-techs">
        {TECHS.map((t) => {
          const row = net.by_tech?.[t] || {}
          const lvl = LEVEL[row.level] || LEVEL.not_seen
          return (
            <li key={t} className={`cov-tech ${row.level || 'not_seen'}`}>
              <b className="cov-tech-name"><Num>{t}</Num></b>
              <Pill tone={lvl.tone}>{tt(lvl.he, lvl.en)}</Pill>
              <span className="cov-sub cov-tech-meta">
                {row.nearest_m != null
                  ? tt(`אתר קרוב: ${dist(row.nearest_m, tt)}`, `Nearest site: ${dist(row.nearest_m, tt)}`)
                  : ''}
                {row.sites_in_reach === 1 ? tt(' · אתר אחד בטווח', ' · 1 site in reach') : ''}
                {row.sites_in_reach > 1 ? tt(` · ${row.sites_in_reach} אתרים בטווח`, ` · ${row.sites_in_reach} sites in reach`) : ''}
              </span>
            </li>
          )
        })}
      </ul>
      {net.indoor_sites_nearby > 0 && (
        <p className="cov-sub" style={{ margin: '8px 0 0' }}>
          {tt(
            net.indoor_sites_nearby === 1
              ? 'ועוד אתר פנימי אחד בקרבת מקום (קניון, משרדים), שלא נספר ככיסוי ברחוב.'
              : `ועוד ${net.indoor_sites_nearby} אתרים פנימיים בקרבת מקום (קניון, משרדים), שלא נספרים ככיסוי ברחוב.`,
            `Plus ${net.indoor_sites_nearby} indoor site${net.indoor_sites_nearby === 1 ? '' : 's'} nearby (malls, offices), not counted as street coverage.`,
          )}
        </p>
      )}
    </section>
  )
}

export default function CoveragePage() {
  const { lang, tt } = useLang()
  const [params, setParams] = useSearchParams()
  const [address, setAddress] = useState(params.get('q') || '')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(params.get('q')))

  // State is only set in the promise callbacks, so the deep-link effect below
  // can call it without a synchronous setState.
  const fetchCheck = useCallback((query) => api.checkCoverage(query)
    .then((res) => { setResult(res); setError(null) })
    .catch((e) => {
      const known = ERRORS[e.message]
      setError(known ? tt(...known) : tt('הבדיקה נכשלה. נסו שוב.', 'The check failed. Try again.'))
      setResult(null)
    })
    .finally(() => setLoading(false)), [tt])

  const run = (query) => {
    setLoading(true)
    setError(null)
    fetchCheck(query)
  }

  // Deep link: /coverage?q=<address> runs the check on load.
  useEffect(() => {
    const q = params.get('q')
    if (q) fetchCheck({ address: q })
    // only on first mount - later searches update the URL themselves
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const submit = (e) => {
    e?.preventDefault()
    const q = address.trim()
    if (!q) return
    setParams({ q }, { replace: true })
    run({ address: q })
  }

  const locateMe = () => {
    if (!navigator.geolocation) { setError(tt('הדפדפן לא תומך באיתור מיקום.', 'This browser cannot share a location.')); return }
    setLoading(true)
    setError(null)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setAddress('')
        setParams({}, { replace: true })
        run({ lat: pos.coords.latitude.toFixed(5), lon: pos.coords.longitude.toFixed(5) })
      },
      () => { setLoading(false); setError(tt('לא התקבלה הרשאה למיקום.', 'Location permission was not granted.')) },
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  // Best answer first; carriers whose host network is unconfirmed go last.
  const carriers = result
    ? Object.entries(result.carriers || {}).sort((a, b) => (STATUS_RANK[a[1].status] ?? 9) - (STATUS_RANK[b[1].status] ?? 9))
    : []
  const updated = fmtDate(result?.data_updated)
  const isGov = result?.source === 'gov'

  return (
    <>
      <PageHeader
        kicker={tt('כלים', 'Tools')}
        title={tt('בדיקת כיסוי לפי כתובת', 'Coverage check by address')}
        subtitle={tt(
          'הקלידו כתובת וראו אילו רשתות מגיעות אליה ובאיזה דור. הערכה לפי מיקום האתרים הפעילים במאגר הממשלתי.',
          'Type an address and see which networks reach it and on which generation. An estimate from the active sites in the government registry.',
        )}
      />
      <div dir={lang === 'he' ? 'rtl' : 'ltr'} className="max-w-6xl mx-auto px-4 py-4 pb-20 md:pb-8">
        <section className="cov-card">
          <form onSubmit={submit} className="cov-form" role="search">
            <label htmlFor="cov-address" className="cov-label">{tt('כתובת', 'Address')}</label>
            <div className="cov-row">
              <input
                id="cov-address"
                className="cov-input"
                type="search"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder={tt('רחוב, מספר, עיר', 'Street, number, city')}
                maxLength={200}
                autoComplete="street-address"
              />
              <button type="submit" className="cov-btn" disabled={loading || !address.trim()}>{tt('בדיקה', 'Check')}</button>
              <button type="button" className="cov-btn ghost" onClick={locateMe} disabled={loading}>{tt('המיקום שלי', 'My location')}</button>
            </div>
          </form>
          <div className="cov-examples">
            <span className="cov-sub">{tt('לדוגמה:', 'For example:')}</span>
            {EXAMPLES.map((ex) => (
              <button key={ex} type="button" className="cov-link" disabled={loading}
                onClick={() => { setAddress(ex); setParams({ q: ex }, { replace: true }); run({ address: ex }) }}>{ex}</button>
            ))}
          </div>
        </section>

        <div aria-live="polite">
          {loading && <div style={{ padding: '50px 0', textAlign: 'center' }} role="status"><Spinner /></div>}
          {!loading && error && <section className="cov-card cov-error" role="alert">{error}</section>}
        </div>

        {!loading && result && (
          <>
            <section className="cov-card">
              <div className="cov-where">
                <div style={{ minWidth: 0 }}>
                  <div className="cov-sub">{tt('נבדק עבור', 'Checked for')}</div>
                  <div className="cov-where-name">
                    {result.address || <Num>{`${result.lat.toFixed(5)}, ${result.lon.toFixed(5)}`}</Num>}
                  </div>
                </div>
                <a className="cov-link" target="_blank" rel="noopener noreferrer"
                  href={`https://www.openstreetmap.org/?mlat=${result.lat}&mlon=${result.lon}#map=15/${result.lat}/${result.lon}`}>
                  {tt('הצגה במפה', 'Show on map')}
                </a>
              </div>

              <h2 className="cov-h2">{tt('לפי חברה', 'By carrier')}</h2>
              <ul className="cov-carriers">
                {carriers.map(([id, c]) => {
                  const st = STATUS[c.status] || STATUS.no_data
                  return (
                    <li key={id} className="cov-carrier">
                      <CarrierChip id={id} size={24} />
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div className="cov-carrier-name">{getCarrierName(id)}</div>
                        <div className="cov-sub">
                          {c.host_choice
                            ? tt(`על רשת ${c.host_networks.map(getCarrierName).join(' או ')}, לבחירה בהצטרפות`,
                              `On the ${c.host_networks.map(getCarrierName).join(' or ')} network, chosen at sign-up`)
                            : c.host_network
                            ? (c.host_network === id
                              ? tt('רשת עצמאית', 'Own network')
                              : tt(`על ${networkLabel(c.host_network, tt)}`, `On the ${networkLabel(c.host_network, tt)}`))
                            : tt('לא אומת על איזו רשת היא פועלת', 'Which network it runs on is not confirmed')}
                        </div>
                        {c.host_choice && c.per_host && (
                          <div className="cov-sub">
                            {c.host_networks.map((h) => {
                              const hs = STATUS[c.per_host[h]?.status] || STATUS.no_data
                              return `${getCarrierName(h)}: ${tt(hs.he, hs.en)}`
                            }).join(' · ')}
                          </div>
                        )}
                      </div>
                      <div className="cov-carrier-end">
                        <Pill tone={st.tone}>{tt(st.he, st.en)}</Pill>
                        {c.best?.tech && <span className="cov-best"><Num>{bestText(c.best, tt)}</Num></span>}
                      </div>
                    </li>
                  )
                })}
              </ul>
            </section>

            <h2 className="cov-h2" style={{ margin: '18px 4px 10px' }}>{tt('לפי רשת ודור', 'By network and generation')}</h2>
            <div className="cov-grid">
              {NETWORKS.filter((n) => result.networks?.[n]).map((n) => (
                <NetworkCard key={n} id={n} net={result.networks[n]} tt={tt}
                  sharedNote={isGov && (n === 'partner' || n === 'hotmobile')
                    ? tt('פרטנר והוט מובייל חולקות רשת אחת (PHI), ולכן התוצאה זהה', 'Partner and HOT Mobile share one network (PHI), so the result is the same')
                    : null} />
              ))}
            </div>

            <p className="cov-foot">
              {tt(
                'זו הערכה, לא מדידת קליטה. היא מחושבת ממרחק האתרים הפעילים ומטווח משוער לכל סוג אתר (תורן קרקעי, תורן על גג, אתר זעיר ברחוב). מבנים, טופוגרפיה ועומס ברשת לא נלקחים בחשבון, ואתרים פטורים מהיתר לא מופיעים במאגר. בתוך בניינים הקליטה בדרך כלל חלשה יותר.',
                'This is an estimate, not a reception measurement. It is computed from the distance to active sites and an assumed reach per site type (ground mast, rooftop mast, small street cell). Buildings, terrain and network load are not taken into account, and permit-exempt sites are not in the registry. Indoors, reception is usually weaker.',
              )}
              {updated ? ' ' + tt(`הנתונים עודכנו ב-${updated}.`, `Data updated ${updated}.`) : ''}
              {' '}{tt('מקור:', 'Source:')} {isGov
                ? tt('המשרד להגנת הסביבה, מאגר אתרי שידור סלולריים פעילים (data.gov.il)', 'Ministry of Environmental Protection, active cellular sites (data.gov.il)')
                : result.attribution}
              {result.address ? ' · ' + tt('איתור כתובת: OpenStreetMap', 'Geocoding: OpenStreetMap') : ''}
            </p>
          </>
        )}
      </div>

      <style>{`
        .cov-card { background: #fff; border: 1px solid var(--color-moca-border); border-radius: 14px; box-shadow: var(--sh-card); padding: 16px; min-width: 0; margin-bottom: 14px; }
        .cov-label { display: block; font-size: 12px; font-weight: 700; color: var(--color-moca-sub); margin-bottom: 6px; }
        .cov-row { display: flex; gap: 8px; flex-wrap: wrap; }
        .cov-input { flex: 1 1 260px; background: #fff; border: 1px solid var(--color-moca-border); border-radius: 9px; padding: 9px 12px; font: inherit; font-size: 15px; color: var(--color-moca-dark); min-width: 0; }
        .cov-btn { background: var(--color-moca-bolt); color: #fff; border: 1px solid var(--color-moca-bolt); border-radius: 9px; padding: 9px 18px; font: inherit; font-size: 14px; font-weight: 700; cursor: pointer; white-space: nowrap; }
        .cov-btn.ghost { background: #fff; color: var(--color-moca-bolt); }
        .cov-btn:disabled { opacity: .55; cursor: default; }
        .cov-input:focus-visible, .cov-btn:focus-visible, .cov-link:focus-visible { outline: 3px solid var(--color-moca-bolt); outline-offset: 1px; }
        .cov-examples { display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: baseline; margin-top: 10px; }
        .cov-link { background: none; border: none; padding: 0; font: inherit; font-size: 12.5px; font-weight: 700; color: var(--color-moca-bolt); cursor: pointer; text-decoration: underline; text-underline-offset: 2px; }
        .cov-link:disabled { opacity: .55; cursor: default; }
        .cov-sub { font-size: 12px; color: var(--color-moca-sub); }
        .cov-error { color: #8f3520; font-size: 13.5px; border-inline-start: 5px solid #b4472d; }
        .cov-where { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-bottom: 12px; margin-bottom: 12px; border-bottom: 1px solid var(--color-moca-cream); }
        .cov-where-name { font-size: 15px; font-weight: 800; color: var(--color-moca-dark); overflow-wrap: anywhere; }
        .cov-h2 { font-size: 14px; font-weight: 800; color: var(--color-moca-dark); margin: 0 0 10px; }
        .cov-carriers { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 8px; }
        .cov-carrier { display: flex; align-items: center; gap: 10px; border: 1px solid var(--color-moca-border); border-radius: 10px; padding: 9px 11px; min-width: 0; }
        .cov-carrier-name { font-size: 13.5px; font-weight: 800; color: var(--color-moca-dark); }
        .cov-carrier-end { display: flex; flex-direction: column; align-items: flex-end; gap: 3px; flex: none; }
        .cov-best { font-size: 12px; font-weight: 700; color: var(--color-moca-text); }
        .cov-grid { display: grid; grid-template-columns: 1fr; gap: 14px; }
        @media (min-width: 900px) { .cov-grid { grid-template-columns: 1fr 1fr; } }
        .cov-grid .cov-card { margin-bottom: 0; }
        .cov-net-head { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
        .cov-net-name { margin: 0; font-size: 14.5px; font-weight: 800; color: var(--color-moca-dark); }
        .cov-techs { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
        .cov-tech { display: flex; align-items: center; gap: 10px; background: var(--color-moca-mist); border-radius: 9px; padding: 7px 10px; flex-wrap: wrap; }
        .cov-tech.not_seen { opacity: .7; }
        .cov-tech-name { width: 30px; font-size: 13px; font-weight: 800; color: var(--color-moca-dark); }
        .cov-tech-meta { flex: 1; min-width: 140px; }
        .cov-pill { font-size: 11px; font-weight: 700; border-radius: 999px; padding: 2px 9px; white-space: nowrap; display: inline-block; }
        .cov-pill.win { background: #e5efe0; color: #3d6a33; }
        .cov-pill.warn { background: #f8ead9; color: #8a4a17; }
        .cov-pill.loss { background: #f6e1db; color: #8f3520; }
        .cov-pill.muted { background: var(--color-moca-cream); color: var(--color-moca-sub); }
        .cov-foot { font-size: 11.5px; line-height: 1.6; color: var(--color-moca-muted); margin: 14px 4px 0; }
      `}</style>
    </>
  )
}
