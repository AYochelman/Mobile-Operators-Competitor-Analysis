import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { usApi as api } from '../lib/usApi'
import { US_SITE_ORIGIN, US_PAGE_PATH, US_BRAND, US_STANDALONE, US_HOSTS } from '../data/usSiteOrigin'

/* ════════════════════════════════════════════════════════════════════════
   US Plan Compare (usplancompare.com) - public plan comparison for the
   American market. Built standalone by vite.us.config.js; also reachable
   inside the MOCA app at /us-plans (dev / super-admin preview only). English only, LTR.
   Compares the OFFICIAL published plans of the Big 3 (postpaid), their prepaid
   brands and the main MVNOs. US specifics the Israeli page does not have:
   price depends on the number of lines, AutoPay discounts, intro vs regular
   price (24-month cost), the network an MVNO rides on, priority data before
   deprioritization, hotspot caps, taxes, multi-month prepaid terms.
   Data: /api/us/compare (us_plans.py, catalog in data/us_plans.json).
   All CSS is scoped under #us-app. Click-out goes to the carrier's own page.
   ════════════════════════════════════════════════════════════════════════ */

const SR = { position: 'absolute', width: 1, height: 1, overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }

const money = (n, { cents = true } = {}) => {
  if (n == null || Number.isNaN(n)) return '-'
  const r = cents ? Math.round(n * 100) / 100 : Math.round(n)
  if (!cents || Number.isInteger(r)) return `$${r.toLocaleString('en-US')}`
  return `$${r.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

const fmtDate = (iso) => {
  if (!iso) return ''
  const d = new Date(iso.length <= 10 ? `${iso}T12:00:00` : iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

const dataLabel = (p) => {
  if (p.unlimited) return 'Unlimited'
  if (p.data_gb < 1) return `${Math.round(p.data_gb * 1024)}MB`
  return `${p.data_gb}GB`
}

const priorityLabel = (p) => {
  const v = p.priority_data_gb
  if (v === 'unlimited') return 'Always priority'
  if (v === 0) return 'No priority data'
  if (v == null) return p.unlimited ? 'May slow in congestion' : 'Full speed'
  return `${v}GB priority`
}

const hotspotLabel = (h, note) => {
  if (h == null) return 'Not stated'
  if (h === 0) return 'No hotspot'
  if (h === 'unlimited') return note ? `Unlimited (${note})` : 'Unlimited'
  return `${h}GB`
}

const LINE_OPTIONS = [1, 2, 3, 4, 5]
const NETWORK_OPTIONS = [
  { id: 'all', label: 'Any network' },
  { id: 'verizon', label: 'Verizon' },
  { id: 'att', label: 'AT&T' },
  { id: 'tmobile', label: 'T-Mobile' },
]
const TYPE_OPTIONS = [
  { id: 'all', label: 'All' },
  { id: 'postpaid', label: 'Postpaid' },
  { id: 'prepaid', label: 'Prepaid' },
]
const DATA_OPTIONS = [
  { id: 'any', label: 'Any' },
  { id: '5', label: '5GB+' },
  { id: '15', label: '15GB+' },
  { id: 'unl', label: 'Unlimited' },
]
const BUDGET_OPTIONS = [
  { id: 'any', label: 'Any' },
  { id: '20', label: 'Up to $20' },
  { id: '30', label: 'Up to $30' },
  { id: '50', label: 'Up to $50' },
]
const SORTS = [
  { id: 'monthly', label: 'Lowest monthly price' },
  { id: 'cost24', label: 'Lowest 2-year cost' },
  { id: 'data', label: 'Most data' },
  { id: 'ppgb', label: 'Lowest price per GB' },
]

const FAQ = [
  ['Are these prices before taxes?',
    'Most US carriers advertise prices before taxes and fees, which typically add 10-25% depending on your state. Plans marked "Taxes included" already contain them. Every price shown is with AutoPay where the carrier offers an AutoPay discount.'],
  ['What is an MVNO and is the coverage worse?',
    'An MVNO (like Mint, Visible or Google Fi) rents capacity on one of the big networks, so the coverage map is the same as its host network. The difference is priority: when a tower is busy, MVNO and prepaid traffic can be slowed before premium postpaid customers.'],
  ['What does "priority data" mean?',
    'Carriers rank traffic when a tower is congested. Premium data is served first; after you use your premium allowance (or on plans with none) your speed may be reduced during congestion. "Always priority" means the plan is never deprioritized behind other customers.'],
  ['Why does the price change with the number of lines?',
    'The Big 3 and some others charge less per line as you add lines to one account. Pick how many lines you need and the page shows the per-line price and the account total for that count.'],
  ['How often is this updated?',
    'Every plan carries the date it was last checked against the carrier\'s own website, and price changes are logged so you can see when a plan moved.'],
]

const CSS = `
#us-app{--c1:#1d3b72;--c2:#e8590c;--bg:#f4f7fb;--cream:#e9eff8;--ink:#0f1b33;--sub:#4a5a78;--muted:#56637d;--line:#d5deeb;--card:#fff;--down:#2f6b3a;--warn:#b4472d;--r:18px;
  font-family:'Assistant',system-ui,-apple-system,'Segoe UI',sans-serif;background:var(--bg);color:var(--ink);min-height:100dvh;-webkit-font-smoothing:antialiased;direction:ltr;text-align:left;overflow-x:clip;position:relative}
