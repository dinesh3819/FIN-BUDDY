import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

const CONF_META = {
  high: { icon: '🟢', cls: 'ok' },
  medium: { icon: '🟡', cls: 'bad' },
  low: { icon: '🔴', cls: 'bad' },
}

function ConfidenceTag({ m, tr }) {
  const meta = CONF_META[m.confidence_level] || CONF_META.low
  const caveatText = {
    verify: tr('caveat_verify'),
    low_confidence: tr('caveat_low'),
    not_advice: tr('caveat_not_advice'),
  }[m.caveat]
  return (
    <div style={{ marginTop: 6 }}>
      <span className={`badge ${meta.cls}`} title={tr('confidence')}>
        {meta.icon} {tr('confidence')}: {Math.round(m.confidence * 100)}%
      </span>
      {caveatText && <div className="muted" style={{ marginTop: 4, fontSize: 12 }}>⚠️ {caveatText}</div>}
    </div>
  )
}

function ChatWindow({ messages, onSend, placeholder, disabled, tr }) {
  const [text, setText] = useState('')
  const logRef = useRef(null)
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [messages])
  const send = () => { if (text.trim()) { onSend(text); setText('') } }
  return (
    <div className="chatbox">
      <div className="chatlog" ref={logRef}>
        {messages.map((m) => (
          <div key={m.id} className={`bubble ${m.sender_type}`}>
            {m.sender_type !== 'user' && <div className="who">{m.sender_type === 'ai' ? '🤖 FinBuddy' : m.sender_type === 'mentor' ? '🤝 Mentor' : 'ℹ️'}</div>}
            {m.text}
            {m.sender_type === 'ai' && m.confidence_level && <ConfidenceTag m={m} tr={tr} />}
          </div>
        ))}
      </div>
      <div className="row">
        <input style={{ flex: 1, marginBottom: 0 }} value={text} placeholder={placeholder}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()} />
        <button disabled={disabled} onClick={send}>{tr('send')}</button>
      </div>
    </div>
  )
}

export default function Chat() {
  const { tr } = useStore()
  const [tab, setTab] = useState('ai')
  const [aiMsgs, setAiMsgs] = useState([])
  const [ngoMsgs, setNgoMsgs] = useState([])
  const [ngoStatus, setNgoStatus] = useState(null)
  const poll = useRef(null)

  useEffect(() => {
    api('/api/chat/ai/history').then((r) => setAiMsgs(r.messages))
    api('/api/chat/ngo/status').then(setNgoStatus)
  }, [])

  useEffect(() => {
    if (tab === 'ngo') {
      const loadNgo = () => api('/api/chat/ngo/history').then((r) => setNgoMsgs(r.messages)).catch(() => {})
      loadNgo()
      poll.current = setInterval(loadNgo, 4000)
      return () => clearInterval(poll.current)
    }
  }, [tab])

  const sendAi = async (text) => {
    setAiMsgs((m) => [...m, { id: `tmp${Date.now()}`, sender_type: 'user', text }])
    const r = await api('/api/chat/ai', { method: 'POST', body: { text } })
    setAiMsgs((m) => [...m, r.reply])
  }
  const sendNgo = async (text) => {
    const r = await api('/api/chat/ngo', { method: 'POST', body: { text } })
    setNgoMsgs((m) => [...m, r.message])
  }

  return (
    <>
      <div className="row" style={{ marginBottom: 12 }}>
        <button className={tab === 'ai' ? '' : 'secondary'} onClick={() => setTab('ai')}>🤖 {tr('ai_tab')}</button>
        <button className={tab === 'ngo' ? '' : 'secondary'} onClick={() => setTab('ngo')}>
          🤝 {tr('ngo_tab')} {ngoStatus?.has_case && '🔴'}
        </button>
      </div>
      <div className="card">
        {tab === 'ai' ? (
          <ChatWindow messages={aiMsgs} onSend={sendAi} placeholder={tr('type_message')} tr={tr} />
        ) : ngoStatus?.has_case ? (
          <>
            <p className="muted" style={{ marginBottom: 8 }}>📋 {ngoStatus.reason}</p>
            <ChatWindow messages={ngoMsgs} onSend={sendNgo} placeholder={tr('type_message')} tr={tr} />
          </>
        ) : (
          <p className="muted">{tr('no_mentor_case')}</p>
        )}
      </div>
    </>
  )
}
