const TOKEN_KEY = 'finbuddy_token'

// In production (Vercel) set VITE_API_URL to the deployed backend origin. Locally it is
// empty, so requests stay relative ("/api/...") and the Vite dev proxy forwards them.
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message)
    this.status = status
    this.fields = fields // per-field messages from 422 responses, e.g. { password: '...' }
  }
}

const FRIENDLY = {
  401: 'Your session has ended. Please sign in again.',
  403: "You don't have access to this.",
  404: "We couldn't find that.",
  429: "You're going a little fast. Please wait a moment and try again.",
  500: 'Something went wrong on our side. Please try again.',
  503: 'The service is starting up. Please try again in a few seconds.',
}

export async function api(path, { method = 'GET', body, signal } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  let resp
  try {
    resp = await fetch(API_BASE + path, {
      method, headers, signal, body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (e) {
    if (e.name === 'AbortError') throw e
    throw new ApiError("Can't reach FinBuddy. Check your connection and try again.", 0)
  }
  let data = null
  try { data = await resp.json() } catch { /* empty body */ }
  if (!resp.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : null
    if (resp.status === 401 && token && path !== '/api/auth/login') {
      clearToken()
      window.dispatchEvent(new Event('finbuddy:logout'))
    }
    throw new ApiError(detail || FRIENDLY[resp.status] || `Request failed (${resp.status})`, resp.status, data?.fields || {})
  }
  return data
}
