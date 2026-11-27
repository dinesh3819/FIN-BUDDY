import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Admin() {
  const [stats, setStats] = useState(null)
  const [ngos, setNgos] = useState([])
  const [users, setUsers] = useState([])
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [f, setF] = useState({
    email: '', username: '', password: '', name: '',
    ngo_name: '', certification_id: '', languages: 'en,hi',
  })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const load = () => {
    api('/api/admin/stats').then(setStats)
    api('/api/admin/ngo').then((r) => setNgos(r.ngos))
    api('/api/admin/users').then((r) => setUsers(r.users))
  }
  useEffect(load, [])

  const provision = async () => {
    setMsg(''); setErr('')
    try {
      const r = await api('/api/admin/ngo', {
        method: 'POST',
        body: { ...f, languages: f.languages.split(',').map((s) => s.trim()).filter(Boolean) },
      })
      setMsg(`✅ Provisioned mentor '${r.username}' for ${r.ngo_name}`)
      setF({ email: '', username: '', password: '', name: '', ngo_name: '', certification_id: '', languages: 'en,hi' })
      load()
    } catch (e) { setErr(e.message) }
  }

  return (
    <>
      <h2 style={{ marginBottom: 12 }}>🛠️ Admin Console</h2>
      {stats && (
        <div className="row">
          <div className="card stat"><div className="num">{stats.total_users}</div><div className="lbl">Users</div></div>
          <div className="card stat"><div className="num">{stats.total_mentors}</div><div className="lbl">Mentors</div></div>
          <div className="card stat"><div className="num">{stats.open_cases}</div><div className="lbl">Open cases</div></div>
          <div className="card stat"><div className="num">{stats.active_cases}</div><div className="lbl">Active cases</div></div>
          <div className="card stat"><div className="num">{stats.resolved_cases}</div><div className="lbl">Resolved</div></div>
        </div>
      )}
      <div className="card">
        <h3>➕ Provision certified NGO mentor</h3>
        <p className="muted" style={{ marginBottom: 10 }}>
          NGO accounts are created here only, after offline certification — there is no public NGO signup.
        </p>
        <div className="row">
          <div style={{ flex: 1 }}><label>Name</label><input value={f.name} onChange={set('name')} /></div>
          <div style={{ flex: 1 }}><label>Email</label><input value={f.email} onChange={set('email')} /></div>
        </div>
        <div className="row">
          <div style={{ flex: 1 }}><label>Username</label><input value={f.username} onChange={set('username')} /></div>
          <div style={{ flex: 1 }}><label>Password</label><input type="password" value={f.password} onChange={set('password')} /></div>
        </div>
        <div className="row">
          <div style={{ flex: 1 }}><label>NGO name</label><input value={f.ngo_name} onChange={set('ngo_name')} /></div>
          <div style={{ flex: 1 }}><label>Certification ID</label><input value={f.certification_id} onChange={set('certification_id')} /></div>
        </div>
        <label>Languages (comma-separated)</label>
        <input value={f.languages} onChange={set('languages')} />
        <button onClick={provision}>Provision mentor</button>
        {msg && <p className="success">{msg}</p>}
        {err && <p className="error">{err}</p>}
      </div>
      <div className="card">
        <h3>🏢 Certified NGOs</h3>
        <table>
          <thead><tr><th>Mentor</th><th>NGO</th><th>Cert ID</th><th>Languages</th><th>Active cases</th></tr></thead>
          <tbody>
            {ngos.map((n) => (
              <tr key={n.mentor_id}>
                <td>{n.name}</td><td>{n.ngo_name}</td><td>{n.certification_id}</td>
                <td>{n.languages.join(', ')}</td><td>{n.active_cases}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="card">
        <h3>👥 Users</h3>
        <table>
          <thead><tr><th>Name</th><th>Username</th><th>Tier</th><th>Language</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.name}</td><td>{u.username}</td>
                <td><span className={`badge ${u.tier}`}>{u.tier}</span></td><td>{u.language}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
