import { useState } from 'react'

export default function TickerSearch({ onSubmit, error }) {
  const [q, setQ] = useState('')
  const submit = (e) => {
    e.preventDefault()
    const t = q.trim().toUpperCase()
    if (t) onSubmit(t)
  }
  return (
    <div className="w-full max-w-[640px]">
      <form onSubmit={submit} className="glass flex items-center gap-2 rounded-full py-2 pl-5 pr-2">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2" aria-hidden="true">
          <circle cx="11" cy="11" r="7" /><path d="M16.5 16.5L21 21" />
        </svg>
        <label htmlFor="ticker" className="sr-only">Ticker</label>
        <input id="ticker" value={q} onChange={(e) => setQ(e.target.value.toUpperCase())} autoComplete="off" spellCheck="false"
          placeholder="Enter any US Ticker (e.g., AAPL, MSFT, TSLA)"
          className="h-11 min-w-0 flex-1 bg-transparent text-base text-slate-50 outline-none placeholder:text-slate-500" />
        <button type="submit" className="btn-primary">Audit Stock</button>
      </form>
      {error && <p role="alert" className="mt-3 text-sm text-slate-300">{error}</p>}
    </div>
  )
}
