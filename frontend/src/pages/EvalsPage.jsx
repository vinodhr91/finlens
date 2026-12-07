import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, AuthError } from '../api/client.js'
import TokenGate from '../components/shared/TokenGate.jsx'

const pct = (v) => (v == null ? 'n/a' : `${Math.round(v * 100)}%`)

export default function EvalsPage() {
  const [s, setS] = useState({ loading: true, data: null, error: null, auth: false })
  const load = useCallback(() => {
    api.evals()
      .then((data) => setS({ loading: false, data, error: null, auth: false }))
      .catch((e) => setS({ loading: false, data: null, error: e.message, auth: e instanceof AuthError }))
  }, [])
  useEffect(load, [load])
  if (s.auth) return <TokenGate kind="reviewer" onSaved={load} />

  const d = s.data
  const last = d?.runs?.[0]
  const tiles = last ? [
    ['Metric math', `${last.math_correct} / ${last.math_total}`, 'App output vs hand-derived golden values and reviewer-confirmed filing figures.'],
    ['Retrieval hit@2', `${last.retrieval_hits} / ${last.retrieval_total}`, `Expected corpus note in the top 2 for each metric query (${last.details?.retrieval_backend ?? ''}).`],
    ['Compliance scan', `${last.compliance_hits} hits`, 'Banned words and forbidden fields across audit responses and corpus text.'],
    ['Human agreement', pct(d.human_agreement), `Reviews marked matching, relevant and neutral · ${d.reviewed_count} reviewed.`],
  ] : []
  const failures = last ? Object.entries(last.details?.failures || {}).flatMap(([k, list]) => list.map((f) => [k, f])) : []

  return (
    <div className="flex flex-col gap-6 pt-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-50">Eval dashboard</h1>
          <p className="mt-1 text-sm text-slate-400">
            {last ? `Latest run #${last.id}${last.commit_sha ? ` on ${last.commit_sha}` : ''} · ${new Date(last.created_at).toLocaleString()}` : 'No eval runs stored yet.'}
          </p>
        </div>
        <Link to="/review" className="btn-ghost inline-flex items-center">Open review queue · {d?.pending_reviews ?? 0}</Link>
      </div>

      {s.error && <p className="text-sm text-slate-300">{s.error}</p>}
      {d && !last && (
        <div className="glass rounded-[20px] p-6 text-sm text-slate-400">
          Run <code className="text-slate-200">python -m evals.run_evals --save</code> in <code className="text-slate-200">backend/</code> to record the first run.
        </div>
      )}

      {last && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {tiles.map(([name, value, how]) => (
              <div key={name} className="glass rounded-[18px] p-5">
                <div className="text-[13px] text-slate-400">{name}</div>
                <div className="mt-1.5 text-3xl font-bold tabular-nums tracking-tight text-slate-50">{value}</div>
                <div className="mt-1.5 text-xs leading-relaxed text-slate-500">{how}</div>
              </div>
            ))}
          </div>

          <section className="glass rounded-[20px] px-6 py-5">
            <h2 className="mb-3.5 text-[17px] font-semibold text-slate-50">Run history</h2>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left text-[13px]">
                <thead><tr className="eyebrow">{['Run', 'Commit', 'Math', 'Retrieval', 'Compliance hits', 'Reviewed', 'When'].map((h) => <th key={h} className="pb-2.5 font-normal">{h}</th>)}</tr></thead>
                <tbody className="tabular-nums text-slate-300">
                  {d.runs.map((r) => (
                    <tr key={r.id} className="border-t border-white/[0.06]">
                      <td className="py-2.5">#{r.id}</td><td>{r.commit_sha || 'local'}</td><td>{r.math_correct} / {r.math_total}</td>
                      <td>{r.retrieval_hits} / {r.retrieval_total}</td><td>{r.compliance_hits}</td><td>{r.reviewed_count}</td>
                      <td>{new Date(r.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="grid gap-3 md:grid-cols-2">
            <div className="rounded-[20px] border border-white/[0.08] px-6 py-5">
              <h2 className="text-[17px] font-semibold text-slate-50">Open failures</h2>
              {failures.length === 0 && <p className="mt-3 text-sm text-slate-400">None in the latest run.</p>}
              {failures.map(([k, f], i) => (
                <div key={i} className="mt-2.5 border-t border-white/[0.06] pt-2.5 text-sm text-slate-300"><span className="text-xs text-slate-500">{k}</span> · {f}</div>
              ))}
            </div>
            <div className="rounded-[20px] border border-white/[0.08] px-6 py-5">
              <h2 className="text-[17px] font-semibold text-slate-50">How the loop works</h2>
              <ol className="mt-3 list-decimal pl-5 text-sm leading-7 text-slate-300">
                <li>Each audit is logged: inputs, Python outputs, retrieved notes.</li>
                <li>A sample goes to the review queue, plus data gaps and anything flagged.</li>
                <li>Reviewer decisions become golden cases.</li>
                <li>CI reruns all suites on every push and blocks merges on failures.</li>
              </ol>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
