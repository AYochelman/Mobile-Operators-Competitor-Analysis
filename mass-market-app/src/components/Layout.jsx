import { useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Navbar from './Navbar'
import ChatPanel from './ChatPanel'
import ScrapeToast from './ScrapeToast'
import ViewAsBanner from './ViewAsBanner'
import AuthDegradedBanner from './AuthDegradedBanner'
import ErrorBoundary from './ErrorBoundary'
import Sidebar from './moca/Sidebar'
import Topbar from './moca/Topbar'
import TimeMachineModal from './moca/TimeMachineModal'
import RouteTracker from './RouteTracker'
import SetupPrompt from './SetupPrompt'
import { useFeatureFlags } from '../hooks/useFeatureFlags'

export default function Layout() {
  const flags = useFeatureFlags()
  const location = useLocation()
  const [tmOpen, setTmOpen] = useState(false)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

  return (
    // safe-x: clear of the notch / Dynamic Island in landscape (0 on desktop)
    <div className="min-h-screen flex flex-col bg-moca-bg safe-x">
      {/* Role could not be verified (Flask/tunnel down) — explains missing menus
          instead of letting the fallback role look like a permissions change */}
      <AuthDegradedBanner />
      {/* Super-admin "viewing as workspace X" banner — stacks above shell */}
      <ViewAsBanner />
      {/* Records per-user page views (authed, non-super-admin) for the activity dashboard */}
      <RouteTracker />
      {/* First login: send the user to the dashboard setup wizard (once) */}
      <SetupPrompt />

      <div className="flex-1 flex flex-col md:flex-row min-h-0">
        {/* Desktop sidebar (RTL: renders on the physical right as first flex-row child) */}
        <Sidebar />

        {/* Main column: topbar + content */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Mobile top bar — Navbar's <header> hides on md+ via md:hidden.
              Mobile bottom-nav also lives inside Navbar and stays visible. */}
          <Navbar onMobileMenuOpen={() => setMobileNavOpen(true)} />

          {/* Desktop topbar */}
          <Topbar onTimeMachine={() => setTmOpen(true)} />

          {/* @container: card grids size themselves by the width left
              next to the 240px sidebar, not by the screen width (a foldable
              opened in landscape is ~890px wide but leaves ~650px here).
              Bottom padding adds the home-indicator inset (0 on desktop). */}
          <main className="@container flex-1 overflow-y-auto pb-[calc(7rem_+_var(--safe-b))] md:pb-[var(--safe-b)]">
            {/* ErrorBoundary keyed on pathname: if a route crashes, navigating
                to a different one auto-resets the boundary instead of
                requiring "נסה שוב". The shell (sidebar + topbar) stays mounted. */}
            <ErrorBoundary key={location.pathname}>
              <Outlet />
            </ErrorBoundary>
          </main>
        </div>
      </div>

      {/* Mobile sidebar drawer — same content as desktop, hamburger-triggered */}
      <Sidebar mobile open={mobileNavOpen} onClose={() => setMobileNavOpen(false)} />

      {!flags.hide_chat && <ChatPanel />}
      <ScrapeToast />
      <TimeMachineModal open={tmOpen} onClose={() => setTmOpen(false)} />
    </div>
  )
}
