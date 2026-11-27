import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useStore } from '../store'

export default function Dashboard() {
  const { user, tr } = useStore()
  const [wallet, setWallet] = useState(null)
  const [updates, setUpdates] = useState([])
  const [txns, setTxns] = useState([])

  useEffect(() => {
    api('/api/wallet').then(setWallet).catch(() => {})
    api('/api/planner/updates').then((r) => setUpdates(r.updates)).catch(() => {})
    api('/api/wallet/transactions').then((r) => setTxns(r.transactions.slice(0, 5))).catch(() => {})
  }, [])

  return (
    <>
      <h2 style={{ marginBottom: 14 }}>{tr('welcome')}, {user.name} 👋</h2>
      {user.literacy_tier === 'unassessed' && (
        <div className="card" style={{ borderColor: 'var(--accent)' }}>
          <h3>📝 {tr('take_assessment')}</h3>
          <p className="muted" style={{ marginBottom: 10 }}>{tr('assessment_intro')}</p>
          <Link className="btn" to="/assessment">{tr('start')}</Link>
        </div>
      )}
      <div className="row">
        <div className="card stat"><div className="num">🪙 {wallet?.coins ?? '—'}</div><div className="lbl">{tr('coins')}</div></div>
        <div className="card stat"><div className="num">⭐ {wallet?.xp ?? '—'}</div><div className="lbl">{tr('xp')}</div></div>
        <div className="card stat"><div className="num">Lv {wallet?.level ?? '—'}</div><div className="lbl">{tr('level')}</div></div>
        <div className="card stat">
          <div className="num"><span className={`badge ${user.literacy_tier}`}>{user.literacy_tier}</span></div>
          <div className="lbl">{tr('tier')}</div>
        </div>
      </div>
      <div className="card">
        <h3>📰 {tr('updates')}</h3>
        {updates.map((u, i) => (
          <div key={i} style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
            <span className={`badge ${u.tag === 'alert' ? 'bad' : 'ok'}`}>{u.tag}</span>{' '}
            <strong>{u.title}</strong>
            <div className="muted">{u.body}</div>
          </div>
        ))}
      </div>
      {txns.length > 0 && (
        <div className="card">
          <h3>🧾 Recent activity</h3>
          <table><tbody>
            {txns.map((t, i) => (
              <tr key={i}>
                <td>{t.reason}</td>
                <td style={{ color: t.coins >= 0 ? 'var(--ok)' : 'var(--danger)' }}>
                  {t.coins >= 0 ? '+' : ''}{t.coins} 🪙
                </td>
              </tr>
            ))}
          </tbody></table>
        </div>
      )}
    </>
  )
}
