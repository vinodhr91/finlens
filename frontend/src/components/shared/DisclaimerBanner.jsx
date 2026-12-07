// Fixed on every screen (spec rule 6). Text must not change without compliance review.
export const DISCLAIMER =
  'Educational analysis tool based on public disclosures and financial ratios. Not a buy/sell recommendation under SEBI guidelines.'

export default function DisclaimerBanner() {
  return (
    <div role="note" className="sticky top-0 z-20 border-b border-white/[0.07] bg-slate-950/90 backdrop-blur px-6 py-2.5 text-center text-xs leading-[18px] text-slate-300">
      {DISCLAIMER}
    </div>
  )
}
