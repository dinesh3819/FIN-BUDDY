import { useEffect, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

export default function Fraud() {
  const { tr } = useStore()
  const [content, setContent] = useState('')
  const [verdict, setVerdict] = useState(null)
  const [inbox, setInbox] = useState([])
  const [reactions, setReactions] = useState({}) // id -> outcome

  const loadInbox = () => api('/api/fraud/inbox').then((r) => setInbox(r.messages))
  useEffect(() => { loadInbox() }, [])

  const check = async () => {
    setVerdict(await api('/api/fraud/check', { method: 'POST', body: { content } }))
  }
  const react = async (id, action) => {
    const r = await api(`/api/fraud/inbox/${id}/react`, { method: 'POST', body: { action } })
    setReactions({ ...reactions, [id]: r })
    loadInbox()
  }

  const VCOLOR = { dangerous: 'bad', suspicious: 'bad', likely_safe: 'ok' }
  const VICON = { dangerous: '🔴', suspicious: '🟡', likely_safe: '🟢' }

  return (
    <>
      <div className="card">
        <h2>🛡️ {tr('fraud_shield')}</h2>
        <textarea rows="3" placeholder={tr('paste_sms')} value={content}
          onChange={(e) => setContent(e.target.value)} />
        <button disabled={!content.trim()} onClick={check}>{tr('check_it')}</button>
        {verdict && (
          <div style={{ marginTop: 12 }}>
            <h3>{VICON[verdict.verdict]} <span className={`badge ${VCOLOR[verdict.verdict]}`}>{verdict.verdict.replace('_', ' ')}</span></h3>
            <p style={{ margin: '8px 0' }}>{verdict.advice}</p>
            {verdict.signals.map((s, i) => <p key={i} className="muted">• {s}</p>)}
          </div>
        )}
      </div>
      <div className="card">
        <h2>📨 {tr('inbox_title')}</h2>
        <p className="muted" style={{ marginBottom: 10 }}>{tr('inbox_hint')}</p>
        {inbox.length === 0 && <p className="muted">Inbox empty — check back soon, practice messages appear over time.</p>}
        {inbox.map((m) => {
          const r = reactions[m.id]
          return (
            <div key={m.id} className={`card msg-card ${m.resolved ? (m.was_fraud ? 'resolved-bad' : 'resolved-ok') : ''}`}>
              <div className="sender">📱 {m.sender}</div>
              <p style={{ margin: '6px 0' }}>{m.body}</p>
              {!m.resolved ? (
                <div className="row">
                  <button className="danger" onClick={() => react(m.id, 'clicked')}>{tr('open_link')}</button>
                  <button className="warn" onClick={() => react(m.id, 'reported')}>{tr('report_scam')}</button>
                  <button className="secondary" onClick={() => react(m.id, 'ignored')}>{tr('ignore')}</button>
                </div>
              ) : (
                <>
                  <span className={`badge ${m.was_fraud ? 'bad' : 'ok'}`}>
                    {m.was_fraud ? 'This was a SCAM' : 'This was genuine'}
                  </span>
                  <p className="muted" style={{ marginTop: 6 }}>{m.outcome || r?.outcome}</p>
                  {r && <p className={r.coins_delta >= 0 ? 'success' : 'error'}>
                    {r.coins_delta >= 0 ? '+' : ''}{r.coins_delta} 🪙, {r.xp_delta >= 0 ? '+' : ''}{r.xp_delta} ⭐
                  </p>}
                </>
              )}
            </div>
          )
        })}
      </div>
    </>
  )
}
