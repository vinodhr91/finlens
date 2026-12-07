import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, AuthError } from '../api/client.js'
import StockHeader from '../components/results/StockHeader.jsx'
import FrameworkCard from '../components/results/FrameworkCard.jsx'
import ModeToggle from '../components/results/ModeToggle.jsx'
import ResultsSkeleton from '../components/results/ResultsSkeleton.jsx'
import LensPills from '../components/shared/LensPills.jsx'
import TokenGate from '../components/shared/TokenGate.jsx'
import DemoCards from '../components/landing/DemoCards.jsx'

export default function ResultsPage() {
  const { ticker } = useParams()
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const lens = params.get('lens') || 'all'
  const mode = params.get('mode') || 'live'
  const [state, setState] = useState({ loading: true, data: null, error: null, auth: false })

  const load = useCallback(() => {
    setState({ loading: true, data: null, error: null, auth: false })
    api.audit(ticker, mode)
      .then((data) => setState({ loading: false, data, error: null, auth: false }))
      .catch((e) => setState({ loading: false, data: null, error: e.message, auth: e instanceof AuthError }))
  }, [ticker, mode])

  useEffect(load, [load])

  const set = (k, v) => { const p = new URLSearchParams(params); p.set(k, v); setParams(p, { replace: true }) }
  const single = lens !== 'all'
  const cards = state.data ? state.data.cards.filter((c) => !single || c.lens === lens) : []

  return (
    <section className="flex flex-col gap-5 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button className="btn-ghost" onClick={() => navigate('/')}>← New search</button>
        <ModeToggle value={mode} onChange={(v) => set('mode', v)} />
      </div>

      {state.auth && <TokenGate onSaved={load} />}
      {state.loading && <ResultsSkeleton />}
      {state.error && !state.auth && (
        <div className="glass rounded-[22px] p-8">
          <h2 className="text-lg font-semibold text-slate-50">We couldn&apos;t load {ticker}</h2>
          <p className="mt-1 text-sm text-slate-400">{state.error}</p>
          <p className="mt-6 mb-3 text-sm text-slate-300">Try a sample instead:</p>
          <DemoCards onPick={(t) => navigate(`/audit/${t}?lens=${lens}&mode=${mode}`)} />
        </div>
      )}

      {state.data && (
        <>
          <StockHeader header={state.data.header} lens={lens} />
          <LensPills value={lens} onChange={(v) => set('lens', v)} />
          <div className={`grid gap-4 ${single ? 'max-w-[860px]' : 'md:grid-cols-2'}`}>
            {cards.map((c) => (
              <FrameworkCard key={c.lens} card={c} single={single}
                onFlag={state.data.audit_id ? (key) => api.flag(state.data.audit_id, key) : undefined} />
            ))}
          </div>
          <p className="text-xs text-slate-500">
            Financials: SEC EDGAR 10-K filings. Prices: Yahoo Finance via yfinance. All ratios computed in Python from those figures.
            Corpus notes are curated summaries of each book, not direct quotes.
          </p>
        </>
      )}
    </section>
  )
}
