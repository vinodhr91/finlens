const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class AuthError extends Error {
  constructor(kind) { super(`${kind} token required`); this.kind = kind }
}

export const tokens = {
  get access() { return localStorage.getItem('finlens.access') || '' },
  set access(v) { localStorage.setItem('finlens.access', v) },
  get reviewer() { return localStorage.getItem('finlens.reviewer') || '' },
  set reviewer(v) { localStorage.setItem('finlens.reviewer', v) },
}

async function request(path, { method = 'GET', body, kind = 'access' } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (tokens.access) headers['X-FinLens-Token'] = tokens.access
  if (tokens.reviewer) headers['X-FinLens-Reviewer'] = tokens.reviewer
  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined })
  } catch {
    throw new Error('Cannot reach the FinLens API. Is the backend running?')
  }
  if (res.status === 401) throw new AuthError(kind)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `API error (${res.status})`)
  return data
}

export const api = {
  audit: (ticker, mode) => request(`/api/audit/${encodeURIComponent(ticker)}?lens=all&mode=${mode}`),
  flag: (auditId, metricKey, note) => request('/api/flag', { method: 'POST', body: { audit_id: auditId, metric_key: metricKey, note } }),
  reviewQueue: () => request('/api/review/queue', { kind: 'reviewer' }),
  submitReview: (body) => request('/api/review', { method: 'POST', body, kind: 'reviewer' }),
  evals: () => request('/api/evals', { kind: 'reviewer' }),
}
