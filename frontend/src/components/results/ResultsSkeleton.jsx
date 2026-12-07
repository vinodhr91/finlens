export default function ResultsSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading audit" className="flex flex-col gap-5 animate-pulse">
      <div className="glass h-[104px] rounded-[22px]" />
      <div className="grid gap-4 md:grid-cols-2">
        {[0, 1, 2, 3].map((i) => <div key={i} className="glass h-[360px] rounded-[22px]" />)}
      </div>
    </div>
  )
}
