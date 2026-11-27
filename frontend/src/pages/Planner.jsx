import { useEffect, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

export default function Planner() {
  const { tr } = useStore()
  const [data, setData] = useState(null)
  const [progress, setProgress] = useState(null)
  const [checkin, setCheckin] = useState({ note: '', amount_saved: '' })
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const load = () => {
    api('/api/planner/suggestions').then(setData).catch((e) => setErr(e.message))
    api('/api/planner/progress').then(setProgress).catch(() => {})
  }
  useEffect(load, [])

  const act = async (id, action) => {
    await api(`/api/planner/plans/${id}/${action}`, { method: 'POST' })
    load()
  }
  const doCheckin = async (id) => {
    await api(`/api/planner/plans/${id}/checkin`, {
      method: 'POST',
      body: { note: checkin.note, amount_saved: Number(checkin.amount_saved) || 0 },
    })
    setMsg('✅ +5 XP')
    setCheckin({ note: '', amount_saved: '' })
    load()
  }

  if (err) return <div className="card"><p className="error">{err}</p></div>
  if (!data) return <div className="card">Loading…</div>

  const following = data.plans.find((p) => p.status === 'following')

  return (
    <>
      <div className="disclaimer"><strong>{tr('disclaimer_title')}:</strong> {data.disclaimer}</div>
      {following && progress && (
        <div className="card" style={{ borderColor: 'var(--primary)' }}>
          <h3>📈 {tr('progress')} — {following.title}</h3>
          <p>{tr('amount_saved')}: <strong>₹{progress.total_saved}</strong> / monthly target ₹{following.monthly_target}</p>
          <div className="calendar" style={{ margin: '10px 0' }}>
            {progress.calendar.map((d) => (
              <div key={d.date} className="cal-day">{d.date.slice(5)}<br />₹{d.amount_saved}</div>
            ))}
          </div>
          <div className="row">
            <input style={{ flex: 1 }} placeholder={tr('note')} value={checkin.note}
              onChange={(e) => setCheckin({ ...checkin, note: e.target.value })} />
            <input style={{ width: 120 }} type="number" placeholder="₹" value={checkin.amount_saved}
              onChange={(e) => setCheckin({ ...checkin, amount_saved: e.target.value })} />
            <button onClick={() => doCheckin(following.id)}>{tr('checkin')}</button>
          </div>
          {msg && <p className="success">{msg}</p>}
        </div>
      )}
      <h2 style={{ margin: '10px 0' }}>🗺️ {tr('suggested_plans')}</h2>
      <p className="muted" style={{ marginBottom: 10 }}>{data.optional_notice}</p>
      {data.plans.map((p) => (
        <div className="card" key={p.id}>
          <h3>{p.title} <span className="badge ok">{p.archetype}</span>
            {p.status === 'following' && <span className="badge advanced"> ★ {tr('following')}</span>}
          </h3>
          <p className="muted">🎯 {p.goal} — ₹{p.monthly_target}/month</p>
          <ol style={{ margin: '10px 0 10px 20px' }}>
            {p.steps.map((s, i) => <li key={i} style={{ marginBottom: 4 }}>{s}</li>)}
          </ol>
          {p.status !== 'following' && (
            <div className="row">
              <button onClick={() => act(p.id, 'follow')}>{tr('follow')}</button>
              <button className="secondary" onClick={() => act(p.id, 'dismiss')}>{tr('dismiss')}</button>
            </div>
          )}
        </div>
      ))}
    </>
  )
}
