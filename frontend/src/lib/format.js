// Formatting helpers. Money uses Indian digit grouping (1,23,456).
const inrFmt = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 })

export const inr = (n) => (n === null || n === undefined || Number.isNaN(Number(n)) ? '-' : `₹${inrFmt.format(Number(n))}`)
export const num = (n) => (n === null || n === undefined ? '-' : inrFmt.format(Number(n)))
export const pct = (v, digits = 1) => (v === null || v === undefined ? '-' : `${(v * 100).toFixed(digits)}%`)
export const signed = (n) => (n > 0 ? `+${n}` : `${n}`)
export const humanize = (s) => (s || '').replace(/_/g, ' ').toLowerCase()
export const titleCase = (s) => humanize(s).replace(/\b\w/g, (c) => c.toUpperCase())
export const shortDate = (iso) => new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
export const time = (iso) => new Date(iso).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })

export const TIER_LABEL = { unassessed: 'Not assessed', low: 'Beginner', intermediate: 'Intermediate', advanced: 'Advanced', expert: 'Expert' }
export const tierLabel = (t) => TIER_LABEL[t] || titleCase(t)

// Internal model identifiers -> readable names for the UI.
export function modelLabel(id = '') {
  const parts = []
  if (/ensemble/i.test(id)) return id.includes('(production') ? 'Ensemble: TF-IDF + DistilBERT (production)' : 'Ensemble: TF-IDF + DistilBERT'
  if (/tfidf|tf-idf/i.test(id)) parts.push('TF-IDF + logistic regression')
  if (/distilbert/i.test(id)) parts.push('DistilBERT')
  const name = parts.join(' ') || id
  if (/banking77 only/i.test(id)) return `${name} (Banking77 only)`
  if (/production/i.test(id)) return `${name} (production member)`
  return name
}

export const TIER_COLOR = { unassessed: 'gray', low: 'orange', intermediate: 'yellow', advanced: 'teal', expert: 'brand' }
