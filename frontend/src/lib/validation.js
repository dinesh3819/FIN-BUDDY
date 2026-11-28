// Client-side validation. Mirrors backend/app/schemas.py so users see the same rules
// before submitting; the server re-validates everything regardless.
export const LIMITS = { message: 1000, longText: 2000, note: 280, shortText: 120, goal: 160 }

const USERNAME = /^[A-Za-z0-9_.-]{3,32}$/
const NAME = /^[^\d<>{}[\]\\/@#$%^*=+|~`]+$/
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/
const CERT = /^[A-Z0-9][A-Z0-9-]{3,39}$/

export const rules = {
  required: (label) => (v) => (v === null || v === undefined || String(v).trim() === '' ? `${label} is required` : null),
  name: (v) => {
    const s = (v || '').trim()
    if (s.length < 2) return 'Enter your full name (at least 2 characters)'
    if (s.length > 80) return 'Name must be at most 80 characters'
    return NAME.test(s) ? null : 'Use letters and spaces only'
  },
  email: (v) => (EMAIL.test((v || '').trim()) ? null : 'Enter a valid email address'),
  username: (v) => (USERNAME.test((v || '').trim()) ? null : 'Use 3-32 letters, numbers, dots, dashes or underscores'),
  password: (v) => {
    if (!v || v.length < 8) return 'Use at least 8 characters'
    if (v.length > 128) return 'Use at most 128 characters'
    if (!/[A-Za-z]/.test(v) || !/\d/.test(v)) return 'Include at least one letter and one number'
    return null
  },
  age: (v) => (Number.isInteger(Number(v)) && Number(v) >= 18 && Number(v) <= 100 ? null : 'You must be between 18 and 100'),
  maxLen: (label, n) => (v) => ((v || '').length > n ? `${label} must be at most ${n} characters` : null),
  goal: (v) => {
    const s = (v || '').trim()
    if (!s) return null // optional
    if (s.length < 3) return 'Describe your goal in a few words'
    return s.length > LIMITS.goal ? `Keep it under ${LIMITS.goal} characters` : null
  },
  years: (v) => (Number.isInteger(Number(v)) && Number(v) >= 1 && Number(v) <= 40 ? null : 'Choose between 1 and 40 years'),
  amount: (max) => (v) => {
    const n = Number(v)
    if (v === '' || v === null || Number.isNaN(n)) return 'Enter an amount'
    if (n < 0) return 'Amount cannot be negative'
    return n > max ? `Amount must be at most ₹${max.toLocaleString('en-IN')}` : null
  },
  certification: (v) => (CERT.test((v || '').trim().toUpperCase()) ? null : 'Use capital letters, numbers and dashes, e.g. NGO-IND-2026-0001'),
}

// Password strength 0-4 for the meter on the signup form.
export function passwordStrength(v = '') {
  let s = 0
  if (v.length >= 8) s += 1
  if (v.length >= 12) s += 1
  if (/[A-Za-z]/.test(v) && /\d/.test(v)) s += 1
  if (/[^A-Za-z0-9]/.test(v) || (/[a-z]/.test(v) && /[A-Z]/.test(v))) s += 1
  return s
}
