import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { LANGUAGES } from './i18n'
import Admin from './pages/Admin'
import Assessment from './pages/Assessment'
import Auth from './pages/Auth'
import BankSim from './pages/BankSim'
import Chat from './pages/Chat'
import Dashboard from './pages/Dashboard'
import Fraud from './pages/Fraud'
import Learn from './pages/Learn'
import NgoPortal from './pages/NgoPortal'
import Planner from './pages/Planner'
import Settings from './pages/Settings'
import Stocks from './pages/Stocks'
import { useStore } from './store'

function Sidebar() {
  const { user, logout, tr, setLanguage, lang } = useStore()
  const links = user.role === 'USER'
    ? [['/', 'dashboard'], ['/learn', 'learn'], ['/planner', 'planner'], ['/bank', 'bank_sim'],
       ['/fraud', 'fraud_shield'], ['/stocks', 'stocks'], ['/chat', 'chat'], ['/settings', 'settings']]
    : user.role === 'NGO_MENTOR' ? [['/ngo', 'NGO Portal']] : [['/admin', 'Admin Console']]
  return (
    <aside className="sidebar">
      <h1>💰 {tr('app_name')}</h1>
      <div className="tag">{tr('tagline')}</div>
      <nav>
        {links.map(([to, key]) => (
          <NavLink key={to} to={to} end={to === '/'}
            className={({ isActive }) => (isActive ? 'active' : '')}>
            {tr(key)}
          </NavLink>
        ))}
      </nav>
      <div className="bottom">
        <select value={lang} onChange={(e) => setLanguage(e.target.value)}
          style={{ marginBottom: 8 }} aria-label="language">
          {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
        <button className="secondary" style={{ width: '100%' }} onClick={logout}>
          {tr('logout')} ({user.username})
        </button>
      </div>
    </aside>
  )
}

export default function App() {
  const { user, loading } = useStore()
  if (loading) return <div className="center-page">Loading…</div>
  if (!user) return <Auth />

  const home = user.role === 'NGO_MENTOR' ? '/ngo' : user.role === 'SUPER_ADMIN' ? '/admin' : '/'
  return (
    <div className="shell">
      <Sidebar />
      <main className="main">
        <Routes>
          {user.role === 'USER' && (
            <>
              <Route path="/" element={<Dashboard />} />
              <Route path="/assessment" element={<Assessment />} />
              <Route path="/learn" element={<Learn />} />
              <Route path="/planner" element={<Planner />} />
              <Route path="/bank" element={<BankSim />} />
              <Route path="/fraud" element={<Fraud />} />
              <Route path="/stocks" element={<Stocks />} />
              <Route path="/chat" element={<Chat />} />
              <Route path="/settings" element={<Settings />} />
            </>
          )}
          {user.role === 'NGO_MENTOR' && <Route path="/ngo" element={<NgoPortal />} />}
          {user.role === 'SUPER_ADMIN' && <Route path="/admin" element={<Admin />} />}
          <Route path="*" element={<Navigate to={home} replace />} />
        </Routes>
      </main>
    </div>
  )
}
