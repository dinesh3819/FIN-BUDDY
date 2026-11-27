import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { speak, stopSpeaking, useStore } from '../store'

function Quiz({ lesson, onDone, tr }) {
  const [answers, setAnswers] = useState(Array(lesson.quiz.length).fill(null))
  const [result, setResult] = useState(null)
  const submit = async () => {
    const r = await api(`/api/learning/lesson/${lesson.id}/quiz`, {
      method: 'POST', body: { answers },
    })
    setResult(r)
    onDone(r)
  }
  return (
    <div className="card">
      <h3>✍️ {tr('quiz')}</h3>
      {lesson.quiz.map((q, qi) => (
        <div key={qi} style={{ marginBottom: 12 }}>
          <p style={{ marginBottom: 6 }}><strong>{qi + 1}. {q.q}</strong></p>
          {q.options.map((o, oi) => (
            <button key={oi}
              className={`option-btn ${answers[qi] === oi ? 'selected' : ''}`}
              onClick={() => { const a = [...answers]; a[qi] = oi; setAnswers(a) }}>
              {o}
            </button>
          ))}
        </div>
      ))}
      {!result && (
        <button disabled={answers.some((a) => a === null)} onClick={submit}>
          {tr('check_answers')}
        </button>
      )}
      {result && (
        <div style={{ marginTop: 8 }}>
          <p className={result.passed ? 'success' : 'error'}>
            {result.correct}/{result.total} — {result.points_delta >= 0 ? '+' : ''}{result.points_delta} {tr('xp')}
          </p>
          {result.review && (
            <>
              <p className="muted">{tr('review_these')}</p>
              {result.review.map((r, i) => (
                <p key={i} className="muted">• {r.q} → <strong>{r.correct_answer}</strong></p>
              ))}
            </>
          )}
          {result.escalated_to_mentor && (
            <p className="success">🤝 A mentor has been notified and will reach out in <Link to="/chat">{tr('chat')}</Link>.</p>
          )}
        </div>
      )}
    </div>
  )
}

export default function Learn() {
  const { tr, lang, user } = useStore()
  const [plan, setPlan] = useState(null)
  const [lesson, setLesson] = useState(null)
  const [err, setErr] = useState('')
  const [speaking, setSpeaking] = useState(false)

  const loadPlan = () => api('/api/learning/plan').then(setPlan).catch((e) => setErr(e.message))
  useEffect(() => { loadPlan() }, [])

  const openLesson = async (id) => {
    stopSpeaking(); setSpeaking(false)
    setLesson(await api(`/api/learning/lesson/${id}`))
  }
  const regenerate = async () => {
    setPlan(await api('/api/learning/plan/regenerate', { method: 'POST' }))
    setLesson(null)
  }

  if (err) return <div className="card"><p className="error">{err}</p>
    {user.literacy_tier === 'unassessed' && <Link className="btn" to="/assessment">{tr('take_assessment')}</Link>}</div>
  if (!plan) return <div className="card">Loading…</div>

  if (lesson) {
    return (
      <>
        <button className="secondary" onClick={() => { stopSpeaking(); setLesson(null); loadPlan() }}>← {tr('back')}</button>
        <div className="card" style={{ marginTop: 12 }}>
          <h2>{lesson.title}</h2>
          {lesson.story && (
            <div style={{ margin: '12px 0', padding: '12px 14px', background: '#f0f7f3',
              borderLeft: '4px solid var(--accent)', borderRadius: 8, lineHeight: 1.7, fontStyle: 'italic' }}>
              📖 {lesson.story}
            </div>
          )}
          <h3 style={{ marginTop: 12 }}>💡 The lesson</h3>
          <p style={{ margin: '8px 0', lineHeight: 1.7 }}>{lesson.body}</p>
          <button className="secondary" onClick={() => {
            if (speaking) { stopSpeaking(); setSpeaking(false) }
            else { speak(`${lesson.story} ${lesson.body}`, lang); setSpeaking(true) }
          }}>
            {speaking ? tr('stop_listening') : tr('listen')}
          </button>
        </div>
        <Quiz lesson={lesson} tr={tr} onDone={() => {}} />
      </>
    )
  }

  return (
    <>
      <div className="card">
        <h2>📚 {tr('my_plan')}</h2>
        <div className="muted">{plan.generated_reason}</div>
        <div className="progressbar"><div style={{ width: `${plan.progress_pct}%` }} /></div>
        <div className="muted">{plan.progress_pct}% {tr('progress')}</div>
        <button className="secondary" style={{ marginTop: 8 }} onClick={regenerate}>
          🔄 {tr('regenerate_plan')}
        </button>
      </div>
      {plan.modules.map((m) => (
        <div className="card" key={m.id}>
          {m.chapter && <div className="muted">{m.id === 'm_remedial' ? '🎯 Focus' : `📖 ${m.chapter}`}</div>}
          <h3>{m.title}</h3>
          {m.lessons.map((l) => (
            <button key={l.id} className="big secondary" onClick={() => openLesson(l.id)}>
              {l.completed ? '✅' : '⬜'} {l.title}
            </button>
          ))}
        </div>
      ))}
    </>
  )
}