#us-app *{box-sizing:border-box;margin:0;padding:0}
#us-app :focus-visible{outline:3px solid var(--c1);outline-offset:2px}
#us-app .hero :focus-visible{outline-color:#fff}
#us-app .skip{position:absolute;left:12px;top:8px;background:#fff;color:var(--c1);padding:8px 14px;border-radius:8px;font-weight:800;z-index:100;transform:translateY(-160%)}
#us-app .skip:focus{transform:none}
#us-app a{color:#8f3f16}
#us-app .wrap{max-width:1180px;margin:0 auto;padding:0 20px}
#us-app .hero{color:#fff;background:linear-gradient(150deg,var(--c1),color-mix(in srgb,var(--c1),#000 35%));position:relative;overflow:hidden}
#us-app .hero::before{content:"";position:absolute;right:-90px;bottom:-160px;width:380px;height:380px;border-radius:50%;background:color-mix(in srgb,#4f7bd1,transparent 80%)}
#us-app .hero .wrap{position:relative;padding-top:20px;padding-bottom:30px}
#us-app .top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:26px}
#us-app .brand{display:flex;align-items:center;gap:10px;color:#fff;text-decoration:none}
#us-app .bolt{width:38px;height:38px;border-radius:11px;background:#fff;color:var(--c1);display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(0,0,0,.25)}
#us-app .brand-name{font-weight:800;font-size:17px;line-height:1}
#us-app .back-dash{display:inline-flex;align-items:center;gap:6px;color:#fff;text-decoration:none;font-size:13px;font-weight:700;padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.28);white-space:nowrap}
#us-app .back-dash:hover{background:rgba(255,255,255,.22)}
#us-app .back-dash:focus-visible{outline:2px solid #fff;outline-offset:2px}
#us-app .brand-tag{font-size:11px;letter-spacing:1.6px;opacity:.9;font-weight:600;margin-top:3px}
#us-app .hero h1{font-size:clamp(26px,4vw,40px);font-weight:800;line-height:1.12;max-width:20ch;letter-spacing:-.4px}
#us-app .hero p.lead{font-size:clamp(15px,1.6vw,17px);line-height:1.5;opacity:.92;max-width:58ch;margin-top:10px}
#us-app .stats{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
#us-app .stat{display:inline-flex;align-items:center;gap:7px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);padding:6px 12px;border-radius:999px;font-size:12.5px;font-weight:700}
#us-app .dot{width:7px;height:7px;border-radius:50%;background:#7fd99b;box-shadow:0 0 0 3px rgba(127,217,155,.25)}
#us-app .layout{display:grid;grid-template-columns:290px minmax(0,1fr);gap:22px;align-items:start;padding-top:22px;padding-bottom:30px}
@media(max-width:899px){#us-app .layout{grid-template-columns:1fr;gap:14px;padding-top:14px}}
#us-app .side{display:flex;flex-direction:column;gap:14px;align-self:start}
#us-app .card{background:var(--card);border-radius:var(--r);padding:16px;box-shadow:0 6px 24px rgba(15,27,51,.07)}
#us-app .q{font-size:12.5px;font-weight:800;color:var(--c1);margin:14px 0 8px;letter-spacing:.2px}
#us-app .q:first-child{margin-top:0}
#us-app .seg{display:flex;gap:6px;flex-wrap:wrap}
#us-app .chip{border:1.5px solid var(--line);background:#fff;border-radius:12px;cursor:pointer;padding:8px 11px;font:inherit;font-size:13px;font-weight:700;color:var(--ink);transition:background .15s,border-color .15s,color .15s;flex:1 1 auto;text-align:center;min-width:44px}
#us-app .chip:hover{border-color:var(--c2)}
#us-app .chip.on{background:var(--c1);border-color:var(--c1);color:#fff}
#us-app .lines .chip{flex:1 1 0;font-size:15px;padding:9px 0}
#us-app .toggle{display:flex;align-items:center;gap:9px;font-size:13px;font-weight:700;color:var(--ink);cursor:pointer;padding:5px 0}
#us-app .toggle input{accent-color:var(--c1);width:16px;height:16px;flex:none}
#us-app .carriers{display:flex;flex-wrap:wrap;gap:6px}
#us-app .cpick{display:inline-flex;align-items:center;gap:6px;border:1.5px solid var(--line);background:#fff;border-radius:999px;cursor:pointer;padding:4px 10px 4px 5px;font:inherit;font-size:12px;font-weight:700;color:var(--ink)}
#us-app .cpick.on{border-color:var(--c1);background:var(--cream);box-shadow:inset 0 0 0 1px var(--c1)}
#us-app .mono{display:inline-flex;align-items:center;justify-content:center;color:#fff;font-weight:800;border-radius:7px;flex:none;letter-spacing:.2px}
#us-app .reset{border:0;background:none;color:var(--c1);font:inherit;font-weight:800;font-size:12.5px;cursor:pointer;text-decoration:underline;margin-top:12px}
#us-app .filters-toggle{display:none}
@media(max-width:899px){
  #us-app .filters-toggle{display:flex;align-items:center;justify-content:space-between;width:100%;border:1.5px solid var(--line);background:#fff;border-radius:12px;padding:10px 14px;font:inherit;font-weight:800;font-size:14px;color:var(--c1);cursor:pointer}
  #us-app .more-filters[data-open=false]{display:none}
}
#us-app .picks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:14px}
@media(max-width:699px){#us-app .picks{grid-template-columns:1fr}}
#us-app .pick{background:var(--card);border-radius:16px;padding:13px 14px;box-shadow:0 6px 24px rgba(15,27,51,.07);border:1.5px solid transparent;cursor:pointer;text-align:left;font:inherit;color:inherit;display:flex;flex-direction:column;gap:4px}
#us-app .pick:hover{border-color:var(--c2)}
#us-app .pick .lbl{font-size:10.5px;font-weight:800;letter-spacing:.7px;text-transform:uppercase;color:#9a4419}
#us-app .pick .who{font-weight:800;font-size:14.5px}
#us-app .pick .what{font-size:12.5px;color:var(--sub);font-weight:600}
#us-app .pick .pr{font-weight:800;font-size:19px;margin-top:2px}
#us-app .pick .pr small{font-size:12px;color:var(--sub);font-weight:700}
#us-app .list-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;flex-wrap:wrap}
#us-app .count{font-size:13px;font-weight:800;color:var(--c1)}
#us-app .sort{border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:999px;padding:7px 12px;font:inherit;font-size:13px;font-weight:700;cursor:pointer}
#us-app .plan{background:var(--card);border-radius:var(--r);padding:16px 18px;margin-bottom:10px;box-shadow:0 4px 16px rgba(15,27,51,.06);border:1.5px solid transparent;transition:border-color .15s}
#us-app .plan.sel{border-color:var(--c2)}
#us-app .plan-grid{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,2fr) auto;gap:16px;align-items:center}
@media(max-width:899px){#us-app .plan-grid{grid-template-columns:minmax(0,1fr) auto}#us-app .specs{grid-column:1/-1;order:3}}
#us-app .who{display:flex;align-items:center;gap:11px;min-width:0}
#us-app .who-tx{min-width:0}
#us-app .cname{font-weight:800;font-size:15px}
#us-app .pname{font-size:13px;color:var(--sub);font-weight:700;margin-top:1px}
#us-app .net{font-size:11.5px;color:var(--muted);font-weight:700;margin-top:3px}
#us-app .specs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
@media(max-width:520px){#us-app .specs{grid-template-columns:repeat(2,minmax(0,1fr))}}
#us-app .spec{background:var(--bg);border-radius:11px;padding:7px 9px;min-width:0}
#us-app .spec b{display:block;font-size:13px;font-weight:800;line-height:1.25}
#us-app .spec span{display:block;font-size:10.5px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
#us-app .price{text-align:right;white-space:nowrap}
#us-app .price-main{font-weight:800;font-size:24px;line-height:1.05}
#us-app .price-main small{font-size:13px;color:var(--sub);font-weight:700}
#us-app .price-sub{font-size:12px;color:var(--sub);font-weight:700;margin-top:3px}
#us-app .dev-toggle{display:flex;align-items:center;justify-content:space-between;width:100%;border:0;background:none;padding:0;font:inherit;font-weight:800;font-size:14px;color:var(--c1);cursor:pointer;text-align:left}
#us-app .cov-err{font-size:12px;font-weight:700;color:var(--warn);margin-top:6px}
#us-app .cov-res{margin-top:12px;border-top:1px solid var(--line);padding-top:12px}
#us-app .cov-net{font-size:13px;line-height:1.5;color:var(--sub)}
#us-app .cov-net b{color:var(--ink)}
#us-app .cov-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
#us-app .cov-links .ghost{text-decoration:none;font-size:12.5px;padding:7px 11px}
#us-app .cov-nets{margin-top:10px;display:flex;flex-direction:column;gap:8px}
#us-app .cov-row{border:1.5px solid var(--line);border-radius:12px;padding:9px 11px}
#us-app .cov-row.best{border-color:var(--down)}
#us-app .cov-row-h{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:5px;font-size:13.5px}
#us-app .cov-vd{font-size:10.5px;font-weight:800;padding:2px 8px;border-radius:999px;border:1px solid var(--line);background:var(--bg);color:var(--sub)}
#us-app .cov-vd.ok{background:#eaf4e6;border-color:#bcd9b3;color:var(--down)}
#us-app .cov-vd.mid{background:#fdf3e4;border-color:#f0d3a6;color:#8a5a12}
#us-app .cov-vd.low{background:#fbece7;border-color:#efc2b5;color:var(--warn)}
#us-app .cov-vd.best{background:var(--down);border-color:var(--down);color:#fff}
#us-app .cov-bar{display:grid;grid-template-columns:52px minmax(0,1fr) 38px;align-items:center;gap:8px;font-size:12px;font-weight:700;color:var(--sub);margin-top:3px}
#us-app .cov-track{height:8px;border-radius:999px;background:var(--cream);overflow:hidden}
#us-app .cov-track span{display:block;height:100%;background:var(--c1);border-radius:999px}
#us-app .cov-bar-v{text-align:right;color:var(--ink);font-weight:800}
#us-app .cov-alt{font-size:13px;line-height:1.5;color:var(--ink);background:#fdf3e4;border:1px solid #f0d3a6;border-radius:12px;padding:9px 11px}
#us-app .cov-alt .linkish{background:none;border:0;padding:0;font:inherit;font-weight:800;color:var(--c1);text-decoration:underline;cursor:pointer}
#us-app .cov-note{font-size:11.5px;line-height:1.5;color:var(--muted);margin-top:9px}
#us-app .get:disabled{opacity:.45;cursor:not-allowed}
#us-app .price-dev{font-size:12px;color:var(--c1);font-weight:800;margin-top:3px;white-space:normal;max-width:200px;margin-left:auto}
#us-app .price-dev.warn{color:var(--warn)}
#us-app .field{display:flex;flex-direction:column;gap:4px;margin-top:10px;font-size:12.5px;font-weight:800;color:var(--ink)}
#us-app .field small{font-weight:600;color:var(--muted);font-size:11.5px}
#us-app .field input,#us-app .field select{border:1.5px solid var(--line);border-radius:10px;padding:8px 10px;font:inherit;font-size:14px;font-weight:700;color:var(--ink);background:#fff;width:100%}
#us-app .field input:focus,#us-app .field select:focus{border-color:var(--c1)}
#us-app .row2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#us-app .bill{border:2px solid var(--c2)}
#us-app .bill .dev-toggle{color:var(--c2)}
#us-app .drop{display:flex;flex-direction:column;align-items:center;gap:4px;margin-top:12px;padding:16px 12px;border:2px dashed var(--line);border-radius:14px;background:var(--bg);cursor:pointer;text-align:center}
#us-app .drop:hover,#us-app .drop:focus-within{border-color:var(--c1);background:var(--cream)}
#us-app .drop b{font-size:14px;color:var(--c1)}
#us-app .drop span{font-size:11.5px;color:var(--muted);font-weight:600}
#us-app .bill-msg{font-size:12.5px;font-weight:700;color:var(--down);margin-top:10px;line-height:1.5}
#us-app .bill-msg.err{color:var(--warn)}
#us-app .bill-res{margin-top:14px;padding-top:12px;border-top:1.5px solid var(--line)}
#us-app .bill-res .now{font-size:13px;line-height:1.5;color:var(--ink)}
#us-app .bill-res ul{list-style:none;padding:0;margin:10px 0 0;display:flex;flex-direction:column;gap:8px}
#us-app .bill-res li{display:flex;align-items:center;gap:8px;font-size:12.5px}
#us-app .bill-res .who{flex:1;min-width:0;line-height:1.35}
#us-app .bill-res .who small{display:block;color:var(--muted);font-weight:600}
#us-app .bill-res .save{font-weight:900;color:var(--down);white-space:nowrap;text-align:right}
#us-app .bill-res .save small{font-weight:700}
#us-app .bill-res .note{font-size:11.5px;color:var(--muted);line-height:1.5;margin-top:8px}
#us-app .apply{margin-top:12px;width:100%;border:0;border-radius:12px;padding:10px;background:var(--c1);color:#fff;font:inherit;font-weight:800;font-size:13.5px;cursor:pointer}
#us-app .dev-sum{background:var(--card);border-radius:16px;padding:14px 16px;margin-bottom:14px;box-shadow:0 6px 24px rgba(15,27,51,.07);border-left:4px solid var(--c2)}
#us-app .dev-sum h2{font-size:15px;font-weight:800;margin-bottom:6px}
#us-app .dev-sum ul{list-style:none;display:flex;flex-direction:column;gap:5px}
#us-app .dev-sum li{font-size:13px;line-height:1.5;color:var(--sub);font-weight:600}
#us-app .dev-sum li b{color:var(--ink)}
#us-app .price-promo{font-size:12px;color:var(--down);font-weight:800;margin-top:3px}
#us-app .tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
#us-app .tag{font-size:11px;font-weight:700;background:var(--bg);border:1px solid var(--line);color:var(--sub);padding:3px 9px;border-radius:999px}
#us-app .tag.ok{background:#eaf4e6;border-color:#bcd9b3;color:var(--down)}
#us-app .tag.warn{background:#fbece7;border-color:#efc2b5;color:var(--warn)}
#us-app .tag.type{background:var(--cream);border-color:var(--line);color:var(--c1)}
#us-app .terms{display:flex;gap:6px;margin-top:12px;flex-wrap:wrap;align-items:center}
#us-app .terms > span{font-size:12px;font-weight:800;color:var(--sub);margin-right:2px}
#us-app .term{border:1.5px solid var(--line);background:#fff;border-radius:9px;padding:4px 10px;font:inherit;font-size:12px;font-weight:800;color:var(--ink);cursor:pointer}
#us-app .term.on{background:var(--c1);border-color:var(--c1);color:#fff}
#us-app .plan-foot{display:flex;align-items:center;gap:8px;margin-top:12px;flex-wrap:wrap}
#us-app .verified{font-size:11.5px;font-weight:700;color:var(--muted);margin-right:auto;display:inline-flex;align-items:center;gap:6px}
#us-app .verified .dot{width:6px;height:6px;box-shadow:none;background:var(--down)}
#us-app .get{border:0;border-radius:11px;cursor:pointer;background:var(--c1);color:#fff;font:inherit;font-weight:800;font-size:13px;padding:10px 16px;text-decoration:none;display:inline-flex;align-items:center;gap:6px}
#us-app .get:hover{opacity:.93}
#us-app .ghost{border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:11px;cursor:pointer;font:inherit;font-weight:700;font-size:13px;padding:9px 13px}
#us-app .ghost:hover{border-color:var(--c2)}
#us-app .ghost[aria-pressed=true]{background:var(--cream);border-color:var(--c1)}
#us-app .empty{padding:30px;text-align:center;color:var(--sub);font-weight:700;font-size:14px}
#us-app .tray{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;z-index:50;background:var(--ink);color:#fff;border-radius:16px;padding:10px 12px 10px 16px;display:flex;align-items:center;gap:12px;box-shadow:0 12px 40px rgba(0,0,0,.3);max-width:calc(100% - 24px)}
#us-app .tray b{font-size:13.5px}
#us-app .tray button{border:0;border-radius:10px;font:inherit;font-weight:800;font-size:13px;padding:8px 13px;cursor:pointer}
#us-app .tray .go{background:#fff;color:var(--c1)}
#us-app .tray .clr{background:transparent;color:#fff;text-decoration:underline}
#us-app .ov{position:fixed;inset:0;background:rgba(8,15,30,.5);z-index:60;display:flex;align-items:center;justify-content:center;padding:16px}
#us-app .modal{background:var(--card);border-radius:20px;width:100%;max-width:760px;max-height:88dvh;overflow:auto;padding:22px;position:relative}
#us-app .modal.sm{max-width:520px}
#us-app .modal h2{font-size:19px;font-weight:800;margin-bottom:4px;padding-right:36px}
#us-app .modal .x{position:absolute;top:14px;right:14px;border:0;background:var(--cream);color:var(--sub);width:32px;height:32px;border-radius:50%;font-size:14px;cursor:pointer}
#us-app .mlist{list-style:none;display:flex;flex-direction:column;gap:7px;margin:12px 0}
#us-app .mlist li{font-size:13.5px;line-height:1.5;padding-left:20px;position:relative}
#us-app .mlist li::before{content:"✓";position:absolute;left:0;color:var(--down);font-weight:800}
#us-app .note{background:var(--bg);border:1px solid var(--line);border-radius:13px;padding:11px 13px;font-size:12.5px;line-height:1.6;color:var(--sub);margin:10px 0}
#us-app table.cmp{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:12px}
#us-app table.cmp th,#us-app table.cmp td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
#us-app table.cmp th[scope=row]{color:var(--sub);font-weight:800;font-size:12px;text-transform:uppercase;letter-spacing:.4px;white-space:nowrap}
#us-app table.cmp thead th{font-weight:800;font-size:14px}
#us-app table.cmp td.best{color:var(--down);font-weight:800}
#us-app .faq{margin-top:26px}
#us-app .faq h2{font-size:20px;font-weight:800;margin-bottom:10px}
#us-app details{background:var(--card);border-radius:14px;padding:13px 16px;margin-bottom:8px;box-shadow:0 3px 12px rgba(15,27,51,.05)}
#us-app summary{font-weight:800;font-size:14.5px;cursor:pointer}
#us-app details p{font-size:13.5px;line-height:1.6;color:var(--sub);margin-top:8px}
#us-app footer{border-top:1px solid var(--line);padding:22px 0 34px;font-size:12px;color:var(--muted);line-height:1.6}
#us-app footer b{color:var(--ink)}
#us-app .splash{min-height:40vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;color:var(--c1);font-weight:700}
#us-app .spin{width:32px;height:32px;border-radius:50%;border:3px solid color-mix(in srgb,var(--c1),transparent 78%);border-top-color:var(--c1);animation:usspin .8s linear infinite}
@keyframes usspin{to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){#us-app .spin{animation-duration:2.4s}}
`


/* US Plan Compare mark: a three-step price ladder (the page ranks plans by
   price per line). Inherits currentColor; the top step takes the accent. */
function UsMark({ size = 22 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="3" y="13" width="5" height="8" rx="1.5" fill="currentColor" />
      <rect x="9.5" y="8.5" width="5" height="12.5" rx="1.5" fill="currentColor" opacity=".72" />
      <rect x="16" y="3" width="5" height="18" rx="1.5" fill="#e8590c" />
    </svg>
  )
}

function Mono({ carrier, size = 40 }) {
  const name = carrier?.name || '?'
  const letters = name.replace(/[^A-Za-z&]/g, ' ').trim().split(/\s+/).map((w) => w[0]).join('').slice(0, 2) || name.slice(0, 2)
  return (
    <span className="mono" aria-hidden="true"
      style={{ background: carrier?.color || '#1d3b72', width: size, height: size, fontSize: Math.round(size * 0.36), borderRadius: Math.round(size * 0.3) }}>
      {letters}
    </span>
  )
}

function useDialog(ref, onClose) {
  useEffect(() => {
    const prev = document.activeElement
    ref.current?.focus({ preventScroll: true })
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
      if (e.key !== 'Tab' || !ref.current) return
      const f = ref.current.querySelectorAll('button,[href],input,select,[tabindex]:not([tabindex="-1"])')
      if (!f.length) return
      const first = f[0], last = f[f.length - 1]
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
    }
    window.addEventListener('keydown', onKey)
    return () => { window.removeEventListener('keydown', onKey); prev?.focus?.({ preventScroll: true }) }
  }, [ref, onClose])
}

function Modal({ title, onClose, small, children }) {
  const ref = useRef(null)
  useDialog(ref, onClose)
  return (
    <div className="ov" onClick={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div className={`modal${small ? ' sm' : ''}`} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={ref}>
        <button className="x" onClick={onClose} aria-label="Close">✕</button>
        {children}
      </div>
    </div>
  )
}

const initParam = (k) => { try { return new URLSearchParams(window.location.search).get(k) } catch { return null } }
const clampLines = (v) => { const n = parseInt(v, 10); return n >= 1 && n <= 5 ? n : 1 }

// Per-line monthly price for `lines` lines (null if the plan can't be priced).
const perLine = (p, lines) => p.price_by_lines?.[String(lines)] ?? null
const ppgbOf = (p, lines) => (p.unlimited || !p.data_gb ? null : perLine(p, lines) / p.data_gb)
// 2-year account cost for `lines` lines. The server's cost_24 (one line, intro
// months then regular price) is used for flat-priced plans with an intro offer;
// a multi-line ladder is priced from the per-line price for that line count.
const cost24Of = (p, lines) => {
  const pl = perLine(p, lines)
  if (pl == null) return null
  if (p.intro_price != null && !p.multi_line && p.cost_24 != null) return p.cost_24 * lines
  return pl * 24 * lines
}

/* ── Phone still being paid off ───────────────────────────────────────────
   The user enters the payments left on a phone they already have, the
   monthly payment, and (optional) a monthly bill credit tied to that phone.
   The balance is owed either way: staying spreads it over the months left,
   leaving usually makes it due at once. What leaving really costs is the
   promo credits that stop, so that is what moves the 2-year cost. */
const toNum = (v) => { const n = parseFloat(String(v).replace(/[^0-9.]/g, '')); return Number.isFinite(n) ? n : 0 }
const parseDevice = (d) => {
  const n = Math.min(Math.round(toNum(d.months)), 48)
  const m = toNum(d.payment)
  if (n <= 0 || m <= 0) return null
  const c = Math.min(toNum(d.credit), m)
  return { carrier: d.carrier, n, m, c, balance: n * m, lost: n * c }
}
// What the phone adds to plan `p`: stay on the same carrier vs switch away.
const deviceImpact = (p, dev) => {
  if (!dev) return null
  if (dev.carrier && p.carrier === dev.carrier) {
    const monthly = dev.m - dev.c
    return { stay: true, monthly, extra24: monthly * Math.min(dev.n, 24) }
  }
  return { stay: false, dueNow: dev.balance, lost: dev.lost, extra24: dev.balance }
}
const cost24WithDevice = (p, lines, dev) => {
  const base = cost24Of(p, lines)
  const imp = deviceImpact(p, dev)
  return base == null || !imp ? base : base + imp.extra24
}

// Inside the MOCA app (/us-plans preview), not the standalone US site or a US
// host: show a way back to the regular dashboard.
const IN_MOCA = !US_STANDALONE && !(typeof window !== 'undefined' && US_HOSTS.includes(window.location.hostname))

export default function UsPlansPage() {
  const [data, setData] = useState(null)
  const [lines, setLines] = useState(() => clampLines(initParam('lines')))
  const [type, setType] = useState(() => (['postpaid', 'prepaid'].includes(initParam('type')) ? initParam('type') : 'all'))
  const [network, setNetwork] = useState(() => (['verizon', 'att', 'tmobile'].includes(initParam('network')) ? initParam('network') : 'all'))
  const [dataMin, setDataMin] = useState('any')
  const [budget, setBudget] = useState('any')
  const [needHotspot, setNeedHotspot] = useState(false)
  const [needPriority, setNeedPriority] = useState(false)
  const [taxesIn, setTaxesIn] = useState(false)
  const [hideBundles, setHideBundles] = useState(false)
  const [picked, setPicked] = useState([])
  const [sort, setSort] = useState('monthly')
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [termPick, setTermPick] = useState({})
  const [compare, setCompare] = useState([])
  const [showCompare, setShowCompare] = useState(false)
  const [details, setDetails] = useState(null)
  const [highlight, setHighlight] = useState(null)
  const [device, setDevice] = useState({ carrier: '', months: '', payment: '', credit: '' })
  const dev = useMemo(() => parseDevice(device), [device])
  const sid = useMemo(() => Math.random().toString(36).slice(2, 12), [])
  const acq = useMemo(() => {
    let ref = ''
    try { ref = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : '' } catch { /* ignore */ }
    return { src: initParam('utm_source') || ref || 'direct', campaign: initParam('utm_campaign') || undefined, referrer: ref || undefined }
  }, [])
  const viewed = useRef(false)

  useEffect(() => {
    let alive = true
    api.getUsCompare()
      .then((d) => { if (alive) setData(d && Array.isArray(d.plans) ? d : { plans: [], carriers: [] }) })
      .catch(() => { if (alive) setData({ plans: [], carriers: [], error: true }) })
    return () => { alive = false }
  }, [])

  useEffect(() => {
    if (viewed.current) return
    viewed.current = true
    api.trackUs({ type: 'page_view', sid, ...acq })
  }, [sid, acq])

  // Standalone full-page experience: LTR English document, own title + SEO head.
  useEffect(() => {
    const html = document.documentElement
    const prev = { dir: html.dir, lang: html.lang, title: document.title }
    html.dir = 'ltr'
    html.lang = 'en'
    document.title = `Compare US Cell Phone Plans - Verizon, AT&T, T-Mobile & MVNOs | ${US_BRAND}`
    const head = document.head
    const set = (sel, make, attr, val) => {
      let el = head.querySelector(sel)
      const made = !el
      const old = el ? el.getAttribute(attr) : null
      if (!el) { el = make(); head.appendChild(el) }
      el.setAttribute(attr, val)
      return () => { if (made) el.remove(); else if (old != null) el.setAttribute(attr, old) }
    }
    const undo = [
      set('link[rel="canonical"]', () => Object.assign(document.createElement('link'), { rel: 'canonical' }), 'href', `${US_SITE_ORIGIN}${US_PAGE_PATH}`),
      set('meta[name="description"]', () => { const m = document.createElement('meta'); m.setAttribute('name', 'description'); return m }, 'content',
        'Free, independent comparison of US cell phone plans: Verizon, AT&T, T-Mobile, Mint, Visible, Google Fi and more. Price per line by number of lines, 2-year cost, priority data and hotspot, verified against each carrier\'s site.'),
    ]
    return () => { undo.forEach((f) => f()); html.dir = prev.dir; html.lang = prev.lang; document.title = prev.title }
  }, [])

  // Keep the shareable choices in the URL.
  useEffect(() => {
    try {
      const u = new URL(window.location.href)
      const s = u.searchParams
      lines > 1 ? s.set('lines', String(lines)) : s.delete('lines')
      type !== 'all' ? s.set('type', type) : s.delete('type')
      network !== 'all' ? s.set('network', network) : s.delete('network')
      window.history.replaceState(null, '', u.pathname + (s.toString() ? `?${s}` : '') + u.hash)
    } catch { /* ignore */ }
  }, [lines, type, network])

  const carriersById = useMemo(() => Object.fromEntries((data?.carriers || []).map((c) => [c.id, c])), [data])

  // Collapse term variants (Mint 3/6/12 months) into one card; the card shows
  // the term the user picked, else the cheapest monthly-equivalent.
  const groups = useMemo(() => {
    const m = new Map()
    for (const p of data?.plans || []) {
      const key = p.group ? `${p.carrier}|${p.group}` : p.id
      if (!m.has(key)) m.set(key, [])
      m.get(key).push(p)
    }
    return [...m.entries()].map(([key, rows]) => {
      rows.sort((a, b) => (a.term_months || 1) - (b.term_months || 1))
      return { key, rows }
    })
  }, [data])

  const pickRow = useCallback((g) => {
    const chosen = termPick[g.key]
    if (chosen) return g.rows.find((r) => r.id === chosen) || g.rows[0]
    return g.rows.reduce((best, r) => ((perLine(r, lines) ?? Infinity) < (perLine(best, lines) ?? Infinity) ? r : best), g.rows[0])
  }, [termPick, lines])

  const passes = useCallback((p) => {
    if (type !== 'all' && p.plan_type !== type) return false
    if (network !== 'all' && p.network !== network && p.network !== 'multi') return false
    if (dataMin === 'unl' && !p.unlimited) return false
    if ((dataMin === '5' || dataMin === '15') && !p.unlimited && (p.data_gb || 0) < +dataMin) return false
    // A line count the carrier doesn't publish keeps the plan listed (sorted
    // last, "not published"), except under a price filter it can't satisfy.
    const pl = perLine(p, lines)
    if (budget !== 'any' && (pl == null || pl > +budget)) return false
    if (needHotspot && !(p.hotspot_gb === 'unlimited' || p.hotspot_gb > 0)) return false
    if (needPriority && p.priority_data_gb !== 'unlimited') return false
    if (taxesIn && !p.taxes_included) return false
    if (hideBundles && p.requires) return false
    if (picked.length && !picked.includes(p.carrier)) return false
    return true
  }, [type, network, dataMin, budget, lines, needHotspot, needPriority, taxesIn, hideBundles, picked])

  const visible = useMemo(() => {
    const items = groups
      .map((g) => ({ g, p: pickRow(g) }))
      .filter(({ g, p }) => passes(p) || g.rows.some(passes))
      .map(({ g, p }) => ({ g, p: passes(p) ? p : g.rows.find(passes) }))
    const key = {
      monthly: ({ p }) => perLine(p, lines),
      cost24: ({ p }) => cost24WithDevice(p, lines, dev),
      data: ({ p }) => -(p.unlimited ? 1e9 : p.data_gb || 0),
      ppgb: ({ p }) => ppgbOf(p, lines) ?? 1e9,
    }[sort]
    return items.sort((a, b) => (key(a) ?? 1e9) - (key(b) ?? 1e9) || (perLine(a.p, lines) ?? 1e9) - (perLine(b.p, lines) ?? 1e9))
  }, [groups, pickRow, passes, sort, lines, dev])

  const topPicks = useMemo(() => {
    const all = visible.map((v) => v.p)
    const byPrice = (arr) => arr.filter((p) => perLine(p, lines) != null).sort((a, b) => perLine(a, lines) - perLine(b, lines))[0]
    return [
      { label: 'Lowest price', p: byPrice(all) },
      { label: 'Cheapest unlimited', p: byPrice(all.filter((p) => p.unlimited)) },
      { label: 'Cheapest always-priority', p: byPrice(all.filter((p) => p.priority_data_gb === 'unlimited')) },
    ].filter((x) => x.p)
  }, [visible, lines])

  const resetFilters = () => {
    setType('all'); setNetwork('all'); setDataMin('any'); setBudget('any'); setNeedHotspot(false)
    setNeedPriority(false); setTaxesIn(false); setHideBundles(false); setPicked([])
  }

  const pickLines = (n) => {
    setLines(n)
    api.trackUs({ type: 'lines_pick', sid, lines: n, ...acq })
  }

  const clickOut = (p) => {
    api.trackUs({ type: 'carrier_click', sid, carrier: p.carrier, plan: p.plan_name, lines, ...acq })
  }

  const toggleCompare = (id) => setCompare((c) => (c.includes(id) ? c.filter((x) => x !== id) : c.length >= 3 ? c : [...c, id]))

  const jumpTo = (p) => {
    const el = document.getElementById(`plan-${p.id}`)
    if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); setHighlight(p.id); setTimeout(() => setHighlight(null), 1600) }
  }

  const planCount = data?.plans?.length || 0
  const carrierCount = data?.carriers?.length || 0
  const activeFilters = [type !== 'all', network !== 'all', dataMin !== 'any', budget !== 'any', needHotspot, needPriority, taxesIn, hideBundles, picked.length > 0].filter(Boolean).length
  const compareRows = compare.map((id) => (data?.plans || []).find((p) => p.id === id)).filter(Boolean)

  return (
    <div id="us-app">
      <style>{CSS}</style>
      <a className="skip" href="#plans">Skip to plans</a>
      <header className="hero">
        <div className="wrap">
          <div className="top">
            <span className="brand">
              <span className="bolt"><UsMark size={22} /></span>
              <span>
                <span className="brand-name" style={{ display: 'block' }}>{US_BRAND}</span>
                <span className="brand-tag" style={{ display: 'block' }}>PHONE PLANS BY THE LINE</span>
              </span>
            </span>
            {IN_MOCA && (
              <a className="back-dash" href="/home"><span aria-hidden="true">←</span> Back to dashboard</a>
            )}
          </div>
          <h1>Compare every major US phone plan, by the line.</h1>
          <p className="lead">Verizon, AT&T, T-Mobile and the carriers that run on their networks, side by side. Pick how many lines you need and see the real monthly price, the 2-year cost and what slows you down.</p>
          <div className="stats">
            {data && !data.error && <span className="stat"><span className="dot" aria-hidden="true" />{planCount} plans from {carrierCount} carriers</span>}
            {data?.verified_at && <span className="stat">Prices checked {fmtDate(data.verified_at)}</span>}
            <span className="stat">Free, no sign-up</span>
          </div>
        </div>
      </header>

      <div className="wrap layout">
        <aside className="side" aria-label="Filters">
          <BillCard plans={data?.plans || []} carriers={data?.carriers || []} carriersById={carriersById}
            onApply={({ lines: n, dataPerLine }) => {
              pickLines(n)
              setDataMin(dataPerLine >= 15 ? '15' : dataPerLine >= 5 ? '5' : 'any')
              setSort('cost24')
              document.getElementById('plans')?.focus()
            }} />
          <div className="card">
            <div className="q" id="lines-q">How many lines?</div>
            <div className="seg lines" role="group" aria-labelledby="lines-q">
              {LINE_OPTIONS.map((n) => (
                <button key={n} className={`chip${lines === n ? ' on' : ''}`} aria-pressed={lines === n} onClick={() => pickLines(n)}>{n}</button>
              ))}
            </div>
            <div className="q" id="type-q">Plan type</div>
            <div className="seg" role="group" aria-labelledby="type-q">
              {TYPE_OPTIONS.map((o) => (
                <button key={o.id} className={`chip${type === o.id ? ' on' : ''}`} aria-pressed={type === o.id} onClick={() => setType(o.id)}>{o.label}</button>
              ))}
            </div>
            <button className="filters-toggle" style={{ marginTop: 14 }} aria-expanded={filtersOpen} onClick={() => setFiltersOpen((v) => !v)}>
              <span>More filters{activeFilters ? ` (${activeFilters})` : ''}</span><span aria-hidden="true">{filtersOpen ? '▲' : '▼'}</span>
            </button>
            <div className="more-filters" data-open={filtersOpen}>
              <div className="q" id="net-q">Network</div>
              <div className="seg" role="group" aria-labelledby="net-q">
                {NETWORK_OPTIONS.map((o) => (
                  <button key={o.id} className={`chip${network === o.id ? ' on' : ''}`} aria-pressed={network === o.id} onClick={() => setNetwork(o.id)}>{o.label}</button>
                ))}
              </div>
              <div className="q" id="data-q">Data per line</div>
              <div className="seg" role="group" aria-labelledby="data-q">
                {DATA_OPTIONS.map((o) => (
                  <button key={o.id} className={`chip${dataMin === o.id ? ' on' : ''}`} aria-pressed={dataMin === o.id} onClick={() => setDataMin(o.id)}>{o.label}</button>
                ))}
              </div>
              <div className="q" id="budget-q">Price per line</div>
              <div className="seg" role="group" aria-labelledby="budget-q">
                {BUDGET_OPTIONS.map((o) => (
                  <button key={o.id} className={`chip${budget === o.id ? ' on' : ''}`} aria-pressed={budget === o.id} onClick={() => setBudget(o.id)}>{o.label}</button>
                ))}
              </div>
              <div className="q">Must have</div>
              <label className="toggle"><input type="checkbox" checked={needHotspot} onChange={(e) => setNeedHotspot(e.target.checked)} />Hotspot included</label>
              <label className="toggle"><input type="checkbox" checked={needPriority} onChange={(e) => setNeedPriority(e.target.checked)} />Never deprioritized</label>
              <label className="toggle"><input type="checkbox" checked={taxesIn} onChange={(e) => setTaxesIn(e.target.checked)} />Taxes and fees included</label>
              <label className="toggle"><input type="checkbox" checked={hideBundles} onChange={(e) => setHideBundles(e.target.checked)} />No home-internet requirement</label>
              {(data?.carriers || []).length > 0 && (
                <>
                  <div className="q" id="car-q">Carriers</div>
                  <div className="carriers" role="group" aria-labelledby="car-q">
                    {data.carriers.map((c) => {
                      const on = picked.includes(c.id)
                      return (
                        <button key={c.id} className={`cpick${on ? ' on' : ''}`} aria-pressed={on}
                          onClick={() => setPicked((x) => (on ? x.filter((y) => y !== c.id) : [...x, c.id]))}>
                          <Mono carrier={c} size={20} />{c.name}
                        </button>
                      )
                    })}
                  </div>
                </>
              )}
              {activeFilters > 0 && <button className="reset" onClick={resetFilters}>Clear all filters</button>}
            </div>
          </div>
          <CoverageCard carriers={data?.carriers || []} carriersById={carriersById}
            onNetwork={(n) => { setNetwork(n); setFiltersOpen(true); document.getElementById('plans')?.focus() }} />
          <DeviceCard device={device} setDevice={setDevice} dev={dev} carriers={data?.carriers || []} />
        </aside>

        <main id="plans" tabIndex={-1}>
          {data === null && <div className="splash" role="status"><div className="spin" />Loading plans...</div>}
          {data?.error && <div className="card empty" role="alert">We could not load the plans right now. Please try again in a minute.</div>}
          {data && !data.error && (
            <>
              {topPicks.length > 0 && (
                <div className="picks">
                  {topPicks.map(({ label, p }) => (
                    <button key={label} className="pick" onClick={() => jumpTo(p)}>
                      <span className="lbl">{label}</span>
                      <span className="who">{carriersById[p.carrier]?.name}</span>
                      <span className="what">{p.group || p.plan_name} · {dataLabel(p)}</span>
                      <span className="pr">{money(perLine(p, lines))}<small>/line/mo{lines > 1 ? ` · ${money(perLine(p, lines) * lines)} total` : ''}</small></span>
                      {p.intro_price != null && p.regular_price != null && (
                        <span className="what">Intro price, then {money(p.regular_price)}/mo after {p.intro_months} mo</span>
                      )}
                    </button>
                  ))}
                </div>
              )}
              {dev && <DeviceSummary dev={dev} carrier={carriersById[dev.carrier]} />}
              <div className="list-head">
                <span className="count" role="status" aria-live="polite">{visible.length} {visible.length === 1 ? 'plan' : 'plans'} for {lines} {lines === 1 ? 'line' : 'lines'}</span>
                <label>
                  <span style={SR}>Sort plans</span>
                  <select className="sort" value={sort} onChange={(e) => setSort(e.target.value)}>
                    {SORTS.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
                  </select>
                </label>
              </div>
              {visible.length === 0 && (
                <div className="card empty">No plan matches all of these filters. <button className="reset" onClick={resetFilters}>Clear filters</button></div>
              )}
              {visible.map(({ g, p }) => (
                <PlanRow key={g.key} g={g} p={p} carrier={carriersById[p.carrier]} lines={lines} dev={dev}
                  selected={compare.includes(p.id)} highlighted={highlight === p.id}
                  onTerm={(id) => setTermPick((t) => ({ ...t, [g.key]: id }))}
                  onCompare={() => toggleCompare(p.id)} compareFull={compare.length >= 3}
                  onDetails={() => setDetails(p)} onClickOut={() => clickOut(p)} />
              ))}
              <p style={{ fontSize: 12, color: 'var(--muted)', marginTop: 10, lineHeight: 1.6 }}>
                Prices are per line per month with AutoPay where offered, before taxes and fees unless marked "Taxes included".
                {dev ? 'The 2-year cost includes the phone you are paying off (see above). ' : 'Device payments, activation fees and limited-time promos are not included. '}
                {dev ? 'Activation fees and limited-time promos are not included.' : ''}
              </p>
            </>
          )}

          <section className="faq" aria-labelledby="faq-h">
            <h2 id="faq-h">Good to know</h2>
            {FAQ.map(([q, a]) => (
              <details key={q}><summary>{q}</summary><p>{a}</p></details>
            ))}
          </section>
        </main>
      </div>

      <footer>
        <div className="wrap">
          <b>{US_BRAND}</b> is an independent price comparison and is not affiliated with or endorsed by any carrier. Carrier names are trademarks of their owners and are used only to identify their plans.
          Always confirm the final price, coverage and terms on the carrier&apos;s website before you buy.
          {/* Legal pages exist only on the standalone US site (us-site/public);
              the in-app /us-plans preview has no US versions to link to. */}
          {US_STANDALONE && (
            <div style={{ marginTop: 8 }}>
              <a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Use</a> · <a href="mailto:privacy@usplancompare.com">Contact</a>
            </div>
          )}
        </div>
      </footer>

      {compare.length > 0 && !showCompare && (
        <div className="tray" role="region" aria-label="Plan comparison">
          <b>{compare.length} of 3 selected</b>
          <button className="go" disabled={compare.length < 2} onClick={() => setShowCompare(true)}>
            {compare.length < 2 ? 'Pick one more' : 'Compare'}
          </button>
          <button className="clr" onClick={() => setCompare([])}>Clear</button>
        </div>
      )}
      {showCompare && compareRows.length > 0 && (
        <CompareModal rows={compareRows} carriersById={carriersById} lines={lines} dev={dev} onClose={() => setShowCompare(false)} />
      )}
      {details && (
        <DetailsModal p={details} carrier={carriersById[details.carrier]} lines={lines} networks={data?.networks || {}}
          onClose={() => setDetails(null)} onClickOut={() => clickOut(details)} />
      )}
    </div>
  )
}

/* ── Coverage check by ZIP + carrier ──────────────────────────────────────
   POST /api/us/coverage returns, per network, the % of the ZIP area with 4G LTE
   and 5G coverage, from the FCC National Broadband Map (the carriers' own
   modelled outdoor coverage, rolled up to Census ZIP areas offline by
   scripts/build_us_coverage.py). An MVNO / prepaid brand inherits its host
   network's figure. When there is no figure (PO-box ZIP, data not built yet,
   API down) the card still names the network and links the official maps,
   which take no ZIP in the URL (tested 2026-12-03), so the ZIP can be copied. */
const NETWORK_MAPS = {
  verizon: { name: 'Verizon', url: 'https://www.verizon.com/coverage-map/' },
  att: { name: 'AT&T', url: 'https://www.att.com/maps/wireless-coverage.html' },
  tmobile: { name: 'T-Mobile', url: 'https://www.t-mobile.com/coverage/coverage-map' },
}
const FCC_MAP = 'https://broadbandmap.fcc.gov/home'
const networksFor = (carrier) => {
  if (!carrier) return ['verizon', 'att', 'tmobile']
  if (carrier.network === 'boost') return ['att']
  return NETWORK_MAPS[carrier.network] ? [carrier.network] : ['verizon', 'att', 'tmobile']
}
const ALT_MARGIN = 10 // points of 4G coverage before another network is suggested
const verdict = (pct) => {
  if (pct == null) return null
  if (pct >= 90) return { label: 'Strong', cls: 'ok' }
  if (pct >= 60) return { label: 'Good', cls: 'ok' }
  if (pct >= 25) return { label: 'Patchy', cls: 'mid' }
  return { label: 'Limited', cls: 'low' }
}

function CovBar({ label, pct }) {
  return (
    <div className="cov-bar">
      <span className="cov-bar-l">{label}</span>
      <span className="cov-track" aria-hidden="true"><span style={{ width: `${Math.max(0, Math.min(100, pct ?? 0))}%` }} /></span>
      <span className="cov-bar-v">{pct == null ? '-' : `${pct}%`}</span>
    </div>
  )
}

function CoverageCard({ carriers, carriersById, onNetwork }) {
  const [open, setOpen] = useState(false)
  const [zip, setZip] = useState('')
  const [cid, setCid] = useState('')
  const [result, setResult] = useState(null)
  const [copied, setCopied] = useState(false)
  const reqId = useRef(0)
  const valid = /^\d{5}$/.test(zip)
  const check = async (e) => {
    e.preventDefault()
    if (!valid) return
    const id = ++reqId.current
    const base = { zip, carrier: carriersById[cid] || null }
    setResult({ ...base, loading: true })
    setCopied(false)
    let cov = null, reason = 'error'
    try {
      const r = await api.getUsCoverage(zip)
      if (r.ok) cov = r.data
      else reason = r.data?.reason || 'error'
    } catch { /* network error: links only */ }
    if (id === reqId.current) setResult({ ...base, cov, reason })
  }
  const copyZip = async () => {
    try { await navigator.clipboard.writeText(result.zip); setCopied(true) } catch { setCopied(false) }
  }
  const c = result?.carrier
  const nets = result ? networksFor(c) : []
  const cov = result?.cov
  // "Best here" = highest 4G share, 5G breaks a tie; a full tie marks nobody.
  const score = (n) => (cov?.networks[n]?.['4g'] ?? -1) * 1000 + (cov?.networks[n]?.['5g'] ?? -1)
  const ranked = cov && nets.length > 1 ? [...nets].sort((a, b) => score(b) - score(a)) : []
  const best = ranked.length > 1 && score(ranked[0]) > score(ranked[1]) ? ranked[0] : null
  const showNet = nets.length === 1 ? nets[0] : best
  // One network shown (a single-network carrier): name another network that
  // covers clearly more of this ZIP (4G, >= ALT_MARGIN points), so a pick on
  // the weakest network here does not go unnoticed.
  const own4g = nets.length === 1 ? cov?.networks[nets[0]]?.['4g'] : null
  const alt = own4g == null ? null : ['verizon', 'att', 'tmobile']
    .filter((n) => n !== nets[0] && (cov.networks[n]?.['4g'] ?? -1) - own4g >= ALT_MARGIN)
    .sort((a, b) => score(b) - score(a))[0] || null
  return (
    <div className="card">
      <button className="dev-toggle" aria-expanded={open} aria-controls="cov-panel" onClick={() => setOpen((v) => !v)}>
        <span>Check coverage at your ZIP</span><span aria-hidden="true">{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <form id="cov-panel" onSubmit={check} noValidate>
          <div className="row2">
            <label className="field">ZIP code
              <input inputMode="numeric" autoComplete="postal-code" maxLength={5} placeholder="e.g. 10001" value={zip}
                aria-invalid={zip.length > 0 && !valid}
                onChange={(e) => { setZip(e.target.value.replace(/\D/g, '').slice(0, 5)); setResult(null) }} />
            </label>
            <label className="field">Carrier
              <select value={cid} onChange={(e) => { setCid(e.target.value); setResult(null) }}>
                <option value="">All networks</option>
                {carriers.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            </label>
          </div>
          {zip.length > 0 && !valid && <p className="cov-err">Enter a 5-digit ZIP code.</p>}
          <button className="get" type="submit" disabled={!valid || result?.loading} style={{ marginTop: 10, width: '100%', justifyContent: 'center' }}>
            {result?.loading ? 'Checking...' : 'Check coverage'}
          </button>
          {result && !result.loading && (
            <div className="cov-res" role="status">
              <p className="cov-net">
                {!c && <>Coverage in ZIP <b>{result.zip}</b> on the three networks every carrier here uses:</>}
                {c && c.network === 'multi' && <><b>{c.name}</b> lets you pick between networks. ZIP <b>{result.zip}</b>:</>}
                {c && c.network === 'boost' && <><b>{c.name}</b> runs its own network and roams on AT&amp;T. AT&amp;T in ZIP <b>{result.zip}</b>, then confirm on Boost&apos;s site:</>}
                {c && NETWORK_MAPS[c.network] && <><b>{c.name}</b> runs on the <b>{NETWORK_MAPS[c.network].name}</b> network. Coverage in ZIP <b>{result.zip}</b>:</>}
              </p>
              {cov && (
                <div className="cov-nets">
                  {nets.map((n) => {
                    const v = cov.networks[n] || {}
                    const vd = verdict(v['4g'])
                    return (
                      <div key={n} className={`cov-row${n === best ? ' best' : ''}`}>
                        <div className="cov-row-h">
                          <b>{NETWORK_MAPS[n].name}</b>
                          {vd && <span className={`cov-vd ${vd.cls}`}>{vd.label}</span>}
                          {n === best && <span className="cov-vd best">Best here</span>}
                        </div>
                        <CovBar label="4G LTE" pct={v['4g']} />
                        <CovBar label="5G" pct={v['5g']} />
                      </div>
                    )
                  })}
                  {alt && (
                    <p className="cov-alt">
                      <b>{NETWORK_MAPS[alt].name}</b> covers more of this ZIP: {cov.networks[alt]['4g']}% with 4G LTE
                      {cov.networks[alt]['5g'] != null ? ` and ${cov.networks[alt]['5g']}% with 5G` : ''}.{' '}
                      <button type="button" className="linkish" onClick={() => onNetwork(alt)}>Show {NETWORK_MAPS[alt].name}-network plans</button>
                    </p>
                  )}
                  <p className="cov-note">
                    % of the ZIP area with outdoor coverage, from the carriers&apos; own maps filed with the FCC
                    {cov.as_of ? ` (data as of ${fmtDate(cov.as_of)})` : ''}. Indoors and in buildings the signal can be weaker.
                    {c && c.kind !== 'major' ? ' Prepaid and MVNO lines use the same towers, but may not get every 5G band and can be slowed first when a tower is busy.' : ''}
                  </p>
                </div>
              )}
              {!cov && (
                <p className="cov-note">
                  {result.reason === 'no_zip_area'
                    ? 'We have no coverage figures for this ZIP (PO-box and some business ZIPs have no mapped area). Check the official maps below.'
                    : 'Coverage figures are not available right now. Check the official maps below.'}
                </p>
              )}
              <div className="cov-links">
                {nets.map((n) => (
                  <a key={n} className="ghost" href={NETWORK_MAPS[n].url} target="_blank" rel="noopener noreferrer nofollow">
                    {NETWORK_MAPS[n].name} map <span aria-hidden="true">↗</span><span style={SR}>(opens in a new tab)</span>
                  </a>
                ))}
                <a className="ghost" href={FCC_MAP} target="_blank" rel="noopener noreferrer nofollow">
                  FCC map <span aria-hidden="true">↗</span><span style={SR}>(opens in a new tab)</span>
                </a>
              </div>
              <div className="cov-links">
                <button type="button" className="ghost" onClick={copyZip}>{copied ? '✓ ZIP copied' : `Copy ZIP ${result.zip}`}</button>
                {showNet && (
                  <button type="button" className="ghost" onClick={() => onNetwork(showNet)}>Show {NETWORK_MAPS[showNet].name}-network plans</button>
                )}
              </div>
              {!cov && <p className="cov-note">The maps don&apos;t take a ZIP in the link, so paste it into their search box.</p>}
            </div>
          )}
        </form>
      )}
    </div>
  )
}

/* ── Check your bill ──────────────────────────────────────────────────────
   The user drops their bill PDF; pdf.js reads it IN THE BROWSER (lazy-loaded,
   nothing is uploaded) and usBillParser fills in carrier, lines, monthly
   charges, phone payments, taxes and data used. Every field stays editable,
   and the same form works with no PDF at all. What they pay for service
   (charges - phone payments - taxes, since catalog prices are before taxes)
   is compared with the 2-year average monthly cost of every plan with enough
   data for that many lines. */
const EMPTY_BILL = { carrier: '', lines: '', total: '', device: '', taxes: '', dataGb: '' }
const fmtField = (v) => (v == null ? '' : String(v))

function billCompare(bill, plans, carriersById) {
  const lines = Math.round(toNum(bill.lines))
  const total = toNum(bill.total)
  if (!lines || !total) return null
  const linesUsed = Math.min(Math.max(lines, 1), 5)
  const service = Math.max(total - toNum(bill.device) - toNum(bill.taxes), 0)
  const dataPerLine = toNum(bill.dataGb) ? toNum(bill.dataGb) / lines : 0
  const need = dataPerLine ? dataPerLine * 1.2 : 0 // 20% headroom
  const best = new Map()
  for (const p of plans) {
    const c24 = cost24Of(p, linesUsed)
    if (c24 == null) continue
    if (need && !p.unlimited && !(p.data_gb >= need)) continue
    const monthly = c24 / 24
    const key = p.group ? `${p.carrier}|${p.group}` : p.id
    if (!best.has(key) || monthly < best.get(key).monthly) best.set(key, { p, monthly })
  }
  const ranked = [...best.values()].sort((a, b) => a.monthly - b.monthly)
  const curNet = carriersById[bill.carrier]?.network
  const cheaper = ranked.filter((r) => r.monthly < service - 0.5) // must beat the bill by more than 50 cents
  const netOf = (p) => p.network || carriersById[p.carrier]?.network
  const sameNet = curNet ? cheaper.find((r) => netOf(r.p) === curNet && r.p.carrier !== bill.carrier) || null : null
  const top = cheaper.slice(0, 3)
  if (sameNet && !top.includes(sameNet)) top.push(sameNet)
  return { lines, linesUsed, service, dataPerLine, top, sameNet }
}

function BillCard({ plans, carriers, carriersById, onApply }) {
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState('idle') // idle | reading | read | error
  const [msg, setMsg] = useState('')
  const [found, setFound] = useState([])
  const [bill, setBill] = useState(EMPTY_BILL)
  const fileRef = useRef(null)
  const set = (k) => (e) => setBill((b) => ({ ...b, [k]: e.target.value }))
  const res = useMemo(() => billCompare(bill, plans, carriersById), [bill, plans, carriersById])

  const readFile = async (file) => {
    if (!file) return
    if (file.type && file.type !== 'application/pdf' && !/\.pdf$/i.test(file.name)) {
      setStatus('error'); setMsg('Please choose a PDF file.'); return
    }
    setStatus('reading'); setMsg('')
    try {
      const { extractPdfText, parseBillText } = await import('../lib/usBillParser')
      const text = await extractPdfText(file)
      if (text.replace(/\s/g, '').length < 40) {
        setStatus('error'); setMsg('This PDF has no readable text (it may be a scan or a photo). Type the numbers below instead.'); return
      }
      const r = parseBillText(text)
      if (r.kind === 'home') {
        setBill(EMPTY_BILL); setFound([]); setStatus('error')
        setMsg('This looks like a home internet, TV or home phone bill, not a cell phone bill. Cable companies such as Xfinity and Spectrum send the mobile bill separately (download it from your mobile account), or type the numbers below.')
        return
      }
      if (r.kind === 'other') {
        setBill(EMPTY_BILL); setFound([]); setStatus('error')
        setMsg('This does not look like a bill: we found no amount due. Upload the monthly statement from your carrier account (not a price list or an agreement), or type the numbers below.')
        return
      }
      setBill({
        carrier: r.carrier && carriersById[r.carrier] ? r.carrier : '',
        lines: fmtField(r.lines), total: fmtField(r.total), device: fmtField(r.device),
        taxes: fmtField(r.taxes), dataGb: fmtField(r.dataGb),
      })
      setFound(r.found)
      setStatus('read')
      setMsg(r.found.length
        ? 'We filled in what we could read (marked ✓). Check every number against your bill.'
        : 'We could not find the numbers in this bill. Type them in below.')
    } catch (e) {
      // the reason only (never the bill's content), for support
      console.warn('Bill reader failed:', e?.name, e?.message)
      setStatus('error')
      setMsg(e?.name === 'PasswordException'
        ? 'This PDF is password-protected. Save a copy without a password, or type the numbers below.'
        : 'We could not read this PDF. Type the numbers below instead.')
    } finally {
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const clear = () => { setBill(EMPTY_BILL); setFound([]); setStatus('idle'); setMsg('') }
  const mark = (k) => (found.includes(k) ? ' ✓' : '')
  const curName = carriersById[bill.carrier]?.name

  return (
    <div className="card bill">
      <button className="dev-toggle" aria-expanded={open} aria-controls="bill-panel" onClick={() => setOpen((v) => !v)}>
        <span>Paying too much? Check your bill</span><span aria-hidden="true">{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <div id="bill-panel">
          <label className="drop"
            onDragOver={(e) => { e.preventDefault() }}
            onDrop={(e) => { e.preventDefault(); readFile(e.dataTransfer.files?.[0]) }}>
            <input ref={fileRef} type="file" accept="application/pdf,.pdf" style={SR} onChange={(e) => readFile(e.target.files?.[0])} />
            <b>{status === 'reading' ? 'Reading your bill...' : 'Upload your bill (PDF)'}</b>
            <span>Read on your device only. Nothing is uploaded or saved.</span>
          </label>
          {msg && <p className={`bill-msg${status === 'error' ? ' err' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{msg}</p>}
          <label className="field">Carrier{mark('carrier')}
            <select value={bill.carrier} onChange={set('carrier')}>
              <option value="">Not sure / other</option>
              {carriers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <div className="row2">
            <label className="field">Lines{mark('lines')}
              <input type="number" inputMode="numeric" min="1" max="12" step="1" placeholder="e.g. 2" value={bill.lines} onChange={set('lines')} />
            </label>
            <label className="field">Monthly charges ($){mark('total')}
              <input type="number" inputMode="decimal" min="0" step="0.01" placeholder="e.g. 160" value={bill.total} onChange={set('total')} />
            </label>
          </div>
          <div className="row2">
            <label className="field">Phone payments ($){mark('device')}
              <input type="number" inputMode="decimal" min="0" step="0.01" placeholder="0" value={bill.device} onChange={set('device')} />
            </label>
            <label className="field">Taxes and fees ($){mark('taxes')}
              <input type="number" inputMode="decimal" min="0" step="0.01" placeholder="0" value={bill.taxes} onChange={set('taxes')} />
            </label>
          </div>
          <label className="field">Data used, all lines (GB){mark('dataGb')}
            <small>Optional. Plans with less data than you use are left out.</small>
            <input type="number" inputMode="decimal" min="0" step="0.1" placeholder="e.g. 20" value={bill.dataGb} onChange={set('dataGb')} />
          </label>

          {res && (
            <div className="bill-res" role="status" aria-live="polite">
              <p className="now">You pay about <b>{money(res.service)}/mo</b> for service{res.lines > 1 ? ` (${money(res.service / res.lines)} a line)` : ''}, after taking out taxes and phone payments.</p>
              {res.lines > 5 && <p className="note">Plans here are priced for up to 5 lines, so the comparison uses 5.</p>}
              {res.top.length === 0 ? (
                <p className="note">Nothing in our list beats that for {res.linesUsed} {res.linesUsed === 1 ? 'line' : 'lines'}{res.dataPerLine ? ' with the data you use' : ''}. You already have a good deal.</p>
              ) : (
                <ul>
                  {res.top.map(({ p, monthly }) => (
                    <li key={p.id}>
                      <Mono carrier={carriersById[p.carrier]} size={26} />
                      <span className="who"><b>{carriersById[p.carrier]?.name}</b> {p.group || p.plan_name}
                        <small>{dataLabel(p)} · {money(monthly)}/mo{res.sameNet && p === res.sameNet.p ? ` · same network as ${curName}` : ''}</small>
                      </span>
                      <span className="save">Save {money((res.service - monthly) * 12, { cents: false })}<small>/yr</small></span>
                    </li>
                  ))}
                </ul>
              )}
              {res.top.length > 0 && (
                <button className="apply" onClick={() => onApply({ lines: res.linesUsed, dataPerLine: res.dataPerLine })}>
                  Show plans for {res.linesUsed} {res.linesUsed === 1 ? 'line' : 'lines'}
                </button>
              )}
              <p className="note">Plan cost is the 2-year average per month, before taxes. Promos on your current bill, phone payoffs and switching costs are not included.</p>
            </div>
          )}
          {(status !== 'idle' || Object.values(bill).some(Boolean)) && <button className="reset" onClick={clear}>Clear</button>}
        </div>
      )}
    </div>
  )
}

function DeviceCard({ device, setDevice, dev, carriers }) {
  const [open, setOpen] = useState(false)
  const set = (k) => (e) => setDevice((d) => ({ ...d, [k]: e.target.value }))
  const clear = () => setDevice({ carrier: '', months: '', payment: '', credit: '' })
  return (
    <div className="card">
      <button className="dev-toggle" aria-expanded={open} aria-controls="dev-panel" onClick={() => setOpen((v) => !v)}>
        <span>Still paying off a phone?{dev ? ' ✓' : ''}</span><span aria-hidden="true">{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <div id="dev-panel">
          <p style={{ fontSize: 12.5, color: 'var(--sub)', lineHeight: 1.5, marginTop: 10 }}>
            Add the payments left on the phone you have now, and every plan shows what staying or switching costs you.
          </p>
          <label className="field">Your carrier now
            <select value={device.carrier} onChange={set('carrier')}>
              <option value="">Another carrier</option>
              {carriers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <div className="row2">
            <label className="field">Payments left
              <input type="number" inputMode="numeric" min="1" max="48" step="1" placeholder="e.g. 14" value={device.months} onChange={set('months')} />
            </label>
            <label className="field">Each payment ($)
              <input type="number" inputMode="decimal" min="0" step="0.01" placeholder="e.g. 27.78" value={device.payment} onChange={set('payment')} />
            </label>
          </div>
          <label className="field">Monthly bill credit on that phone ($)
            <small>Optional. A promo credit (often on &quot;free phone&quot; deals) that stops if you leave.</small>
            <input type="number" inputMode="decimal" min="0" step="0.01" placeholder="0" value={device.credit} onChange={set('credit')} />
          </label>
          {dev && (
            <p style={{ fontSize: 12.5, fontWeight: 800, color: 'var(--c1)', marginTop: 10 }} role="status">
              Balance left: {money(dev.balance)}
            </p>
          )}
          {(device.months || device.payment || device.credit || device.carrier) && (
            <button className="reset" onClick={clear}>Clear phone details</button>
          )}
        </div>
      )}
    </div>
  )
}

function DeviceSummary({ dev, carrier }) {
  const name = carrier?.name
  return (
    <section className="dev-sum" aria-labelledby="dev-sum-h">
      <h2 id="dev-sum-h">Your phone: {money(dev.balance)} left ({dev.n} × {money(dev.m)})</h2>
      <ul>
        {name && (
          <li><b>Staying with {name}:</b> keep paying {money(dev.m - dev.c)}/mo for {dev.n} more {dev.n === 1 ? 'month' : 'months'}{dev.c > 0 ? ` (after the ${money(dev.c)} credit)` : ''}.</li>
        )}
        <li><b>Switching{name ? ` from ${name}` : ''}:</b> the {money(dev.balance)} balance usually becomes due at once{dev.lost > 0 ? `, and ${money(dev.lost)} of remaining bill credits stop` : ''}. You owe the balance either way, so the 2-year costs below add it to every plan.</li>
        <li>The phone has to be paid off and unlocked before it works on another carrier. Some carriers pay off your old phone when you switch; check their current offer.</li>
      </ul>
    </section>
  )
}

function PriceBlock({ p, lines, dev }) {
  const imp = deviceImpact(p, dev)
  const pl = perLine(p, lines)
  if (pl == null) {
    const one = perLine(p, 1)
    return (
      <div className="price">
        <div className="price-sub" style={{ fontSize: 13, whiteSpace: 'normal', maxWidth: 160 }}>Price for {lines} lines not published</div>
        {one != null && <div className="price-sub">From {money(one)}/mo for 1 line</div>}
      </div>
    )
  }
  return (
    <div className="price">
      <div className="price-main">{money(pl)}<small>/line/mo</small></div>
      {lines > 1 && <div className="price-sub">{money(pl * lines)}/mo for {lines} lines</div>}
      {p.term_months > 1 && p.upfront_total != null && (
        <div className="price-sub">{money(p.upfront_total)} paid upfront for {p.term_months} mo</div>
      )}
      {p.intro_price != null && p.regular_price != null && p.intro_months && (
        <div className="price-promo">Then {money(p.regular_price)}/mo after {p.intro_months} mo</div>
      )}
      {imp?.stay && (
        <div className="price-dev">+ {money(imp.monthly)}/mo phone, {dev.n} mo left</div>
      )}
      {imp && !imp.stay && (
        <div className="price-dev warn">+ {money(imp.dueNow)} phone balance due{imp.lost > 0 ? `, ${money(imp.lost)} credits lost` : ''}</div>
      )}
    </div>
  )
}

function PlanRow({ g, p, carrier, lines, dev, selected, highlighted, onTerm, onCompare, compareFull, onDetails, onClickOut }) {
  const priceChange = p.last_change?.type === 'price_change'
  return (
    <article id={`plan-${p.id}`} className={`plan${selected || highlighted ? ' sel' : ''}`} aria-label={`${carrier?.name || p.carrier} ${p.plan_name}`}>
      <div className="plan-grid">
        <div className="who">
          <Mono carrier={carrier} />
          <div className="who-tx">
            <div className="cname">{carrier?.name || p.carrier}</div>
            <div className="pname">{p.group || p.plan_name}</div>
            <div className="net">{p.network === 'multi' ? 'Choice of networks' : `On the ${carrier?.network_name && carrier.network === p.network ? carrier.network_name : ({ verizon: 'Verizon', att: 'AT&T', tmobile: 'T-Mobile', boost: 'Boost' }[p.network] || p.network)} network`}</div>
          </div>
        </div>
        <div className="specs">
          <div className="spec"><span>Data</span><b>{dataLabel(p)}</b></div>
          <div className="spec"><span>Priority</span><b title={priorityLabel(p)}>{priorityLabel(p)}</b></div>
          <div className="spec"><span>Hotspot</span><b title={hotspotLabel(p.hotspot_gb, p.hotspot_note)}>{hotspotLabel(p.hotspot_gb)}</b></div>
          <div className="spec"><span>{dev ? '2-yr + phone' : '2-yr cost'}</span><b>{money(cost24WithDevice(p, lines, dev), { cents: false })}</b></div>
        </div>
        <PriceBlock p={p} lines={lines} dev={dev} />
      </div>
      {g.rows.length > 1 && (
        <div className="terms" role="group" aria-label="Billing term">
          <span>Pay for</span>
          {g.rows.map((r) => (
            <button key={r.id} className={`term${r.id === p.id ? ' on' : ''}`} aria-pressed={r.id === p.id} onClick={() => onTerm(r.id)}>
              {r.term_months} mo · {money(perLine(r, lines))}
            </button>
          ))}
        </div>
      )}
      <div className="tags">
        <span className="tag type">{p.plan_type === 'postpaid' ? 'Postpaid' : 'Prepaid'}</span>
        {p.five_g && <span className="tag">5G</span>}
        {p.video_quality && <span className="tag">{p.video_quality} video</span>}
        {p.taxes_included && <span className="tag ok">Taxes included</span>}
        {p.price_lock_years && <span className="tag ok">{p.price_lock_years}-yr price lock</span>}
        {p.autopay_discount ? <span className="tag">AutoPay price (-{money(p.autopay_discount)})</span> : null}
        {p.requires && <span className="tag warn">{p.requires}</span>}
        {p.perks.slice(0, 3).map((x) => <span key={x} className="tag">{x}</span>)}
        {p.perks.length > 3 && <span className="tag">+{p.perks.length - 3} more</span>}
      </div>
      <div className="plan-foot">
        <span className="verified"><span className="dot" aria-hidden="true" />
          {p.verified_at ? `Checked on ${carrier?.name || 'carrier'}'s site ${fmtDate(p.verified_at)}` : 'Price from carrier site'}
          {priceChange ? ` · Price changed ${fmtDate(p.last_change.at)}` : ''}
        </span>
        <button className="ghost" aria-pressed={selected} disabled={!selected && compareFull} onClick={onCompare}>
          {selected ? '✓ Comparing' : 'Compare'}
        </button>
        <button className="ghost" onClick={onDetails}>Details</button>
        <a className="get" href={p.source_url || carrier?.url} target="_blank" rel="noopener noreferrer nofollow" onClick={onClickOut}>
          View at {carrier?.name || 'carrier'} <span aria-hidden="true">↗</span><span style={SR}>(opens in a new tab)</span>
        </a>
      </div>
    </article>
  )
}

function DetailsModal({ p, carrier, lines, networks, onClose, onClickOut }) {
  const ladder = Object.entries(p.price_by_lines).filter(([, v]) => v != null)
  return (
    <Modal title={`${carrier?.name} ${p.plan_name}`} onClose={onClose} small>
      <h2>{carrier?.name} {p.plan_name}</h2>
      <div style={{ color: 'var(--sub)', fontWeight: 700, fontSize: 13 }}>
        {p.plan_type === 'postpaid' ? 'Postpaid' : 'Prepaid'} · {p.network === 'multi' ? 'Choice of networks' : `${networks[p.network] || p.network} network`}
      </div>
      {p.multi_line && (
        <table className="cmp" aria-label="Price per line by number of lines">
          <thead><tr><th scope="col">Lines</th><th scope="col">Per line</th><th scope="col">Total / mo</th></tr></thead>
          <tbody>
            {ladder.map(([n, v]) => (
              <tr key={n} style={+n === lines ? { background: 'var(--cream)' } : undefined}>
                <td>{n}</td><td>{money(v)}</td><td>{money(v * +n)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <ul className="mlist">
        <li>Data: {dataLabel(p)}{p.priority_data_gb != null ? ` (${priorityLabel(p).toLowerCase()})` : ''}</li>
        <li>Hotspot: {hotspotLabel(p.hotspot_gb, p.hotspot_note)}</li>
        {p.video_quality && <li>Video streaming: {p.video_quality}</li>}
        {p.international && <li>International: {p.international}</li>}
        {p.perks.map((x) => <li key={x}>{x}</li>)}
        {p.price_lock_years && <li>Price lock: {p.price_lock_years} years</li>}
      </ul>
      <div className="note">
        {p.autopay_discount ? `Prices include a ${money(p.autopay_discount)}/line AutoPay discount. ` : ''}
        {p.taxes_included ? 'Taxes and fees are included in the price. ' : 'Taxes and fees are extra. '}
        {p.intro_price != null && p.regular_price != null ? `Intro price ${money(p.intro_price)} for ${p.intro_months} months, then ${money(p.regular_price)}. ` : ''}
        {p.requires ? `Requires: ${p.requires}. ` : ''}
        {p.verified_at ? `Checked ${fmtDate(p.verified_at)}.` : ''}
      </div>
      <a className="get" href={p.source_url || carrier?.url} target="_blank" rel="noopener noreferrer nofollow" onClick={onClickOut}>
        View plan at {carrier?.name} <span aria-hidden="true">↗</span>
      </a>
    </Modal>
  )
}

function CompareModal({ rows, carriersById, lines, dev, onClose }) {
  const vals = {
    price: rows.map((p) => perLine(p, lines)),
    total: rows.map((p) => (perLine(p, lines) == null ? null : perLine(p, lines) * lines)),
    c24: rows.map((p) => cost24WithDevice(p, lines, dev)),
  }
  const best = (arr) => { const v = arr.filter((x) => x != null); return v.length ? Math.min(...v) : null }
  const R = [
    ['Price / line', (p, i) => money(vals.price[i]), (i) => vals.price[i] != null && vals.price[i] === best(vals.price)],
    [`Total for ${lines} ${lines === 1 ? 'line' : 'lines'}`, (p, i) => money(vals.total[i]), (i) => vals.total[i] != null && vals.total[i] === best(vals.total)],
    [dev ? '2-year cost incl. phone' : '2-year cost', (p, i) => money(vals.c24[i], { cents: false }), (i) => vals.c24[i] != null && vals.c24[i] === best(vals.c24)],
    ...(dev ? [['Your phone', (p) => {
      const imp = deviceImpact(p, dev)
      return imp.stay ? `Keep paying ${money(imp.monthly)}/mo` : `${money(imp.dueNow)} due now${imp.lost > 0 ? `, ${money(imp.lost)} credits lost` : ''}`
    }]] : []),
    ['Network', (p) => (p.network === 'multi' ? 'Choice' : { verizon: 'Verizon', att: 'AT&T', tmobile: 'T-Mobile', boost: 'Boost' }[p.network] || p.network)],
    ['Type', (p) => (p.plan_type === 'postpaid' ? 'Postpaid' : 'Prepaid')],
    ['Data', (p) => dataLabel(p)],
    ['Priority', (p) => priorityLabel(p)],
    ['Hotspot', (p) => hotspotLabel(p.hotspot_gb, p.hotspot_note)],
    ['Video', (p) => p.video_quality || '-'],
    ['Taxes', (p) => (p.taxes_included ? 'Included' : 'Extra')],
    ['International', (p) => p.international || '-'],
    ['Perks', (p) => (p.perks.length ? p.perks.join(', ') : '-')],
  ]
  return (
    <Modal title="Compare plans" onClose={onClose}>
      <h2>Compare plans</h2>
      <div style={{ overflowX: 'auto' }}>
        <table className="cmp">
          <thead>
            <tr><td />{rows.map((p) => <th key={p.id} scope="col">{carriersById[p.carrier]?.name}<div style={{ fontSize: 12, color: 'var(--sub)', fontWeight: 700 }}>{p.plan_name}</div></th>)}</tr>
          </thead>
          <tbody>
            {R.map(([label, fn, isBest]) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {rows.map((p, i) => <td key={p.id} className={isBest && isBest(i) ? 'best' : undefined}>{fn(p, i)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Modal>
  )
}
