import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

const r = (p) => fileURLToPath(new URL(p, import.meta.url))

// Dev-only twin of the Netlify `_redirects` clean URLs for the static legal
// pages (/privacy, /terms, /cookies, /accessibility -> public/*.html). In
// production Netlify rewrites them; in `vite dev` the SPA router would 404.
const LEGAL_PAGES = ['privacy', 'terms', 'cookies', 'accessibility']
const legalCleanUrls = () => ({
  name: 'moca-legal-clean-urls',
  configureServer(server) {
    server.middlewares.use((req, _res, next) => {
      const path = (req.url || '').split('?')[0]
      const m = path.match(/^\/([a-z]+)\/?$/)
      if (m && LEGAL_PAGES.includes(m[1])) req.url = req.url.replace(path, `/${m[1]}.html`)
      next()
    })
  },
})

export default defineConfig({
  plugins: [
    legalCleanUrls(),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'icons/*.png', 'logos/*.png'],
      manifest: false, // public/manifest.json is served manually
      workbox: {
        // Web-push display + click handlers (public/push-sw.js) — the generated
        // SW has none, so pushes from Flask would be received and dropped.
        importScripts: ['push-sw.js'],
        globPatterns: ['**/*.{js,css,html,svg}'],
        // Returning visitors carry this SW, whose default navigateFallback serves
        // the precached SPA index.html for ANY navigation - which 404s the static
        // prerendered /esim/<dest>/ pages (no SPA route) and would swallow /go/
        // redirects. Let those hit the network. (/esim-deals starts with "/esim-",
        // not "/esim/", so it needs its own entry below.)
        // /privacy + /terms: bare /privacy happens to survive via the precache
        // clean-URLs match (→ privacy.html), but /privacy?lang=en does NOT (the
        // query breaks the precache key match) and fell into the SPA 404 - so
        // deny both entirely and let the Netlify redirect serve the static page.
        // /mobile-deals (public since 2026-12-04): a returning visitor's SW served
        // the precached index.html of an older build, whose JS still had the page
        // behind the preview switch, so the first visit showed the 404 page. Go to
        // the network instead, which also serves the prerendered mobile.html head.
        // /esim-deals: same reasoning since 2026-12-04 - the network serves the
        // prerendered esim.html (canonical, title, schema) instead of an old shell.
        navigateFallbackDenylist: [/^\/esim\//, /^\/go\//, /^\/privacy/, /^\/terms/, /^\/cookies/, /^\/accessibility/, /^\/mobile-deals/, /^\/esim-deals/],
        maximumFileSizeToCacheInBytes: 5 * 1024 * 1024,
        runtimeCaching: [
          {
            urlPattern: /\/api\/(plans|abroad-plans|global-plans|content-plans|changes|abroad-changes|banners|store-banners|global-banners|news)/,
            handler: 'StaleWhileRevalidate',
            options: {
              cacheName: 'api-data-cache',
              expiration: { maxEntries: 50, maxAgeSeconds: 43200 },
              cacheableResponse: { statuses: [0, 200] }
            }
          },
          {
            urlPattern: /\/(banners|logos|icons)\//,
            handler: 'CacheFirst',
            options: {
              cacheName: 'static-assets-cache',
              expiration: { maxEntries: 100, maxAgeSeconds: 604800 },
              cacheableResponse: { statuses: [0, 200] }
            }
          }
        ]
      }
    })
  ],
  build: {
    rollupOptions: {
      // Two client entries: the SPA (index.html) and a standalone hydration
      // bundle for the prerendered /hotels page. The latter emits
      // dist/assets/hotels-client-*.js, which scripts/prerender-hotels.mjs wires
      // into dist/hotels.html. (entry-hotels.jsx is the SSR sibling, built
      // separately via `vite build --ssr` — it is NOT a client input.)
      input: {
        main: r('./index.html'),
        'hotels-client': r('./src/entry-hotels-client.jsx'),
      },
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/react/') || id.includes('node_modules/react-dom/') || id.includes('node_modules/react-router')) {
            return 'vendor-react'
          }
          if (id.includes('node_modules/@supabase/')) {
            return 'vendor-supabase'
          }
        },
      },
    },
  },
  server: {
    watch: {
      usePolling: true,
      interval: 300,
    },
    proxy: {
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true
      },
      '/banners': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        // Flask only serves PNG files under /banners/<file>. The SPA also has
        // a /banners route (Banners tab). Without this bypass, /banners would
        // hit Flask and 404. Only proxy paths that look like image files.
        bypass: (req) => {
          if (!/^\/banners\/[^/?]+\.(png|jpe?g|webp|svg)(\?.*)?$/i.test(req.url)) {
            return req.url
          }
          return null
        }
      },
      '/archive-banners': {
        target: 'http://localhost:5000',
        changeOrigin: true
      }
    }
  }
})
