export default function ExcerptCard({ excerpt }) {
  return (
    <figure className="m-0 rounded-[14px] border border-indigo-400/[0.18] bg-indigo-500/[0.07] px-4 py-3.5">
      <blockquote className="m-0 text-[13px] leading-relaxed text-slate-300">{excerpt.text}</blockquote>
      <figcaption className="mt-2 text-[11px] text-slate-400">{excerpt.label}</figcaption>
    </figure>
  )
}
