/* Public origin of the US plan-comparison page (/us-plans).
 *
 * The US page gets its OWN domain (operator's decision, 2026-12-03), separate
 * from the Israeli MOCA site. Until that domain is bought and pointed at
 * Netlify, the page lives under the shared Netlify origin and these constants
 * fall back to it. When the domain is live:
 *   1. set US_SITE_ORIGIN to 'https://<domain>' and US_HOSTS to ['<domain>', 'www.<domain>']
 *   2. add the host rules to public/_redirects (see the US block there)
 *   3. Cloudflare DNS CNAME -> lucent-kulfi-f037ad.netlify.app + Netlify domain alias
 * On a US host, App.jsx serves ONLY the US page at every path (like esim.*).
 */
import { SITE_ORIGIN } from './siteOrigin'

export const US_HOSTS = []
// The standalone US build (`npm run build:us`, vite.us.config.js) sets these
// from .env.us / the deploy env, so the new domain needs no code change.
export const US_STANDALONE = import.meta.env.VITE_US_STANDALONE === 'true'
// Standalone without an explicit origin: the host the page is served from
// (never the Israeli site's origin).
export const US_SITE_ORIGIN = import.meta.env.VITE_US_SITE_ORIGIN
  || (US_STANDALONE ? (typeof window !== 'undefined' ? window.location.origin : '') : SITE_ORIGIN)
// Path of the page on US_SITE_ORIGIN: '/' once the page has its own domain.
export const US_PAGE_PATH = (US_STANDALONE || US_HOSTS.length) ? '/' : '/us-plans'
// Brand shown on the page (operator's choice 2026-12-03, domain usplancompare.com).
export const US_BRAND = import.meta.env.VITE_US_BRAND || 'US Plan Compare'
