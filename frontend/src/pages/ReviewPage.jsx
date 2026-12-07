import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, AuthError } from '../api/client.js'
import TokenGate from '../components/shared/TokenGate.jsx'

const MATH = [['matches_filing', 'Matches filing'], ['does_not_match', 'Does not match'], ['cannot_verify', "Can't verify"]]
const REL = [['relevant', 'Relevant'], ['partly_relevant', 'Partly relevant'], ['not_relevant', 'Not relevant']]
const WORD = [['neutral', 'Neutral, no issues'], ['flag_wording', 'Flag wording']]

function Choice({ options, value, onChange, name }) {
  return (
    <div role="radiogroup" aria-label={name} className="flex flex-wrap gap-2">
      {options.map(([id, label]) => (
        <button key={id} role="radio" aria-checked={value === id} onClick={() => onChange(id)}
          className={`pill ${value === id ? 'pill-on' : 'pill-off'}`}>{label}</button>
      ))}
    </div>
  )
}

const fmt = (v) => (v == null ? '—' : Math.abs(v) >= 1e6 ? v.toLocaleString('en-US', { maximumFractionDigits: 0 }) : String(+v.toFixed(6)))

export default function ReviewPage() {
  const [q, setQ] = useState({ loading: true, items: [], pending: 0, error: null, auth: false })
  const [sel, setSel] = useState(0)
  const [form, setForm] = useState({ math: null, word: null, rel: {}, notes: '', filing: '' })
  const [reviewer, setReviewer] = useState(() => localStorage.getItem('finlens.reviewerName') || '')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')

  const load = useCallback(() => {
    api.reviewQueue()
      .then((d) => { setQ({ loading: false, items: d.items, pending: d.pending, error: null, auth: false }); setSel(0) })
      .catch((e) => setQ({ loading: false, items: [], pending: 0, error: e.message, auth: e instanceof AuthError }))
  }, [])
  useEffect(load, [load])

  const cur = q.items[sel]
  const reset = () => setForm({ math: null, word: null, rel: {}, notes: '', filing: '' })
  const ready = cur && reviewer.trim() && form.math && form.word && (form.math !== 'does_not_match' || form.filing !== '')

  const submit = async () => {
    setSaving(true)
    setSaveError('')
    localStorage.setItem('finlens.reviewerName', reviewer.trim())
    try {
      await api.submitReview({ review_item_id: cur.id, reviewer: reviewer.trim(), math_check: form.math, wording_check: form.word,
        retrieval_checks: form.rel, notes: form.notes || null, filing_value: form.filing === '' ? null : Number(form.filing) })
      reset(); load()
    } catch (e) { setSaveError(e.message) } finally { setSaving(false) }
  }

  if (q.auth) return <TokenGate kind="reviewer" onSaved={load} />

  return (
    <div className="flex flex-col gap-5 pt-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-50">Review queue</h1>
          <p className="mt-1 text-sm text-slate-400">Reviewers check math, retrieval and wording. Every decision is stored and feeds the eval set.</p>
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="rv" className="text-[13px] text-slate-400">Reviewer</label>
          <input id="rv" value={reviewer} onChange={(e) => setReviewer(e.target.value)} placeholder="Your name"
            className="h-10 w-40 rounded-full border border-white/10 bg-white/[0.03] px-4 text-sm text-slate-100 outline-none focus:border-indigo-400" />
          <Link to="/evals" className="btn-ghost inline-flex items-center">Eval dashboard</Link>
        </div>
      </div>

      {q.error && <p className="text-sm text-slate-300">{q.error}</p>}
      {!q.loading && !q.error && q.items.length === 0 && (
        <div className="glass rounded-[20px] p-8 text-sm text-slate-400">Nothing to review. Run a few audits and sampled metrics will appear here.</div>
      )}

      {cur && (
        <div className="flex flex-wrap items-start gap-5">
          <aside className="flex w-full flex-col gap-2 md:w-[320px]">
            <div className="eyebrow">Pending · {q.pending}</div>
            {q.items.map((it, i) => (
              <button key={it.id} onClick={() => { setSel(i); reset() }}
                className={`rounded-[14px] border px-4 py-3.5 text-left text-sm ${i === sel ? 'border-indigo-400/50 bg-indigo-500/[0.12]' : 'border-white/[0.08] bg-white/[0.03]'}`}>
                <div className="flex justify-between"><span className="font-semibold text-slate-50">{it.ticker}</span><span className="text-xs text-slate-400">{it.lens_title}</span></div>
                <div className="mt-1 text-[13px] text-slate-300">{it.metric_name}</div>
                <div className="mt-1 text-xs text-slate-500">{it.reason}</div>
              </button>
            ))}
          </aside>

          <main className="flex min-w-0 flex-1 basis-[560px] flex-col gap-3.5">
            <section className="glass rounded-[20px] px-6 py-5">
              <div className="text-xs font-semibold text-indigo-300">1 · Math check</div>
              <h2 className="mt-1.5 text-xl font-semibold text-slate-50">{cur.ticker} · {cur.metric_name} = <span className="tabular-nums">{cur.display}</span></h2>
              <div className="mt-1.5 font-mono text-[13px] text-slate-400">{cur.formula}</div>
              <div className="mt-1 text-xs text-slate-500">{cur.period} · {cur.source}</div>
              <div className="mt-3.5 grid gap-2.5 sm:grid-cols-2">
                {Object.entries(cur.inputs).map(([k, v]) => (
                  <div key={k} className="rounded-xl border border-white/[0.08] px-3.5 py-3">
                    <div className="text-xs text-slate-400">{k}</div>
                    <div className="mt-0.5 text-[15px] font-semibold tabular-nums text-slate-50">{fmt(v)}</div>
                  </div>
                ))}
              </div>
              <div className="mt-3.5"><Choice name="Math check" options={MATH} value={form.math} onChange={(v) => setForm({ ...form, math: v })} /></div>
              {form.math === 'does_not_match' && (
                <div className="mt-3">
                  <label htmlFor="fv" className="text-xs text-slate-400">Value in the filing</label>
                  <input id="fv" type="number" step="any" value={form.filing} onChange={(e) => setForm({ ...form, filing: e.target.value })}
                    className="mt-1 h-10 w-48 rounded-xl border border-white/10 bg-white/[0.03] px-3 text-slate-100 outline-none focus:border-indigo-400" />
                </div>
              )}
            </section>

            <section className="glass rounded-[20px] px-6 py-5">
              <div className="text-xs font-semibold text-indigo-300">2 · Retrieval check</div>
              <div className="mt-1.5 text-[13px] text-slate-400">Query: <span className="text-slate-200">&quot;{cur.query}&quot;</span> · lens filter = {cur.lens}</div>
              {cur.hits.map((h) => (
                <div key={h.chunk_id} className="mt-3 rounded-[14px] border border-indigo-400/[0.18] bg-indigo-500/[0.07] px-4 py-3.5">
                  <div className="flex justify-between text-[11px] text-slate-400"><span>Chunk {h.chunk_id}</span><span>similarity {h.similarity}</span></div>
                  <p className="mt-1.5 text-[13px] leading-relaxed text-slate-300">{h.text}</p>
                  <div className="mt-2.5"><Choice name={`Relevance of ${h.chunk_id}`} options={REL} value={form.rel[h.chunk_id]} onChange={(v) => setForm({ ...form, rel: { ...form.rel, [h.chunk_id]: v } })} /></div>
                </div>
              ))}
            </section>

            <section className="glass rounded-[20px] px-6 py-5">
              <div className="text-xs font-semibold text-indigo-300">3 · Wording check</div>
              <p className="mt-1.5 text-[13px] text-slate-400">Does anything on this card read as advice or a judgement?</p>
              <div className="mt-3"><Choice name="Wording check" options={WORD} value={form.word} onChange={(v) => setForm({ ...form, word: v })} /></div>
              <label htmlFor="notes" className="mt-3.5 block text-xs text-slate-400">Reviewer notes</label>
              <textarea id="notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Optional: what should change?"
                className="mt-1.5 min-h-[72px] w-full rounded-xl border border-white/10 bg-white/[0.03] p-3 text-sm text-slate-100 outline-none focus:border-indigo-400" />
            </section>

            <div className="flex items-center justify-end gap-2.5">
              {saveError && <span role="alert" className="text-sm text-slate-300">{saveError}</span>}
              <button className="btn-ghost h-11" onClick={() => { setSel((sel + 1) % q.items.length); reset() }}>Skip</button>
              <button className="btn-primary" disabled={!ready || saving} onClick={submit}>{saving ? 'Saving…' : 'Submit review'}</button>
            </div>
          </main>
        </div>
      )}
    </div>
  )
}
