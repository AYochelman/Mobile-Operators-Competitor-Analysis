/* Reads a US cell phone bill (PDF) IN THE BROWSER and pulls out what the plan
 * comparison needs: carrier, number of lines, monthly charges, phone
 * (device) payments, data used and the ZIP of the service address.
 *
 * Nothing is uploaded: pdf.js extracts the text locally and parseBillText()
 * reads it with plain patterns. Bills differ by carrier and change over time,
 * so every field is a best guess the user can correct in the form, and
 * `found` says which fields were actually read from the bill.
 *
 * parseBillText() is pure (no DOM, no pdf.js) so it can be tested in node:
 *   node --test src/lib/usBillParser.test.mjs
 */

// Most specific names first: "Metro by T-Mobile" must not count as T-Mobile.
const CARRIER_PATTERNS = [
  ['metro', /metro\s*by\s*t-?mobile|metropcs/gi],
  ['visible', /\bvisible\b(?![\s-]*(?:light|spectrum))/gi],
  ['total_wireless', /total\s*wireless|total\s*by\s*verizon/gi],
  ['straight_talk', /straight\s*talk/gi],
  ['cricket', /cricket\s*wireless|\bcricket\b/gi],
  ['mint', /mint\s*mobile/gi],
  ['us_mobile', /\bus\s*mobile\b/gi],
  ['google_fi', /google\s*fi\b/gi],
  ['boost', /boost\s*(?:mobile|infinite)/gi],
  ['tello', /\btello\b/gi],
  ['consumer_cellular', /consumer\s*cellular/gi],
  ['xfinity', /xfinity\s*mobile/gi],
  ['spectrum', /spectrum\s*mobile/gi],
  ['tmobile', /t-?mobile/gi],
  ['tmobile', /\bsprint\b/gi], // Sprint customers moved to T-Mobile (2020-2023)
  ['att', /\bat\s*&\s*t\b|\batt\.com\b/gi],
  ['verizon', /verizon(?:\s*wireless)?/gi],
]

// A brand name inside one of these is the parent company, not the carrier.
const PARENT_OF = { metro: 'tmobile', visible: 'verizon', total_wireless: 'verizon', straight_talk: 'verizon', cricket: 'att' }

// Same line only, and never the start of a longer number: "& taxes Total\n508.579. 1212"
// (an AT&T phone number on the next line) once read as $508.57 of taxes.
const MONEY = String.raw`\$?[ \t]?(\d{1,4}(?:,\d{3})*\.\d{2})(?![\d.])`
const num = (s) => parseFloat(String(s).replace(/,/g, ''))

// Monthly charges, most to least reliable. "Total due" can include a past
// balance or a one-off, so this month's charges win when the bill shows them.
// "Monthly charges" comes after the totals: on a Verizon bill it is the plan
// subtotal BEFORE surcharges and taxes ("Monthly Charges $192.99" vs
// "Total Current Charges $213.71"), and taxes are subtracted from the total later.
// \s* after "total": scanned bills drop the space ("TotalCurrent Charges").
// DUE_LINE: Verizon's 2018+ layout prints the total alone above "Due December 2".
// "Total for Wireless" first: a bundled AT&T bill also totals internet and TV.
const DUE_LINE = 'DUE_LINE'
const TOTAL_PATTERNS = [
  /total\s+for\s+wireless[^$\d\n]{0,25}/i,
  /(?:total\s*)?(?:current|this\s+month'?s?)\s+charges?\s*(?:total)?[^$\d\n]{0,25}/i,
  /total\s*(?:new\s+)?charges?\s*(?:this\s+(?:month|period|bill))?[^$\d\n]{0,25}/i,
  DUE_LINE,
  /total\s+services[^$\d\n]{0,25}/i,
  /monthly\s+charges?\s*(?:total)?[^$\d\n]{0,25}/i,
  /(?:new\s+)?balance\s+due[^$\d\n]{0,25}/i,
  /total\s+(?:amount\s+)?due[^$\d\n]{0,25}/i,
  /amount\s+due[^$\d\n]{0,25}/i,
  /total\s+(?:payment|bill)[^$\d\n]{0,25}/i,
  /\btotal[ \t]+(?=\$)/i, // last resort: "Total $85.97"
]

const PHONE_RE = /(?<!\d)\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})(?!\d)/g
// support / toll-free numbers printed on every bill
const NOT_A_LINE = new Set(['800', '888', '877', '866', '855', '844', '833', '900'])

