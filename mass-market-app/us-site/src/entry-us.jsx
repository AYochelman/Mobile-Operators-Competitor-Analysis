// Entry of the standalone US site (vite.us.config.js). Renders ONLY the US page.
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import UsPlansPage from '../../src/pages/UsPlansPage'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <UsPlansPage />
  </StrictMode>,
)
