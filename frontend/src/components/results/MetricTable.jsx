import { useState } from 'react'

function FlagButton({ onFlag }) {
  const [state, setState] = useState('idle')
  const click = async () => {
    setState('sending')
    try { await onFlag(); setState('sent') } catch { setState('idle') }
  }
  return (
    <button onClick={click} disabled={state !== 'idle'} aria-label="Flag this number for human review"
      title={state === 'sent' ? 'Sent to the review queue' : 'Flag this number for human review'}
      className="rounded p-1 text-slate-600 hover:text-slate-300 disabled:text-indigo-300">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
        <path d="M5 21V4h11l-1.5 4L16 12H5" />
      </svg>
    </button>
  )
}

export default function MetricTable({ rows, onFlag }) {
  const cell = 'border-t border-white/[0.06] py-3 pr-2'
  return (
    <div className="grid grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1.2fr)_24px] text-[13px]">
      <div className="eyebrow pb-2">Metric</div>
      <div className="eyebrow pb-2">Reported</div>
      <div className="eyebrow pb-2">Book baseline</div>
      <div />
      {rows.map((r) => (
        <div key={r.key} className="contents">
          <div className={`${cell} text-slate-300`}>
            {r.name}
            <div className="mt-0.5 text-[11px] text-slate-500">{r.reported.period} · {r.reported.source}</div>
          </div>
          <div className={`${cell} font-semibold tabular-nums text-slate-50`} title={`${r.reported.formula}${r.reported.unavailable_reason ? ` · ${r.reported.unavailable_reason}` : ''}`}>
            {r.reported.display}
            {r.reported.unavailable_reason && <div className="mt-0.5 text-[11px] font-normal text-slate-500">{r.reported.unavailable_reason}</div>}
          </div>
          <div className={`${cell} tabular-nums text-indigo-300`}>{r.baseline}</div>
          <div className={`${cell} pr-0`}>{onFlag && <FlagButton onFlag={() => onFlag(r.key)} />}</div>
        </div>
      ))}
    </div>
  )
}
