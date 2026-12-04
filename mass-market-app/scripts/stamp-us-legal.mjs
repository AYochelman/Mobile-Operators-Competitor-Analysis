// Stamps the US operator identity (src/data/usLegalEntity.js) into the legal
// pages of the standalone US site. Called by vite.us.config.js after the build
// has copied us-site/public into dist-us/. Markers in the HTML:
//   <!--op:party-->US Plan Compare<!--/op-->   who "we" are (sentence fragment)
//   <!--op:address--><!--/op-->                mailing address line (contact section)
import fs from 'node:fs'
import path from 'node:path'

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export function partyText(e) {
  if (!e.legalName) return esc(e.brand)
  const what = [e.state, e.entityType].filter(Boolean).join(' ')
  return `${esc(e.legalName)}${what ? `, a ${esc(what)}` : ''}, doing business as ${esc(e.brand)}`
}

export function stampHtml(html, e) {
  const addr = e.address ? `<p>Mail: ${esc(e.legalName || e.brand)}, ${esc(e.address)}</p>` : ''
  return html
    .replace(/<!--op:party-->[\s\S]*?<!--\/op-->/g, `<!--op:party-->${partyText(e)}<!--/op-->`)
    .replace(/<!--op:address-->[\s\S]*?<!--\/op-->/g, `<!--op:address-->${addr}<!--/op-->`)
}

export function stampUsLegal(outDir, e, log = console.log) {
  for (const f of ['privacy.html', 'terms.html']) {
    const p = path.join(outDir, f)
    if (!fs.existsSync(p)) continue
    const html = fs.readFileSync(p, 'utf8')
    if (!html.includes('<!--op:party-->')) throw new Error(`stamp-us-legal: ${f} has no <!--op:party--> marker`)
    fs.writeFileSync(p, stampHtml(html, e))
  }
  log(e.legalName
    ? `stamp-us-legal: operator ${e.legalName} stamped into privacy.html + terms.html`
    : 'stamp-us-legal: WARNING no company in src/data/usLegalEntity.js yet - pages name only the brand')
}
