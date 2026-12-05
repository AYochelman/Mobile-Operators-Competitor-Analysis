/* Standalone build of the US plan-comparison site (its own domain, operator's
 * decision 2026-12-03). Output: dist-us/, which holds ONLY the US page - none
 * of the Israeli dashboard / eSIM / landing code or public files - so the US
 * domain cannot expose the Israeli product at any path.
 *
 *   npm run build:us          (static; US_SITE_ORIGIN / US_BRAND / US_API_URL from the env)
 *   npm run dev:us            (local preview, API via the Vite proxy -> :5000)
 *
 * envDir points at us-site/, which holds no .env file: the root .env (dev
 * auth, dev API key) is never read into this bundle. Settings come from the
 * process env with the defaults below.
 */
import { defineConfig } from 'vite'
import process from 'node:process'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { stampUsLegal } from './scripts/stamp-us-legal.mjs'
import { US_LEGAL_ENTITY } from './src/data/usLegalEntity.js'

const r = (p) => fileURLToPath(new URL(p, import.meta.url))

// Company identity into dist-us/{privacy,terms}.html (after public/ is copied).
const usLegal = () => ({
  name: 'us-legal-stamp',
  apply: 'build',
  closeBundle() { stampUsLegal(r('./dist-us'), US_LEGAL_ENTITY) },
})

// dist-us/_headers, written per build so the CSP connect-src always names the
// API origin this bundle actually calls.
const usHeaders = (api) => ({
  name: 'us-headers',
  apply: 'build',
  generateBundle() {
    const connect = ["'self'", api ? new URL(api).origin : ''].filter(Boolean).join(' ')
    const csp = [
      "default-src 'self'", "script-src 'self'", "style-src 'self' 'unsafe-inline'",
      "img-src 'self' data: https:", "font-src 'self' data:", `connect-src ${connect}`,
      "frame-ancestors 'none'", "base-uri 'self'", "object-src 'none'", "form-action 'self'",
      'upgrade-insecure-requests',
    ].join('; ')
    this.emitFile({ type: 'asset', fileName: '_headers', source: [
      '/*',
      `  Content-Security-Policy: ${csp}`,
      '  X-Frame-Options: DENY',
      '  X-Content-Type-Options: nosniff',
      '  Referrer-Policy: strict-origin-when-cross-origin',
      '  Strict-Transport-Security: max-age=31536000; includeSubDomains',
      '  Permissions-Policy: geolocation=(), microphone=(), camera=()',
      '',
    ].join(String.fromCharCode(10)) })
  },
})

// A production build is STATIC by default: plans + coverage are files baked by
// scripts/export_us_static.py (run by `npm run build:us` after vite), so the
// public site never calls the box at home. Set US_API_URL to build an API-backed
// bundle instead (e.g. to keep the usage beacon); dev (`dev:us`) uses the proxy.
export default defineConfig(({ command }) => {
  const env = process.env
  const api = env.US_API_URL ?? ''
  const isStatic = command === 'build' && !api
  return {
    root: r('./us-site'),
    envDir: r('./us-site'),
    publicDir: r('./us-site/public'),
    plugins: [react(), usHeaders(api), usLegal()],
    define: {
      'import.meta.env.VITE_API_URL': JSON.stringify(api),
      'import.meta.env.VITE_DEV_API_KEY': JSON.stringify(''),
      'import.meta.env.VITE_US_STANDALONE': JSON.stringify('true'),
      'import.meta.env.VITE_US_STATIC': JSON.stringify(isStatic ? 'true' : 'false'),
      'import.meta.env.VITE_US_SITE_ORIGIN': JSON.stringify(env.US_SITE_ORIGIN ?? (command === 'serve' ? '' : 'https://usplancompare.com')),
      'import.meta.env.VITE_US_BRAND': JSON.stringify(env.US_BRAND || ''),
    },
    build: {
      outDir: r('./dist-us'),
      emptyOutDir: true,
    },
    server: {
      port: 5177,
      proxy: { '/api': { target: 'http://localhost:5000', changeOrigin: true } },
    },
  }
})
