import { useState, useEffect, useRef, useMemo, useDeferredValue } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../hooks/useAuth'
import { useFeatureFlags } from '../hooks/useFeatureFlags'
import { ALL_CARRIER_LABELS as CARRIER_LABELS } from '../data/carrierLabels'
import { useLang } from '../hooks/useLanguage'
const TYPE_LABELS = { domestic: 'סלולר', abroad: 'חו"ל', global: 'גלובלי' }
const TYPE_LABELS_EN = { domestic: 'Cellular', abroad: 'Roaming', global: 'Global' }

// App pages — command-palette style navigation. The `keywords` field lets users
// find a page by Hebrew name, English name, or related concepts.
const ALL_PAGES = [
  { path: '/',                   label: 'דשבורד',          keywords: 'dashboard home plans חבילות' },
  { path: '/compare',            label: 'השוואה',          keywords: 'compare comparison גרף chart' },
  { path: '/positioning',        label: 'מיצוב תחרותי',   keywords: 'positioning matrix white space competition מטריצה' },
  { path: '/alerts',             label: 'התראות מחיר',    keywords: 'alerts price התראות' },
  { path: '/executive-summary',  label: 'תקציר מנהלים',   keywords: 'executive summary report דוח' },
  { path: '/archive',            label: 'מכונת זמן',       keywords: 'archive history snapshots ארכיון היסטוריה ארכיב מכונת זמן time machine' },
  { path: '/preferences',        label: 'העדפות',          keywords: 'preferences settings profile' },
  { path: '/notifications',      label: 'הגדרות התראות',  keywords: 'notifications push web' },
  { path: '/settings',           label: 'הגדרות מערכת',   keywords: 'settings admin scrape', adminOnly: true },
  { path: '/workspace/users',    label: 'הצוות',            keywords: 'team users workspace members', adminOnly: true },
  { path: '/workspace/settings', label: 'מיתוג Workspace', keywords: 'branding logo colors theme', adminOnly: true },
  { path: '/admin/workspaces',   label: 'Workspaces',       keywords: 'workspaces tenants admin', superAdminOnly: true },
  { path: '/admin/audit',        label: 'יומן ביקורת',    keywords: 'audit log activity', superAdminOnly: true },
]

const FLAG_FOR_PATH = {
  '/compare':           'hide_compare',
  '/positioning':       'hide_positioning',
  '/alerts':            'hide_alerts',
  '/executive-summary': 'hide_executive_summary',
  '/archive':           'hide_archive',
}

function matchScore(plan, terms) {
  if (terms.length === 0) return 0
  const hay = [
    plan.plan_name || '',
    CARRIER_LABELS[plan.carrier] || '',
    plan.carrier || '',
    String(plan.price || ''),
    String(plan.data_gb || ''),
  ].join(' ').toLowerCase()
  let score = 0
  for (const t of terms) {
    if (!hay.includes(t)) return 0  // must match ALL terms
    score += 1
    if ((plan.plan_name || '').toLowerCase().includes(t)) score += 2
  }
  return score
}

