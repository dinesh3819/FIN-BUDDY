import { useState } from 'react'
import { api } from '../api'
import { LANGUAGES, t } from '../i18n'
import { useStore } from '../store'

const INCOME_BRACKETS = ['<10k', '10k-30k', '30k-60k', '60k-100k', '>100k']

export default function Auth() {
  const { login, signup } = useStore()
  const [mode, setMode] = useState('login')
  const [step, setStep] = useState(0)
  const [lang, setLang] = useState(localStorage.getItem('finbuddy_lang') || 'en')
  const [err, setErr] = useState('')
  const [f, setF] = useState({
    username: '', password: '', email: '', name: '', gender: '', age: '',
    profession: '', income_bracket: '', income_stability: '', goal: '', horizon: 5,
    ngo_consent: null,
  })
  const tr = (k) => t(lang, k)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const doLogin = async (e) => {
    e.preventDefault()
    setErr('')
    try { await login(f.username, f.password) } catch (ex) { setErr(ex.message) }
  }

  const doSignup = async (consent) => {
    setErr('')
    try {
      await signup({
        email: f.email, username: f.username, password: f.password, name: f.name,
        gender: f.gender, age: Number(f.age), language: lang, ngo_consent: consent,
      })
      // second-tier profile right after account creation
      await api('/api/profile/financial', {
        method: 'PUT',
        body: {
          profession: f.profession, income_bracket: f.income_bracket,
          income_stability: f.income_stability,
          goals: f.goal ? [{ goal: f.goal, horizon_years: Number(f.horizon) }] : [],
        },
      })
      window.location.href = '/assessment'
    } catch (ex) { setErr(ex.message); setStep(1) }
  }

  if (mode === 'login') {
    return (
      <div className="center-page">
        <div className="card auth-card">
          <h2>💰 {tr('app_name')} — {tr('login')}</h2>
          <form onSubmit={doLogin}>
            <label>{tr('username')}</label>
            <input value={f.username} onChange={set('username')} autoFocus />
            <label>{tr('password')}</label>
            <input type="password" value={f.password} onChange={set('password')} />
            {err && <div className="error">{err}</div>}
            <button type="submit" style={{ width: '100%' }}>{tr('login')}</button>
          </form>
          <p className="muted" style={{ marginTop: 10 }}>
            New here?{' '}
            <a href="#" onClick={(e) => { e.preventDefault(); setMode('signup'); setStep(0) }}>{tr('signup')}</a>
          </p>
        </div>
      </div>
    )
  }

  const steps = [
    // 0: language
    <>
      <h2>🌏 {tr('choose_language')}</h2>
      <div className="lang-grid">
        {LANGUAGES.map((l) => (
          <button key={l.code} className={l.code === lang ? '' : 'secondary'}
            onClick={() => { setLang(l.code); localStorage.setItem('finbuddy_lang', l.code) }}>
            {l.label}
          </button>
        ))}
      </div>
      <button style={{ width: '100%', marginTop: 14 }} onClick={() => setStep(1)}>{tr('next')}</button>
    </>,
    // 1: identity
    <>
      <h2>👤 {tr('signup')}</h2>
      <label>{tr('name')}</label><input value={f.name} onChange={set('name')} />
      <label>{tr('email')}</label><input type="email" value={f.email} onChange={set('email')} />
      <label>{tr('username')}</label><input value={f.username} onChange={set('username')} />
      <label>{tr('password')}</label><input type="password" value={f.password} onChange={set('password')} />
      <div className="row">
        <div style={{ flex: 1 }}>
          <label>{tr('gender')}</label>
          <select value={f.gender} onChange={set('gender')}>
            <option value="">—</option><option value="female">F</option>
            <option value="male">M</option><option value="other">Other</option>
          </select>
        </div>
        <div style={{ flex: 1 }}>
          <label>{tr('age')} (18+)</label>
          <input type="number" min="18" max="100" value={f.age} onChange={set('age')} />
        </div>
      </div>
      {err && <div className="error">{err}</div>}
      <div className="row">
        <button className="secondary" onClick={() => setStep(0)}>{tr('back')}</button>
        <button style={{ flex: 1 }} disabled={!f.name || !f.email || !f.username || f.password.length < 6 || Number(f.age) < 18}
          onClick={() => setStep(2)}>{tr('next')}</button>
      </div>
    </>,
    // 2: financial background
    <>
      <h2>💼 {tr('financial_settings')}</h2>
      <label>{tr('profession')}</label>
      <input value={f.profession} onChange={set('profession')} placeholder="e.g. farmer, student, shop owner" />
      <label>{tr('income')}</label>
      <select value={f.income_bracket} onChange={set('income_bracket')}>
        <option value="">—</option>
        {INCOME_BRACKETS.map((b) => <option key={b} value={b}>₹{b}</option>)}
      </select>
      <label>{tr('income_stability')}</label>
      <select value={f.income_stability} onChange={set('income_stability')}>
        <option value="">—</option>
        <option value="stable">{tr('stable')}</option>
        <option value="seasonal">{tr('seasonal')}</option>
        <option value="irregular">{tr('irregular')}</option>
      </select>
      <label>{tr('goal_q')}</label>
      <input value={f.goal} onChange={set('goal')} placeholder="e.g. save for my child's education" />
      <label>{tr('goal_horizon')}</label>
      <input type="number" min="1" max="40" value={f.horizon} onChange={set('horizon')} />
      <div className="row">
        <button className="secondary" onClick={() => setStep(1)}>{tr('back')}</button>
        <button style={{ flex: 1 }} disabled={!f.income_bracket || !f.income_stability}
          onClick={() => setStep(3)}>{tr('next')}</button>
      </div>
    </>,
    // 3: NGO consent (plain-language, explicit)
    <>
      <h2>🤝 {tr('ngo_consent_title')}</h2>
      <p style={{ marginBottom: 14 }}>{tr('ngo_consent_text')}</p>
      {err && <div className="error">{err}</div>}
      <button className="big" onClick={() => doSignup(true)}>✅ {tr('yes_connect')}</button>
      <button className="big secondary" onClick={() => doSignup(false)}>❌ {tr('no_thanks')}</button>
      <button className="secondary" onClick={() => setStep(2)}>{tr('back')}</button>
    </>,
  ]

  return (
    <div className="center-page">
      <div className="card auth-card">
        {steps[step]}
        <p className="muted" style={{ marginTop: 10 }}>
          <a href="#" onClick={(e) => { e.preventDefault(); setMode('login') }}>{tr('login')}</a>
        </p>
      </div>
    </div>
  )
}
