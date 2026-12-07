// copy-lint: explains-rules (this page names the vocabulary FinLens avoids)
const RULES = [
  { rule: 'SEBI (Investment Advisers) Regulations, 2013', what: 'Advice on buying, selling or holding securities, for consideration, needs IA registration.',
    design: 'No buy, sell or hold language, no price targets, no personal risk profiling or portfolio input. Every visitor sees the same output.',
    check: 'Banned-word scan on every API response (fails closed) and in CI · API schema has no advice field' },
  { rule: 'SEBI (Research Analysts) Regulations, 2014', what: 'Research reports, ratings, recommendations and target prices need RA registration.',
    design: 'No composite scores, grades, stars or status labels. Each metric shows the reported number beside the book baseline, with no verdict.',
    check: 'Schema test: no score, rating, status or verdict keys · neutral palette' },
  { rule: 'Jan 2025 circular on unregistered entities and education', what: 'Content that calls itself education loses that standing if it uses market price data from the preceding three months.',
    design: 'Two data modes. Education mode uses prices at least 90 days old for any public showing. Live mode is limited to the private, gated demo.',
    check: 'Mode flag on every response · price date shown in the header' },
  { rule: 'Aug 2024 rules on association with unregistered persons', what: 'Regulated entities may not associate with people who give advice or claim returns without registration.',
    design: 'No return claims, performance charts, testimonials or "stocks to watch" lists.',
    check: 'Wording check in the human review queue' },
  { rule: 'Disclosure and transparency', what: 'Users should understand the source and limits of what they see.',
    design: 'A fixed disclaimer banner on every screen. Source, period and formula on every number.',
    check: 'Banner rendered by the app shell on all routes' },
]

const GUARDS = [
  ['Deterministic math', 'Every ratio is computed in Python from filed numbers. No language model touches a figure.'],
  ['Neutral colour', 'Values never turn red or green, and nothing is ticked or crossed. Indigo marks the baseline only.'],
  ['Isolated lenses', 'Each framework stands alone. FinLens never weighs one book against another.'],
  ['Corpus, not commentary', 'Explanations come from a curated, human-reviewed corpus, labelled as summaries of each book.'],
  ['Gaps shown, not filled', 'Missing years appear as "6 of 10 FY available". Nothing is estimated or interpolated.'],
  ['Human review', 'Reviewers check excerpts, wording and math against filings, and their decisions become eval cases.'],
]

export default function CompliancePage() {
  return (
    <div className="mx-auto flex max-w-[1080px] flex-col gap-12 pt-8">
      <header>
        <p className="mb-3.5 text-[13px] font-medium uppercase tracking-[0.08em] text-indigo-300">Compliance by design</p>
        <h1 className="text-4xl sm:text-[52px] font-bold leading-[1.06] tracking-[-0.03em] text-slate-50">How FinLens stays compliant</h1>
        <p className="mt-5 max-w-[720px] text-lg leading-relaxed text-slate-400">
          FinLens describes. It never recommends. Each SEBI rule below maps to a product decision and to a check that runs on every build.
        </p>
      </header>
      <section className="flex flex-col gap-3">
        {RULES.map((r) => (
          <article key={r.rule} className="glass grid gap-7 rounded-[20px] px-7 py-6 md:grid-cols-[1fr_1.3fr_1fr]">
            <div>
              <div className="eyebrow">Rule</div>
              <h2 className="mt-1.5 text-base font-semibold leading-snug text-slate-50">{r.rule}</h2>
              <p className="mt-1.5 text-[13px] leading-relaxed text-slate-400">{r.what}</p>
            </div>
            <div>
              <div className="eyebrow">FinLens design choice</div>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-200">{r.design}</p>
            </div>
            <div>
              <div className="eyebrow">Enforced by</div>
              <p className="mt-1.5 text-[13px] leading-relaxed text-indigo-300">{r.check}</p>
            </div>
          </article>
        ))}
      </section>
      <section>
        <h2 className="mb-4 text-2xl font-semibold tracking-tight text-slate-50">Product guardrails</h2>
        <div className="grid gap-3 md:grid-cols-3">
          {GUARDS.map(([t, b]) => (
            <div key={t} className="rounded-[18px] border border-white/[0.08] p-5">
              <div className="text-[15px] font-semibold text-slate-50">{t}</div>
              <p className="mt-1.5 text-[13px] leading-relaxed text-slate-400">{b}</p>
            </div>
          ))}
        </div>
      </section>
      <p className="max-w-[760px] text-xs leading-relaxed text-slate-500">
        This page explains FinLens&apos;s design intent. It is not legal advice. Check the latest SEBI circulars before any public launch.
      </p>
    </div>
  )
}