function pickCarrier(text) {
  const counts = {}
  let masked = text
  for (const [id, re] of CARRIER_PATTERNS) {
    const n = (masked.match(re) || []).length
    if (n) counts[id] = (counts[id] || 0) + n
    masked = masked.replace(re, ' ') // so "Metro by T-Mobile" is not counted again as T-Mobile
  }
  const ids = Object.keys(counts)
  if (!ids.length) return null
  // a sub-brand that appears at all beats its parent's legal footer ("Visible is a Verizon company")
  for (const id of ids) {
    const parent = PARENT_OF[id]
    if (parent && counts[parent] && counts[id] >= 1) delete counts[parent]
  }
  return Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0]
}

function pickTotal(text) {
  for (const re of TOTAL_PATTERNS) {
    const m = re === DUE_LINE
      ? /^[ \t]*\$[ \t]?(\d{1,4}(?:,\d{3})*\.\d{2})[ \t]*\n[ \t]*due\s+(?:by\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d)/im.exec(text)
      : new RegExp(re.source + MONEY, 'i').exec(text)
    if (m) {
      const v = num(m[1])
      if (v > 0 && v < 5000) return v
    }
  }
  return null
}

function pickLines(text) {
  // an explicit count wins: "4 lines", "Lines (4)", "Number of lines: 4"
  // (same line only, and never the cents of an amount such as "$105.00\nLines")
  // ("Total bill for 4 phones" on older Verizon bills)
  const explicitRe = /(?:(?<![.,$\d])\b(\d{1,2})[ \t]+(?:(?:phone[ \t]+|voice[ \t]+|wireless[ \t]+|mobile[ \t]+)?lines?|(?:mobile[ \t]+|cell[ \t]+)?phones)\b)|(?:lines?[ \t]*[(:][ \t]*(\d{1,2}))/gi
  for (const m of text.matchAll(explicitRe)) {
    const n = parseInt(m[1] || m[2], 10)
    if (n >= 1 && n <= 12) return n
  }
  const numbers = new Set()
  for (const m of text.matchAll(PHONE_RE)) {
    if (NOT_A_LINE.has(m[1])) continue
    // words just before the number on the same line ("Call 1-", "Customer care")
    const before = text.slice(Math.max(0, m.index - 30), m.index).split('\n').pop().toLowerCase()
    if (/call|customer|care|support|service|questions|fax|dial|text\s+to|1-$/.test(before)) continue
    // a row of the itemized call / text log is a number that was CALLED, not a line:
    // it carries a time of day ("7:25 PM") or starts with a date ("12/26/12")
    const s = text.lastIndexOf('\n', m.index) + 1
    const e = text.indexOf('\n', m.index)
    const row = text.slice(s, e < 0 ? undefined : e)
    if (/\b\d{1,2}:\d{2}\s*[ap]\.?m\b/i.test(row) || /^\s*\d{1,2}\/\d{1,2}\/\d{2,4}\b/.test(row)) continue
    numbers.add(m[1] + m[2] + m[3])
  }
  return numbers.size >= 1 && numbers.size <= 12 ? numbers.size : null
}

function pickDevicePayments(text) {
  // Per-month installments ("Device payment 12 of 36 $27.78"), never the
  // remaining balance or the financed total.
  const re = new RegExp(String.raw`(?:device|equipment|phone|iphone|galaxy|pixel)[^\n$]{0,40}?(?:payment|installment|agreement|plan)\b[^\n$]{0,40}?` + MONEY, 'gi')
  // any device name before "Installment Plan 20 of 24 $27.09" (AT&T: "APPLE16GB – ...")
  const plan = new RegExp(String.raw`installment(?:\s+plan)?\s+\d{1,2}\s+of\s+\d{1,2}\b[^\n$]{0,20}?` + MONEY, 'gi')
  const seen = new Set()
  let sum = 0
  for (const m of [...text.matchAll(re), ...text.matchAll(plan)]) {
    const ctx = m[0].toLowerCase()
    if (/remaining|balance|financed|paid\s+off|total\s+cost|full\s+price|retail/.test(ctx)) continue
    const v = num(m[1])
    const key = m.index + m[0].length // the amount's position: both patterns may match it
    if (v > 0 && v < 200 && !seen.has(key)) { seen.add(key); sum += v }
  }
  return sum > 0 ? Math.round(sum * 100) / 100 : null
}

function pickTaxes(text) {
  // "Surcharges, taxes and gov fees $26.86", "Taxes & fees $18.20"
  const re = new RegExp(String.raw`(?:surcharges?|taxes?)[^\n$]{0,40}?(?:fees?|surcharges?|taxes?)?[^\n$\d]{0,15}` + MONEY, 'i')
  const m = re.exec(text)
  if (!m) return null
  const v = num(m[1])
  return v > 0 && v < 1000 ? v : null
}

/* AT&T's first page is a table: a header (Plan | Equipment | Company fees &
 * surcharges | Government fees & taxes | Total) and a "Total" row of amounts
 * whose last one is the sum of the others. Columns follow the order the header
 * words appear in. Returns { device, taxes } or null. */
function pickSummaryTable(text) {
  const lines = text.split('\n')
  for (let i = 0; i < lines.length; i++) {
    const m = /^\s*total\b[^$\d]*((?:\$?\d{1,4}(?:,\d{3})*\.\d{2}\s+|-\s+){3,6}\$?\d{1,4}(?:,\d{3})*\.\d{2})\s*$/i.exec(lines[i])
    if (!m) continue
    const cells = m[1].trim().split(/\s+/).map((c) => (c === '-' ? 0 : num(c.replace('$', ''))))
    const total = cells.pop()
    if (Math.abs(cells.reduce((a, b) => a + b, 0) - total) > 0.05) continue
    const header = lines.slice(Math.max(0, i - 40), i).join(' ').toLowerCase()
    const cols = [
      ['plan', /\bplan\b/], ['equipment', /equipment|device/], ['surcharges', /surcharges/], ['taxes', /taxes/],
    ].map(([k, re]) => [k, header.search(re)]).filter(([, at]) => at >= 0).sort((a, b) => a[1] - b[1])
    if (cols.length !== cells.length || !cols.some(([k]) => k === 'taxes')) continue
    const v = Object.fromEntries(cols.map(([k], j) => [k, cells[j]]))
    const r2 = (x) => Math.round(x * 100) / 100
    return { device: v.equipment > 0 ? r2(v.equipment) : null, taxes: r2((v.surcharges || 0) + v.taxes) }
  }
  return null
}

/* T-Mobile's older summary prints the labels as one column and the amounts as
 * the next ("Previous Balance / ... / Taxes & Surcharges" then "96.71 / ... /
 * 14.97"). The two columns end together, so the taxes amount is as far from
 * the end of the amounts as its label is from the end of the labels. */
const AMOUNT_ONLY = /^\s*(?:\(?-?\$?\d{1,4}(?:,\d{3})*\.\d{2}\)?|-)\s*$/
function pickColumnTaxes(text) {
  const lines = text.split('\n')
  for (let k = 0; k < lines.length; k++) {
    if (!/^\s*(?:taxes?\s*(?:&|and)\s*(?:surcharges?|fees)|surcharges?\s*(?:&|and)\s*taxes?)\s*$/i.test(lines[k])) continue
    let after = 0
    let j = k + 1
    for (; j < lines.length && !AMOUNT_ONLY.test(lines[j]); j++) {
      if (!/^\s*(?:amount|total|charges?)\s*$/i.test(lines[j])) after++ // a column header is not a label
      if (j - k > 6) break
    }
    const amounts = []
    for (; j < lines.length && AMOUNT_ONLY.test(lines[j]); j++) amounts.push(lines[j].trim())
    const cell = amounts[amounts.length - 1 - after]
    if (!cell || cell === '-' || cell.startsWith('(')) continue
    const v = num(cell.replace(/[$-]/g, ''))
    if (v > 0 && v < 1000) return v
  }
  return null
}

/* A "Usage summary" table lists each line's data ("3.05GB (unlimited)"):
 * the account's usage is their sum. */
function pickUsageSummary(text) {
  const at = text.search(/usage\s+summary/i)
  if (at < 0) return null
  let sum = 0
  for (const line of text.slice(at).split('\n').slice(1, 25)) {
    if (/usage\s+summary|monthly\s+charges/i.test(line)) break
    const m = /(\d{1,4}(?:\.\d+)?)\s*(GB|MB)\s*\((?:unlimited|\d)/i.exec(line)
    if (m) sum += m[2].toUpperCase() === 'MB' ? num(m[1]) / 1024 : num(m[1])
  }
  return sum > 0 ? Math.round(sum * 10) / 10 : null
}

function pickDataGb(text) {
  // Usage figures: "Data used 12.4 GB", "12.4 GB used", "Data 3,200 MB".
  let best = null
  const re = /(?:data[^\n\d]{0,30}?(\d{1,4}(?:,\d{3})*(?:\.\d+)?)\s*(GB|MB))|(?:(\d{1,4}(?:,\d{3})*(?:\.\d+)?)\s*(GB|MB)\s*(?:of\s+data\s+)?used)/gi
  for (const m of text.matchAll(re)) {
    const raw = m[1] || m[3]
    const unit = (m[2] || m[4]).toUpperCase()
    // an allowance ("High-speed data up to 50GB", "Plan includes 15GB") is not usage
    const lead = (text.slice(Math.max(0, m.index - 20), m.index) + m[0]).toLowerCase()
    const tail = text.slice(m.index + m[0].length, m.index + m[0].length + 12).split('\n')[0].toLowerCase()
    if (/allowance|limit|includes?|plan\b|hotspot|up\s+to|priority/.test(lead) && !/used|usage/.test(lead + tail)) continue
    let gb = num(raw)
    if (unit === 'MB') gb /= 1024
    if (gb > 0 && gb <= 2000 && (best == null || gb > best)) best = gb
  }
  // unit word before the number: "Gigabyte Usage 2.000", "Megabyte Usage 850"
  for (const m of text.matchAll(/\b(giga|mega)bytes?\s+usage[^\n\d]{0,25}?(\d{1,4}(?:,\d{3})*(?:\.\d+)?)/gi)) {
    let gb = num(m[2])
    if (m[1].toLowerCase() === 'mega') gb /= 1024
    if (gb > 0 && gb <= 2000 && (best == null || gb > best)) best = gb
  }
  return best == null ? null : Math.round(best * 10) / 10
}

function pickZip(text) {
  // Skip the carrier's payment address on the remittance slip ("AT&T MOBILITY /
  // PO Box 6416 / Carol Stream, IL 60197", Verizon's "PO BOX 4001 / ACWORTH, GA"):
  // a PO Box on the same or the 2 lines before, or a carrier name on the line just before.
  const re = /\b(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]),?[ \t]+(\d{5})(?:-\d{4})?\b/g
  for (const m of text.matchAll(re)) {
    const prev = text.slice(0, m.index).split('\n').slice(-3)
    if (/p\.?\s?o\.?\s*box|remit|payment\s+center/i.test(prev.join(' '))) continue
    if (/mobility|wireless|t-?mobile|verizon/i.test(prev.slice(-2).join(' '))) continue
    return m[1]
  }
  return null
}

/** Pure: bill text -> fields. `found` lists the fields read from the text. */
export function parseBillText(text) {
  const t = String(text || '').replace(/[\u00a0\u2009]/g, ' ').replace(/[ \t]+/g, ' ')
  const out = {
    carrier: pickCarrier(t),
    lines: pickLines(t),
    total: pickTotal(t),
    device: pickDevicePayments(t),
    taxes: pickTaxes(t),
    dataGb: pickDataGb(t),
    zip: pickZip(t),
  }
  // a summary table (AT&T) is more reliable than loose label matches
  const table = pickSummaryTable(t)
  if (table) {
    if (table.device != null) out.device = table.device
    out.taxes = table.taxes
  }
  if (out.taxes == null) out.taxes = pickColumnTaxes(t)
  const usage = pickUsageSummary(t)
  if (usage != null && (out.dataGb == null || usage > out.dataGb)) out.dataGb = usage
  out.found = Object.keys(out).filter((k) => out[k] != null)
  // Cable companies (Xfinity, Spectrum) send home internet / TV on one bill and
  // mobile on another. A bill full of internet / TV terms with no phone lines
  // and no data usage is not a phone bill: its total must not be compared.
  // Weighed against mobile terms, so a home-phone (landline) or TV bill with a
  // phone number on it is caught too (AT&T DIRECTV / U-verse samples, 2026-12-05).
  const count = (re) => (t.match(re) || []).length
  const home = count(/\binternet\b|wi-?fi\b|\bmbps\b|broadband|\bmodem\b|\bgateway\b|\bxfi\b|u-?verse|directv|\bchannels?\b|\bdvr\b|receiver|tv\s+box|streaming\s+tv|\bcable\b|\btv\b|local\s+(?:service|calling|line)|long\s+distance|landline|home\s+phone|residential|subscriber\s+line/gi)
  const mobile = count(/wireless|\bmobile\b|cellular|smartphone|iphone|galaxy|\bdata\b|roaming|\btext(?:ing)?\b|messag|installment/gi)
  // Not a bill at all (a price list, an agreement, a brochure): no total and
  // hardly any billing words ("billing cycle" is not one: agreements and price
  // sheets use it all the time).
  const billWords = count(/bill\s+date|statement\s+date|invoice\s+(?:date|number|#)|amount\s+due|total\s+due|due\s+date|due\s+by|account\s+(?:number|#)|previous\s+balance/gi)
  out.kind = home >= 2 && home > mobile * 1.2 ? 'home'
    : out.total == null && billWords < 2 ? 'other'
      : 'mobile'
  return out
}

/** Text of a PDF File, extracted locally with pdf.js (loaded on first use).
 *  The LEGACY build on purpose: pdf.js 5's default build needs features only
 *  the newest browsers have, and failed on a regular desktop Chrome (2026-12-05). */
export async function extractPdfText(file, { maxPages = 12 } = {}) {
  const [pdfjs, worker] = await Promise.all([
    import('pdfjs-dist/legacy/build/pdf.mjs'),
    import('pdfjs-dist/legacy/build/pdf.worker.min.mjs?url'),
  ])
  pdfjs.GlobalWorkerOptions.workerSrc = worker.default
  const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()), isEvalSupported: false }).promise
  const pages = []
  for (let i = 1; i <= Math.min(doc.numPages, maxPages); i++) {
    const page = await doc.getPage(i)
    const content = await page.getTextContent()
    // keep line breaks: items on a new baseline start a new line
    let lastY = null
    let line = ''
    const lines = []
    for (const it of content.items) {
      const y = it.transform?.[5]
      if (lastY != null && y != null && Math.abs(y - lastY) > 2) { lines.push(line); line = '' }
      line += (line && !line.endsWith(' ') ? ' ' : '') + it.str
      lastY = y
    }
    lines.push(line)
    pages.push(lines.join('\n'))
  }
  await doc.destroy()
  return pages.join('\n')
}
