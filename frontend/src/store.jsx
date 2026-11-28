import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api'
import { t } from './i18n'

const Ctx = createContext(null)

export function StoreProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!getToken()) { setLoading(false); return }
    api('/api/auth/me')
      .then((r) => setUser(r.user))
      .catch(() => clearToken())
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (username, password) => {
    const r = await api('/api/auth/login', { method: 'POST', body: { username, password } })
    setToken(r.token)
    setUser(r.user)
    return r.user
  }, [])

  const signup = useCallback(async (body) => {
    const r = await api('/api/auth/signup', { method: 'POST', body })
    setToken(r.token)
    setUser(r.user)
    return r.user
  }, [])

  const logout = useCallback(() => { clearToken(); setUser(null) }, [])

  // An expired/invalid token anywhere in the app returns the user to sign-in.
  useEffect(() => {
    const onLogout = () => setUser(null)
    window.addEventListener('finbuddy:logout', onLogout)
    return () => window.removeEventListener('finbuddy:logout', onLogout)
  }, [])

  const setLanguage = useCallback(async (language) => {
    const r = await api('/api/profile/language', { method: 'PUT', body: { language } })
    setUser(r.user)
  }, [])

  const refreshUser = useCallback(async () => {
    const r = await api('/api/auth/me')
    setUser(r.user)
  }, [])

  const lang = user?.language || localStorage.getItem('finbuddy_lang') || 'en'
  const tr = useCallback((key) => t(lang, key), [lang])

  return (
    <Ctx.Provider value={{ user, loading, login, signup, logout, setLanguage, refreshUser, lang, tr }}>
      {children}
    </Ctx.Provider>
  )
}

export const useStore = () => useContext(Ctx)

// Browser TTS for the "Listen" option on lessons
export function speak(text, lang) {
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.lang = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN', ta: 'ta-IN', te: 'te-IN', bn: 'bn-IN' }[lang] || 'en-IN'
  u.rate = 0.95
  window.speechSynthesis.speak(u)
}
export const stopSpeaking = () => window.speechSynthesis.cancel()
