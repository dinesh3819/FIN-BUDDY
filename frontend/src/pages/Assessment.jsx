import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useStore } from '../store'

export default function Assessment() {
  const { tr, refreshUser } = useStore()
  const nav = useNavigate()
  const [session, setSession] = useState(null)
  const [idx, setIdx] = useState(0)
  const [answers, setAnswers] = useState([])
  const [result, setResult] = useState(null)
  const [err, setErr] = useState('')

  const start = async () => {
    setErr('')
    try {
      const r = await api('/api/assessment/start', { method: 'POST' })
      setSession(r); setIdx(0); setAnswers([])
    } catch (ex) { setErr(ex.message) }
  }

  const answer = async (choice) => {
    const next = [...answers, choice]
    setAnswers(next)
    if (next.length < session.questions.length) { setIdx(idx + 1); return }
    try {
      const r = await api('/api/assessment/submit', {
        method: 'POST', body: { session_id: session.session_id, answers: next },
      })
      setResult(r)
      await refreshUser()
    } catch (ex) { setErr(ex.message) }
  }

  if (result) {
    return (
      <div className="card">
        <h2>🎉 {tr('correct')} Score: {result.score}%</h2>
        <p>Your starting level: <span className={`badge ${result.tier}`}>{result.tier}</span></p>
        <p style={{ margin: '10px 0' }}>{result.recommendation}</p>
        <button onClick={() => nav('/learn')}>{tr('learn')} →</button>
      </div>
    )
  }

  if (!session) {
    return (
      <div className="card">
        <h2>📝 {tr('take_assessment')}</h2>
        <p style={{ margin: '10px 0' }}>{tr('assessment_intro')}</p>
        {err && <div className="error">{err}</div>}
        <button onClick={start}>{tr('start')}</button>
      </div>
    )
  }

  const q = session.questions[idx]
  return (
    <div className="card">
      <div className="muted">{idx + 1} / {session.questions.length}</div>
      <div className="progressbar"><div style={{ width: `${(idx / session.questions.length) * 100}%` }} /></div>
      <h2>{q.text}</h2>
      {q.options.map((o, i) => (
        <button key={i} className="option-btn" onClick={() => answer(i)}>{o}</button>
      ))}
      {err && <div className="error">{err}</div>}
    </div>
  )
}
