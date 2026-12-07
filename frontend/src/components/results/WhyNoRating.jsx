// copy-lint: explains-rules (this component explains why FinLens has no ratings)
import { useState } from 'react'

export default function WhyNoRating({ id }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button onClick={() => setOpen((o) => !o)} aria-expanded={open} aria-controls={`why-${id}`}
        className="h-8 shrink-0 rounded-full border border-white/[0.12] px-3 text-xs text-slate-400 hover:text-slate-200">
        Why no rating?
      </button>
      {open && (
        <div id={`why-${id}`} className="order-last w-full rounded-xl border border-white/[0.08] bg-white/[0.04] px-3.5 py-3 text-[13px] leading-relaxed text-slate-300">
          FinLens shows the reported number next to the book&apos;s reference baseline and stops there. A rating, score or
          verdict would be a research recommendation under SEBI&apos;s Research Analysts Regulations, 2014. Drawing a
          conclusion is left to you.
        </div>
      )}
    </>
  )
}
