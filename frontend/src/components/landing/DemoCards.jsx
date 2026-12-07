import { DEMOS } from '../../lib/lenses.js'

export default function DemoCards({ onPick }) {
  return (
    <div className="grid w-full grid-cols-2 gap-3.5 lg:grid-cols-4">
      {DEMOS.map((d) => (
        <button key={d.ticker} onClick={() => onPick(d.ticker)}
          className="glass flex flex-col gap-1.5 rounded-[18px] p-5 text-left transition hover:border-indigo-400/50 hover:bg-indigo-500/[0.08]">
          <span className="text-xs font-medium text-slate-500">Quick audit</span>
          <span className="text-2xl font-semibold tracking-tight text-slate-50">{d.ticker}</span>
          <span className="text-[13px] text-slate-400">{d.name}</span>
          <span className="mt-2.5 text-[13px] text-indigo-300">Run sample audit →</span>
        </button>
      ))}
    </div>
  )
}
