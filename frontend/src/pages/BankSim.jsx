import { useEffect, useState } from 'react'
import { api } from '../api'
import { speak, useStore } from '../store'

export default function BankSim() {
  const { tr, lang } = useStore()
  const [flows, setFlows] = useState([])
  const [session, setSession] = useState(null)   // {id, context}
  const [stage, setStage] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [completed, setCompleted] = useState(null)
  const [value, setValue] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const loadFlows = () => api('/api/bank/flows').then((r) => setFlows(r.flows))
  useEffect(() => { loadFlows() }, [])

  const start = async (flowId) => {
    setFeedback(null); setCompleted(null); setError(''); setValue('')
    const r = await api(`/api/bank/${flowId}/start`, { method: 'POST' })
    setSession({ id: r.session_id, context: r.context })
    setStage(r.stage)
  }

  const respond = async (payload) => {
    if (busy) return
    setBusy(true); setError('')
    try {
      const r = await api(`/api/bank/session/${session.id}/respond`, { method: 'POST', body: payload })
      if (!r.accepted) { setError(r.error); setStage(r.stage); return }
      setFeedback(r.feedback && Object.keys(r.feedback).length ? r.feedback : null)
      setValue('')
      if (r.completed) { setCompleted(r.completed); setStage(null); loadFlows() }
      else setStage(r.stage)
    } finally { setBusy(false) }
  }

  const exit = () => { setSession(null); setStage(null); setCompleted(null); setFeedback(null); loadFlows() }

  // -------- completion screen
  if (completed) {
    return (
      <>
        <button className="secondary" onClick={exit}>← {tr('back')}</button>
        <div className="card" style={{ marginTop: 12, borderColor: 'var(--primary)' }}>
          <h2>{completed.text}</h2>
          <p className="success">Score: {completed.score.correct}/{completed.score.total} correct ·
            earned {completed.coins_earned >= 0 ? '+' : ''}{completed.coins_earned} 🪙, {completed.xp_earned} ⭐</p>
          <h3 style={{ marginTop: 12 }}>📄 What you received</h3>
          <table><tbody>
            {Object.entries(completed.artifacts).map(([k, v]) => (
              <tr key={k}><td><strong>{k}</strong></td><td>{v}</td></tr>
            ))}
          </tbody></table>
          <button style={{ marginTop: 12 }} onClick={exit}>Done</button>
        </div>
      </>
    )
  }

  // -------- active stage
  if (stage) {
    const fb = feedback
    return (
      <>
        <button className="secondary" onClick={exit}>← {tr('back')}</button>
        <div className="card" style={{ marginTop: 12 }}>
          <div className="muted">Step {stage.progress + 1} / {stage.total}
            {stage.category && <> · <span className="badge ok">{stage.category}</span></>}</div>
          <div className="progressbar"><div style={{ width: `${(stage.progress / stage.total) * 100}%` }} /></div>
          {stage.mood_note && <div className="disclaimer">🏦 {stage.mood_note}</div>}

          {fb && (
            <div className={fb.correct ? 'success' : 'error'} style={{ margin: '8px 0' }}>
              {fb.correct ? '✅' : '⚠️'} {fb.explanation}
              {typeof fb.coins_delta === 'number' &&
                <span> ({fb.coins_delta >= 0 ? '+' : ''}{fb.coins_delta} 🪙)</span>}
              {fb.escalated_to_mentor && <div>🤝 A mentor has been notified to help you.</div>}
            </div>
          )}

          {stage.context_note && <div className="disclaimer">{stage.context_note}</div>}

          {stage.kind === 'narration' && (
            <>
              <h2>{stage.speaker}</h2>
              <p style={{ margin: '10px 0', lineHeight: 1.7 }}>{stage.text}</p>
              <button onClick={() => respond({})} disabled={busy}>{tr('next')} →</button>
            </>
          )}

          {stage.kind === 'input' && (
            <>
              <h2>{stage.prompt}</h2>
              <input type={stage.numeric ? 'number' : 'text'} value={value}
                onChange={(e) => setValue(e.target.value)} autoFocus
                onKeyDown={(e) => e.key === 'Enter' && respond({ value })} />
              {error && <div className="error">{error}</div>}
              <button onClick={() => respond({ value })} disabled={busy || !value}>{tr('submit')}</button>
            </>
          )}

          {stage.kind === 'choice' && (
            <>
              <h2>{stage.prompt}</h2>
              {stage.options.map((o, i) => (
                <button key={i} className="option-btn" disabled={busy}
                  onClick={() => { respond({ choice: i }); speak(o.text, lang) }}>{o.text}</button>
              ))}
              {error && <div className="error">{error}</div>}
            </>
          )}
        </div>
      </>
    )
  }

  // -------- flow chooser
  return (
    <>
      <h2 style={{ marginBottom: 8 }}>🏦 {tr('bank_sim')}</h2>
      <p className="muted" style={{ marginBottom: 12 }}>
        A realistic operations simulator. Real staff, documents, compliance checks and the occasional
        hiccup — every choice is scored, and mistakes gently steer your lessons.
      </p>
      {flows.map((f) => (
        <div className="card" key={f.id}>
          <h3>{f.completed ? '✅' : '🏦'} {f.title}</h3>
          <p className="muted">{f.description}</p>
          <button onClick={() => start(f.id)}>{f.completed ? '🔄 Practice again' : `▶ ${tr('start')}`}</button>
        </div>
      ))}
    </>
  )
}
