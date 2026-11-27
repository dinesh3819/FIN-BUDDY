import { useEffect, useState } from 'react'
import { api } from '../api'
import { LANGUAGES } from '../i18n'
import { useStore } from '../store'

const INCOME_BRACKETS = ['<10k', '10k-30k', '30k-60k', '60k-100k', '>100k']

export default function Settings() {
  const { user, tr, setLanguage, refreshUser, lang } = useStore()
  const [fin, setFin] = useState(null)
  const [consent, setConsent] = useState(null)
  const [msg, setMsg] = useState('')

  useEffect(() => {
    api('/api/profile').then((r) => {
      setFin(r.financial || { profession: '', income_bracket: '', income_stability: '', goals: [] })
    })
    api('/api/profile/consents').then((r) => {
      const c = r.consents.find((x) => x.consent_type === 'ngo_share')
      setConsent(c ? c.granted : false)
    })
  }, [])

  const saveFin = async () => {
    const r = await api('/api/profile/financial', { method: 'PUT', body: fin })
    setMsg(r.adaptation_triggered ? `✅ ${tr('save')} — ${tr('adaptation_note')}` : `✅ ${tr('save')}`)
    refreshUser()
  }
  const toggleConsent = async () => {
    const next = !consent
    await api('/api/profile/consent', { method: 'POST', body: { consent_type: 'ngo_share', granted: next } })
    setConsent(next)
  }

  if (!fin) return <div className="card">Loading…</div>
  const goal = fin.goals?.[0] || { goal: '', horizon_years: 5 }

  return (
    <>
      <div className="card">
        <h2>🌏 {tr('change_language')}</h2>
        <div className="lang-grid">
          {LANGUAGES.map((l) => (
            <button key={l.code} className={l.code === lang ? '' : 'secondary'}
              onClick={() => setLanguage(l.code)}>{l.label}</button>
          ))}
        </div>
      </div>
      <div className="card">
        <h2>💼 {tr('financial_settings')}</h2>
        <p className="muted" style={{ marginBottom: 10 }}>{tr('adaptation_note')}</p>
        <label>{tr('profession')}</label>
        <input value={fin.profession} onChange={(e) => setFin({ ...fin, profession: e.target.value })} />
        <label>{tr('income')}</label>
        <select value={fin.income_bracket} onChange={(e) => setFin({ ...fin, income_bracket: e.target.value })}>
          {INCOME_BRACKETS.map((b) => <option key={b} value={b}>₹{b}</option>)}
        </select>
        <label>{tr('income_stability')}</label>
        <select value={fin.income_stability} onChange={(e) => setFin({ ...fin, income_stability: e.target.value })}>
          <option value="stable">{tr('stable')}</option>
          <option value="seasonal">{tr('seasonal')}</option>
          <option value="irregular">{tr('irregular')}</option>
        </select>
        <label>{tr('goal_q')}</label>
        <input value={goal.goal}
          onChange={(e) => setFin({ ...fin, goals: [{ ...goal, goal: e.target.value }] })} />
        <label>{tr('goal_horizon')}</label>
        <input type="number" min="1" max="40" value={goal.horizon_years}
          onChange={(e) => setFin({ ...fin, goals: [{ ...goal, horizon_years: Number(e.target.value) }] })} />
        <button onClick={saveFin}>{tr('save')}</button>
        {msg && <p className="success">{msg}</p>}
      </div>
      <div className="card">
        <h2>🤝 {tr('consent_setting')}</h2>
        <p className="muted" style={{ marginBottom: 10 }}>{tr('ngo_consent_text')}</p>
        <button className={consent ? '' : 'secondary'} onClick={toggleConsent}>
          {consent ? '✅ ON — mentors can reach out' : '❌ OFF — data stays private'}
        </button>
      </div>
    </>
  )
}
