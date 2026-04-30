import { Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { ProfileProvider, useProfile } from './context/ProfileContext'
import Dashboard from './pages/Dashboard'
import Campaigns from './pages/Campaigns'
import Leads from './pages/Leads'
import Login from './pages/Login'
import ProfileChip from './components/ProfileChip'

function RequireProfile({ children }) {
  const { profile, loading } = useProfile()
  if (loading) return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-slate-400 text-sm animate-pulse">Verifying session…</div>
    </div>
  )
  return profile ? children : <Navigate to="/login" replace />
}

function NavBar() {
  const { profile } = useProfile()
  if (!profile) return null

  return (
    <nav className="sticky top-0 z-50 border-b border-white/8 bg-surface-900/80 backdrop-blur-xl">
      <div className="max-w-6xl mx-auto px-6 h-14 flex items-center gap-6">
        {/* Brand */}
        <NavLink to="/" className="flex items-center gap-2.5 no-underline group">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center shadow-glow-sm flex-shrink-0">
            <span className="text-white font-black text-sm" style={{ fontFamily: 'Georgia, serif' }}>in</span>
          </div>
          <span className="font-bold text-white text-[15px] tracking-tight group-hover:text-blue-400 transition-colors">
            Outreach Agent
          </span>
        </NavLink>

        {/* Nav links */}
        <div className="flex items-center gap-1 ml-4">
          {[
            { to: '/', label: 'Dashboard', end: true },
            { to: '/campaigns', label: 'Campaigns' },
          ].map(({ to, label, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-lg text-[13px] font-medium no-underline transition-all duration-150 ` +
                (isActive
                  ? 'bg-blue-500/15 text-blue-400 border border-blue-500/20'
                  : 'text-slate-400 hover:text-white hover:bg-white/6')
              }
            >
              {label}
            </NavLink>
          ))}
        </div>

        <div className="ml-auto">
          <ProfileChip />
        </div>
      </div>
    </nav>
  )
}

export default function App() {
  return (
    <ProfileProvider>
      <NavBar />
      <main className="max-w-6xl mx-auto px-6 py-8">
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<RequireProfile><Dashboard /></RequireProfile>} />
          <Route path="/campaigns" element={<RequireProfile><Campaigns /></RequireProfile>} />
          <Route path="/campaigns/:id/leads" element={<RequireProfile><Leads /></RequireProfile>} />
        </Routes>
      </main>
    </ProfileProvider>
  )
}
