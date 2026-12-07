import ExcerptCard from './ExcerptCard.jsx'
import MetricTable from './MetricTable.jsx'
import WhyNoRating from './WhyNoRating.jsx'

// Collect distinct corpus notes in row order: 1 in the grid view, 2 in single-lens view.
function notes(card, max) {
  const seen = new Map()
  for (const row of card.rows) for (const e of row.excerpts.slice(0, 1)) if (!seen.has(e.chunk_id)) seen.set(e.chunk_id, e)
  return [...seen.values()].slice(0, max)
}

export default function FrameworkCard({ card, single, onFlag }) {
  const shown = notes(card, single ? 2 : 1)
  return (
    <article className="glass flex flex-col gap-[18px] rounded-[22px] p-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-[19px] font-semibold tracking-tight text-slate-50">{card.title}</h2>
          <div className="mt-0.5 text-[13px] text-slate-400">{card.book}</div>
        </div>
        <WhyNoRating id={card.lens} />
      </header>
      <MetricTable rows={card.rows} onFlag={onFlag} />
      {card.reference_list.length > 0 && (
        <div>
          <div className="eyebrow mb-2">Moat sources to read for in the 10-K</div>
          <div className="flex flex-wrap gap-1.5">
            {card.reference_list.map((x) => (
              <span key={x} className="rounded-full border border-white/10 px-2.5 py-1 text-xs text-slate-300">{x}</span>
            ))}
          </div>
        </div>
      )}
      <div className={`grid gap-2.5 ${single ? 'md:grid-cols-2' : ''}`}>
        {shown.map((e) => <ExcerptCard key={e.chunk_id} excerpt={e} />)}
      </div>
    </article>
  )
}
