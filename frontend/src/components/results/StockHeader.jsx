import { lensLabel } from '../../lib/lenses.js'

function Stat({ label, metric }) {
  return (
    <div title={`${metric.period} · ${metric.source}`}>
      <div className="text-xs text-slate-400">{label}</div>
      <div className="mt-0.5 text-xl font-semibold tabular-nums text-slate-50">{metric.display}</div>
    </div>
  )
}

export default function StockHeader({ header, lens }) {
  return (
    <div className="glass flex flex-wrap items-center gap-8 rounded-[22px] px-7 py-6">
      <div className="min-w-[240px] flex-1">
        <div className="flex flex-wrap items-baseline gap-3">
          <span className="text-[34px] font-bold tracking-[-0.03em] text-slate-50">{header.ticker}</span>
          <span className="text-base text-slate-300">{header.company_name}</span>
        </div>
        <div className="mt-1 text-[13px] text-slate-400">
          {[header.sector, header.exchange, `Price ${header.price.period.charAt(0).toLowerCase()}${header.price.period.slice(1)}`].filter(Boolean).join(' · ')}
        </div>
      </div>
      <Stat label="Price (USD)" metric={header.price} />
      <Stat label="Market cap" metric={header.market_cap} />
      <Stat label="P/E" metric={header.pe} />
      <div>
        <div className="text-xs text-slate-400">Active lens</div>
        <div className="mt-1 text-sm font-medium text-indigo-300">{lensLabel(lens)}</div>
      </div>
    </div>
  )
}