export default function GlobalSearch() {
  const navigate = useNavigate()
  const { isAdmin, isSuperAdmin } = useAuth()
  const flags = useFeatureFlags()
  const { tt } = useLang()
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  // Input stays bound to `q` (responsive typing); the expensive full-catalog
  // filtering below reads the deferred value so fast typing doesn't jank.
  const deferredQ = useDeferredValue(q)
  const [selectedIdx, setSelectedIdx] = useState(0)
  const [data, setData] = useState({ plans: [], news: [], workspaces: [] })
  const [loaded, setLoaded] = useState(false)
  const [loading, setLoading] = useState(false)
  const inputRef = useRef(null)

  // Keyboard shortcut — Ctrl+K / Cmd+K (use e.code so Hebrew keyboard layout
  // still triggers on the physical K key, which otherwise produces 'ל').
  // Also support '/' as a fallback (works regardless of layout).
  useEffect(() => {
    const onKey = (e) => {
      const isTyping = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName || '')
      if ((e.ctrlKey || e.metaKey) && e.code === 'KeyK') {
        e.preventDefault()
        setOpen(o => !o)
      } else if (e.key === '/' && !e.ctrlKey && !e.metaKey && !isTyping) {
        e.preventDefault()
        setOpen(true)
      } else if (e.key === 'Escape' && open) {
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])

  // Lazy-load data on first open
  useEffect(() => {
    if (!open || loaded || loading) return
    setLoading(true)
    const jobs = [
      api.getPlans().then(p => p.map(x => ({ ...x, plan_type: 'domestic' }))).catch(() => []),
      api.getAbroadPlans().then(p => p.map(x => ({ ...x, plan_type: 'abroad' }))).catch(() => []),
      api.getGlobalPlans().then(p => p.map(x => ({ ...x, plan_type: 'global' }))).catch(() => []),
      api.getNews().then(n => n || []).catch(() => []),
      isSuperAdmin ? api.getWorkspaces().catch(() => []) : Promise.resolve([]),
    ]
    Promise.all(jobs).then(([d, a, g, news, ws]) => {
      setData({ plans: [...d, ...a, ...g], news, workspaces: ws })
      setLoaded(true)
    }).finally(() => setLoading(false))
  }, [open, loaded, loading, isSuperAdmin])

  // Focus input when opened
  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 10)
    else { setQ(''); setSelectedIdx(0) }
  }, [open])

  // Pages visible to this user (gated by role + workspace feature flags)
  const visiblePages = useMemo(() => ALL_PAGES.filter(p => {
    if (p.superAdminOnly && !isSuperAdmin) return false
    if (p.adminOnly && !isAdmin) return false
    const flag = FLAG_FOR_PATH[p.path]
    if (flag && flags[flag]) return false
    return true
  }), [isAdmin, isSuperAdmin, flags])

  const results = useMemo(() => {
    const raw = deferredQ.trim().toLowerCase().split(/\s+/).filter(Boolean)
    if (raw.length === 0) return { pages: [], plans: [], news: [], workspaces: [] }

    // Extract numeric range tokens: <50 >30 50gb 50gb+
    let priceMax = null, priceMin = null, gbMin = null
    const terms = raw.filter(t => {
      const lt = t.match(/^<(\d+(?:\.\d+)?)$/)
      const gt = t.match(/^>(\d+(?:\.\d+)?)$/)
      const gb = t.match(/^(\d+(?:\.\d+)?)gb\+?$/)
      if (lt) { priceMax = parseFloat(lt[1]); return false }
      if (gt) { priceMin = parseFloat(gt[1]); return false }
      if (gb) { gbMin  = parseFloat(gb[1]);  return false }
      return true
    })

    const hasNumeric = priceMax != null || priceMin != null || gbMin != null
    if (terms.length === 0 && !hasNumeric) return { pages: [], plans: [], news: [], workspaces: [] }

    const matchesTerms = (text) => {
      const hay = (text || '').toLowerCase()
      return terms.every(t => hay.includes(t))
    }

    // Pages — match against label + keywords, no numeric filters apply
    const pageResults = terms.length === 0 ? [] : visiblePages
      .filter(pg => matchesTerms(`${pg.label} ${pg.keywords} ${pg.path}`))
      .slice(0, 6)

    const planResults = data.plans
      .map(p => ({ ...p, __score: terms.length > 0 ? matchScore(p, terms) : 1 }))
      .filter(p => p.__score > 0)
      .filter(p => priceMax == null || Number(p.price) <= priceMax)
      .filter(p => priceMin == null || Number(p.price) >= priceMin)
      .filter(p => gbMin  == null || (p.data_gb != null && Number(p.data_gb) >= gbMin))
      .sort((a, b) => b.__score - a.__score)
      .slice(0, 12)

    const newsResults = data.news
      .filter(n => matchesTerms(`${n.headline || ''} ${n.carrier || ''} ${n.source || ''}`))
      .slice(0, 5)

    const wsResults = data.workspaces
      .filter(w => matchesTerms(`${w.name || ''} ${w.slug || ''} ${w.mvno_carrier || ''}`))
      .slice(0, 5)

    return { pages: pageResults, plans: planResults, news: newsResults, workspaces: wsResults }
  }, [deferredQ, data, visiblePages])

  const flatResults = useMemo(() => [
    ...results.pages.map(pg => ({ kind: 'page', item: pg })),
    ...results.plans.map(p => ({ kind: 'plan', item: p })),
    ...results.news.map(n => ({ kind: 'news', item: n })),
    ...results.workspaces.map(w => ({ kind: 'workspace', item: w })),
  ], [results])

  useEffect(() => { setSelectedIdx(0) }, [q])

  const onKeyDownInput = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIdx(i => Math.min(i + 1, flatResults.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIdx(i => Math.max(i - 1, 0))
    } else if (e.key === 'Enter' && flatResults[selectedIdx]) {
      e.preventDefault()
      goTo(flatResults[selectedIdx])
    }
  }

  const goTo = (r) => {
    setOpen(false)
    api.trackActivity('search', null, JSON.stringify({ q: q.trim().slice(0, 80), kind: r.kind })).catch(() => {})
    if (r.kind === 'page') {
      navigate(r.item.path)
      return
    }
    if (r.kind === 'plan') {
      const p = r.item
      const params = new URLSearchParams({
        tab: p.plan_type,
        carrier: p.carrier,
        highlight: p.plan_name,
      })
      navigate(`/?${params}`)
    } else if (r.kind === 'news') {
      window.open(r.item.url, '_blank', 'noopener,noreferrer')
    } else if (r.kind === 'workspace') {
      navigate('/admin/workspaces')
    }
  }

  if (!open) return null

  return createPortal(
    <div className="fixed inset-0 z-[9999] animate-fade-in" onClick={() => setOpen(false)}>
      <div className="fixed inset-0 bg-black/40" />
      <div className="fixed top-[15vh] left-1/2 -translate-x-1/2 w-full max-w-xl px-4" onClick={e => e.stopPropagation()}>
        <div className="bg-white rounded-xl shadow-2xl overflow-hidden">
          {/* Search input */}
          <div className="flex items-center gap-2 px-4 py-3 border-b border-gray-100">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-gray-400 flex-shrink-0">
              <circle cx="11" cy="11" r="8"/>
              <line x1="21" y1="21" x2="16.65" y2="16.65"/>
            </svg>
            <input
              ref={inputRef}
              type="text"
              value={q}
              onChange={e => setQ(e.target.value)}
              onKeyDown={onKeyDownInput}
              placeholder={tt('עבור לדף, חפש חבילה, ספק, ידיעה...', 'Go to a page, search a plan, provider, news...')}
              className="flex-1 bg-transparent outline-none text-sm"
            />
            <kbd className="text-[10px] font-mono bg-gray-100 text-gray-500 rounded px-1.5 py-0.5">ESC</kbd>
          </div>

          {/* Results */}
          <div className="max-h-[60dvh] overflow-y-auto">
            {loading && !loaded && (
              <div className="px-4 py-8 text-center text-sm text-gray-400">{tt('טוען אינדקס…', 'Loading index…')}</div>
            )}
            {loaded && q.trim() === '' && (
              <div className="px-4 py-8 text-center text-sm text-gray-400">
                {tt('הקלד לחיפוש בדפים, חבילות, ספקים, חדשות', 'Type to search pages, plans, providers, news')}{isSuperAdmin ? ', workspaces' : ''}
                <div className="mt-1 text-[10px] text-gray-400">
                  {tt('טיפ:', 'Tip:')} <code className="font-mono bg-gray-100 px-1 rounded">מיצוב</code> {tt('קפיצה לדף', 'jump to a page')} ·{' '}
                  <code className="font-mono bg-gray-100 px-1 rounded">&lt;50</code> {tt('מחיר עד ₪50', 'price up to ₪50')} ·{' '}
                  <code className="font-mono bg-gray-100 px-1 rounded">50gb+</code> {tt('50GB ומעלה', '50GB and up')}
                </div>
                <div className="mt-3 text-[11px] text-gray-300">
                  <kbd className="font-mono bg-gray-100 text-gray-500 rounded px-1.5 py-0.5 mx-0.5">↑</kbd>
                  <kbd className="font-mono bg-gray-100 text-gray-500 rounded px-1.5 py-0.5 mx-0.5">↓</kbd>
                  {tt('ניווט', 'Navigate')} ·
                  <kbd className="font-mono bg-gray-100 text-gray-500 rounded px-1.5 py-0.5 mx-0.5 mr-2">↵</kbd>
                  {tt('בחר', 'Select')}
                </div>
              </div>
            )}
            {loaded && q.trim() !== '' && flatResults.length === 0 && (
              <div className="px-4 py-8 text-center text-sm text-gray-400">{tt('אין תוצאות עבור', 'No results for')} "{q}"</div>
            )}

            {results.pages.length > 0 && (
              <div className="border-b border-gray-100">
                <p className="text-[10px] font-semibold uppercase text-gray-400 px-4 pt-3 pb-1 tracking-wider">{tt('דפים', 'Pages')}</p>
                {results.pages.map((pg, i) => {
                  const idx = i
                  const sel = idx === selectedIdx
                  return (
                    <button
                      key={`page-${pg.path}`}
                      onClick={() => goTo({ kind: 'page', item: pg })}
                      onMouseEnter={() => setSelectedIdx(idx)}
                      className={`w-full text-right px-4 py-2 flex items-center justify-between gap-3 ${sel ? 'bg-moca-cream' : 'hover:bg-gray-50'}`}
                    >
                      <div className="flex items-center gap-2">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-gray-400 flex-shrink-0">
                          <line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 5 12 12 19"/>
                        </svg>
                        <span className="text-sm font-medium text-gray-800">{pg.label}</span>
                      </div>
                      <code className="text-[10px] text-gray-400 font-mono">{pg.path}</code>
                    </button>
                  )
                })}
              </div>
            )}

            {results.plans.length > 0 && (
              <div className="border-b border-gray-100">
                <p className="text-[10px] font-semibold uppercase text-gray-400 px-4 pt-3 pb-1 tracking-wider">{tt('חבילות', 'Plans')}</p>
                {results.plans.map((p, i) => {
                  const idx = results.pages.length + i
                  const sel = idx === selectedIdx
                  return (
                    <button
                      key={`plan-${p.carrier}-${p.plan_name}-${i}`}
                      onClick={() => goTo({ kind: 'plan', item: p })}
                      onMouseEnter={() => setSelectedIdx(idx)}
                      className={`w-full text-right px-4 py-2 flex items-center justify-between gap-3 ${sel ? 'bg-moca-cream' : 'hover:bg-gray-50'}`}
                    >
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-semibold text-gray-800 truncate">{p.plan_name}</p>
                        <p className="text-[11px] text-gray-500 mt-0.5">
                          {CARRIER_LABELS[p.carrier] || p.carrier}
                          <span className="mx-1.5 text-gray-300">·</span>
                          {TYPE_LABELS[p.plan_type] ? tt(TYPE_LABELS[p.plan_type], TYPE_LABELS_EN[p.plan_type] || p.plan_type) : p.plan_type}
                          {p.data_gb ? <><span className="mx-1.5 text-gray-300">·</span>{Number(p.data_gb).toLocaleString('en-US')}GB</> : null}
                        </p>
                      </div>
                      <span className="text-sm font-bold text-moca-espresso flex-shrink-0" dir="ltr">₪{p.price}</span>
                    </button>
                  )
                })}
              </div>
            )}

            {results.news.length > 0 && (
              <div className="border-b border-gray-100">
                <p className="text-[10px] font-semibold uppercase text-gray-400 px-4 pt-3 pb-1 tracking-wider">{tt('חדשות', 'News')}</p>
                {results.news.map((n, i) => {
                  const idx = results.pages.length + results.plans.length + i
                  const sel = idx === selectedIdx
                  return (
                    <button
                      key={`news-${n.url || i}`}
                      onClick={() => goTo({ kind: 'news', item: n })}
                      onMouseEnter={() => setSelectedIdx(idx)}
                      className={`w-full text-right px-4 py-2 ${sel ? 'bg-moca-cream' : 'hover:bg-gray-50'}`}
                    >
                      <p className="text-sm text-gray-800 truncate">{n.headline}</p>
                      <p className="text-[11px] text-gray-500 mt-0.5">
                        {CARRIER_LABELS[n.carrier] || n.carrier}
                        {n.source && <><span className="mx-1.5 text-gray-300">·</span>{n.source}</>}
                      </p>
                    </button>
                  )
                })}
              </div>
            )}

            {results.workspaces.length > 0 && (
              <div>
                <p className="text-[10px] font-semibold uppercase text-gray-400 px-4 pt-3 pb-1 tracking-wider">Workspaces</p>
                {results.workspaces.map((w, i) => {
                  const idx = results.pages.length + results.plans.length + results.news.length + i
                  const sel = idx === selectedIdx
                  return (
                    <button
                      key={`ws-${w.id}`}
                      onClick={() => goTo({ kind: 'workspace', item: w })}
                      onMouseEnter={() => setSelectedIdx(idx)}
                      className={`w-full text-right px-4 py-2 flex items-center justify-between gap-3 ${sel ? 'bg-moca-cream' : 'hover:bg-gray-50'}`}
                    >
                      <div>
                        <p className="text-sm font-semibold text-gray-800">{w.name}</p>
                        <code className="text-[11px] text-gray-500 font-mono">{w.slug}</code>
                      </div>
                      <span className={`text-[10px] px-2 py-0.5 rounded-full ${w.active ? 'bg-emerald-100 text-emerald-700' : 'bg-gray-100 text-gray-500'}`}>
                        {w.active ? tt('פעיל', 'Active') : tt('מושעה', 'Suspended')}
                      </span>
                    </button>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>,
    document.body
  )
}
