import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'

export default function Stocks() {
  const { tr, user } = useStore()
  const [market, setMarket] = useState(null)
  const [portfolio, setPortfolio] = useState(null)
  const [qty, setQty] = useState({})
  const [msg, setMsg] = useState('')
  const [locked, setLocked] = useState(false)
  const timer = useRef(null)

  const load = async () => {
    try {
      setMarket(await api('/api/sim/stocks/market'))
      setPortfolio(await api('/api/sim/stocks/portfolio'))
    } catch (e) {
      if (e.status === 403) setLocked(true)
    }
  }
  useEffect(() => {
    load()
    timer.current = setInterval(load, 5000)
    return () => clearInterval(timer.current)
  }, [])

  const order = async (symbol, side) => {
    setMsg('')
    try {
      const r = await api('/api/sim/stocks/order', {
        method: 'POST', body: { symbol, side, quantity: Number(qty[symbol]) || 1 },
      })
      setMsg(`${side === 'buy' ? '🟢 Bought' : '🔴 Sold'} ${r.quantity} ${r.symbol} @ ${r.price}` +
        (r.behavior_flag === 'panic_sell' ? ' — ⚠️ selling in a crash locks in losses!' : ''))
      load()
    } catch (e) { setMsg(`❌ ${e.message}`) }
  }

  if (locked) {
    return <div className="card"><h2>🔒 {tr('stocks')}</h2>
      <p style={{ marginTop: 8 }}>{tr('locked_stocks')}</p>
      <p className="muted">Current level: <span className={`badge ${user.literacy_tier}`}>{user.literacy_tier}</span> — reach <strong>advanced</strong> by completing lessons and re-taking the assessment.</p></div>
  }
  if (!market) return <div className="card">Loading…</div>

  return (
    <>
      <div className="disclaimer">Practice market with simulated prices and FinBuddy coins — not real money, not investment advice.</div>
      {market.phase === 'crash' && <div className="phase-crash">{tr('crash_warning')}</div>}
      {market.phase === 'recovery' && <div className="phase-recovery">{tr('recovery_note')}</div>}
      <div className="card">
        <h2>📊 {tr('market')} <span className="muted">(tick {market.tick})</span></h2>
        <table>
          <thead><tr><th>Stock</th><th>Price</th><th>vs base</th><th>Qty</th><th></th></tr></thead>
          <tbody>
            {market.stocks.map((s) => {
              const chg = ((s.price - s.base) / s.base) * 100
              return (
                <tr key={s.symbol}>
                  <td><strong>{s.symbol}</strong><br /><span className="muted">{s.name}</span></td>
                  <td>🪙 {s.price}</td>
                  <td style={{ color: chg >= 0 ? 'var(--ok)' : 'var(--danger)' }}>
                    {chg >= 0 ? '▲' : '▼'} {Math.abs(chg).toFixed(1)}%
                  </td>
                  <td><input style={{ width: 64, marginBottom: 0 }} type="number" min="1"
                    value={qty[s.symbol] || ''} placeholder="1"
                    onChange={(e) => setQty({ ...qty, [s.symbol]: e.target.value })} /></td>
                  <td>
                    <button onClick={() => order(s.symbol, 'buy')}>{tr('buy')}</button>{' '}
                    <button className="danger" onClick={() => order(s.symbol, 'sell')}>{tr('sell')}</button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {msg && <p style={{ marginTop: 8 }}>{msg}</p>}
      </div>
      {portfolio && (
        <div className="card">
          <h2>💼 {tr('portfolio')}</h2>
          <p>🪙 Cash: <strong>{portfolio.cash_coins}</strong> | Holdings value: <strong>{portfolio.holdings_value}</strong></p>
          {portfolio.holdings.length > 0 && (
            <table style={{ marginTop: 8 }}>
              <thead><tr><th>Stock</th><th>Qty</th><th>Avg</th><th>Now</th><th>P&L</th></tr></thead>
              <tbody>
                {portfolio.holdings.map((h) => (
                  <tr key={h.symbol}>
                    <td>{h.symbol}</td><td>{h.quantity}</td><td>{h.avg_price}</td><td>{h.current_price}</td>
                    <td style={{ color: h.pnl_pct >= 0 ? 'var(--ok)' : 'var(--danger)' }}>{h.pnl_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="disclaimer" style={{ marginTop: 10 }}>🧠 {portfolio.behavior_insight}</p>
        </div>
      )}
    </>
  )
}
