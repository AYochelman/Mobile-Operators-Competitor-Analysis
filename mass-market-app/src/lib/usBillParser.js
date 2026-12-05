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
  ['att', /\bat\s*&\s*t\b|\batt\.com\b/gi],
  ['verizon', /verizon(?:\s*wireless)?/gi],
]

// A brand name inside one of these is the parent company, not the carrier.
const PARENT_OF = { metro: 'tmobile', visible: 'verizon', total_wireless: 'verizon', straight_talk: 'verizon', cricket: 'att' }

const MONEY = String.raw`\$?\s?(\d{1,4}(?:,\d{3})*\.\d{2})`
const num = (s) => parseFloat(String(s).replace(/,/g, ''))

// Monthly charges, most to least reliable. "Total due" can include a past
// balance or a one-off, so this month's charges win when the bill shows them.
// "Monthly charges" comes after the totals: on a Verizon bill it is the plan
// subtotal BEFORE surcharges and taxes ("Monthly Charges $192.99" vs
// "Total Current Charges $213.71"), and taxes are subtracted from the total later.
// \s* after "total": scanned bills drop the space ("TotalCurrent Charges").
const TOTAL_PATTERNS = [
  /(?:total\s*)?(?:current|this\s+month'?s?)\s+charges?\s*(?:total)?[^$\d\n]{0,25}/i,
  /total\s*(?:new\s+)?charges?\s*(?:this\s+(?:month|period|bill))?[^$\d\n]{0,25}/i,
  /monthly\s+charges?\s*(?:total)?[^$\d\n]{0,25}/i,
  /(?:new\s+)?balance\s+due[^$\d\n]{0,25}/i,
  /total\s+(?:amount\s+)?due[^$\d\n]{0,25}/i,
  /amount\s+due[^$\d\n]{0,25}/i,
  /total\s+(?:payment|bill)[^$\d\n]{0,25}/i,
]

const PHONE_RE = /(?<!\d)\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})(?!\d)/g
// support / toll-free numbers printed on every bill
const NOT_A_LINE = new Set(['800', '888', '877', '866', '855', '844', '833', '900'])

function pickCarrier(text) {
  const counts = {}
  let masked = text
  for (const [id, re] of CARRIER_PATTERNS) {
    const n = (masked.match(re) || []).length
    if (n) counts[id] = n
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
    const m = new RegExp(re.source + MONEY, 'i').exec(text)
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
  const explicitRe = /(?:(?<![.,$\d])\b(\d{1,2})[ \t]+(?:(?:phone[ \t]+|voice[ \t]+|wireless[ \t]+)?lines?|(?:mobile[ \t]+|cell[ \t]+)?phones)\b)|(?:lines?[ \t]*[(:][ \t]*(\d{1,2}))/gi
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
    numbers.add(m[1] + m[2] + m[3])
  }
  return numbers.size >= 1 && numbers.size <= 12 ? numbers.size : null
}

function pickDevicePayments(text) {
  // Per-month installments ("Device payment 12 of 36 $27.78"), never the
  // remaining balance or the financed total.
  const re = new RegExp(String.raw`(?:device|equipment|phone|iphone|galaxy|pixel)[^\n$]{0,40}?(?:payment|installment|agreement|plan)\b[^\n$]{0,40}?` + MONEY, 'gi')
  const seen = new Set()
  let sum = 0
  for (const m of text.matchAll(re)) {
    const ctx = m[0].toLowerCase()
    if (/remaining|balance|financed|paid\s+off|total\s+cost|full\s+price|retail/.test(ctx)) continue
    const v = num(m[1])
    const key = `${v}|${m.index}`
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
  const m = /\b(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]),?\s+(\d{5})(?:-\d{4})?\b/.exec(text)
  return m ? m[1] : null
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
  out.found = Object.keys(out).filter((k) => out[k] != null)
  // Cable companies (Xfinity, Spectrum) send home internet / TV on one bill and
  // mobile on another. A bill full of internet / TV terms with no phone lines
  // and no data usage is not a phone bill: its total must not be compared.
  const homeTerms = (t.match(/\binternet\b|wi-?fi\b|\bmbps\b|tv\s+box|streaming\s+tv|\bcable\b|broadband|\bmodem\b|\bgateway\b|\bxfi\b/gi) || []).length
  out.kind = homeTerms >= 3 && out.lines == null && out.dataGb == null ? 'home' : 'mobile'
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
