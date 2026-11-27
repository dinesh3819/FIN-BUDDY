import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

export default function NgoPortal() {
  const { user } = useStore()
  const [cases, setCases] = useState([])
  const [detail, setDetail] = useState(null)
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [err, setErr] = useState('')
  const poll = useRef(null)
  const logRef = useRef(null)

  const loadCases = () => api('/api/ngo/cases').then((r) => setCases(r.cases)).catch((e) => setErr(e.message))
  useEffect(() => { loadCases(); const t = setInterval(loadCases, 8000); return () => clearInterval(t) }, [])
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [messages])

  const openCase = async (id) => {
    setErr('')
    try {
      setDetail(await api(`/api/ngo/cases/${id}`))
      const loadMsgs = () => api(`/api/ngo/cases/${id}/messages`).then((r) => setMessages(r.messages)).catch(() => {})
      loadMsgs()
      clearInterval(poll.current)
      poll.current = setInterval(loadMsgs, 4000)
    } catch (e) { setErr(e.message) }
  }
  useEffect(() => () => clearInterval(poll.current), [])

  const accept = async () => {
    await api(`/api/ngo/cases/${detail.case_id}/accept`, { method: 'POST' })
    openCase(detail.case_id)
    loadCases()
  }
  const send = async () => {
    if (!text.trim()) return
    try {
      await api(`/api/ngo/cases/${detail.case_id}/message`, { method: 'POST', body: { text } })
      setText('')
      const r = await api(`/api/ngo/cases/${detail.case_id}/messages`)
      setMessages(r.messages)
    } catch (e) { setErr(e.message) }
  }
  const resolve = async () => {
    await api(`/api/ngo/cases/${detail.case_id}/resolve`, { method: 'POST' })
    setDetail(null)
    loadCases()
  }

  const myCase = detail && cases.find((c) => c.case_id === detail.case_id)
  const accepted = myCase?.mine && myCase?.status === 'active'

  return (
    <div className="row" style={{ alignItems: 'flex-start' }}>
      <div className="card" style={{ flex: '0 0 300px' }}>
        <h2>📥 Case Queue</h2>
        <p className="muted" style={{ marginBottom: 8 }}>Mentor: {user.name}</p>
        {err && <p className="error">{err}</p>}
        {cases.length === 0 && <p className="muted">No open cases. 🎉</p>}
        {cases.map((c) => (
          <button key={c.case_id} className="big secondary" onClick={() => openCase(c.case_id)}>
            {c.status === 'active' ? '💬' : '🚨'} <strong>{c.user_name}</strong> ({c.language})<br />
            <span className="muted">{c.reason}</span>
          </button>
        ))}
      </div>
      <div className="card" style={{ flex: 1, minWidth: 320 }}>
        {!detail ? <p className="muted">Select a case to view the dossier and chat.</p> : (
          <>
            <h2>👤 {detail.user.name} <span className={`badge ${detail.user.tier}`}>{detail.user.tier}</span> <span className="badge ok">{detail.user.language}</span></h2>
            <p className="muted" style={{ margin: '6px 0' }}>📝 {detail.reason}</p>
            <h3 style={{ marginTop: 10 }}>🔍 Dossier</h3>
            {detail.dossier.struggles?.map((s, i) => (
              <p key={i}>• Struggling with <strong>{s.concept}</strong> ({s.attempts} attempts)</p>
            ))}
            {detail.dossier.recent_quizzes?.length > 0 && (
              <p className="muted" style={{ marginTop: 6 }}>
                Recent quizzes: {detail.dossier.recent_quizzes.map((q) => `${q.lesson}: ${q.score}`).join(' · ')}
              </p>
            )}
            {!accepted ? (
              <button style={{ marginTop: 12 }} onClick={accept}>✅ Accept case</button>
            ) : (
              <>
                <h3 style={{ marginTop: 14 }}>💬 Chat</h3>
                <div className="chatlog" style={{ height: 260 }} ref={logRef}>
                  {messages.map((m) => (
                    <div key={m.id} className={`bubble ${m.sender_type === 'mentor' ? 'user' : 'ai'}`}>
                      <div className="who">{m.sender_type === 'mentor' ? 'You' : detail.user.name}</div>
                      {m.text}
                    </div>
                  ))}
                </div>
                <div className="row" style={{ marginTop: 8 }}>
                  <input style={{ flex: 1, marginBottom: 0 }} value={text}
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && send()} />
                  <button onClick={send}>Send</button>
                  <button className="secondary" onClick={resolve}>Resolve ✔</button>
                </div>
              </>
            )}
          </>
        )}
      </div>
    </div>
  )
}
