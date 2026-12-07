const MODES = [
  { id: 'live', label: 'Live price', hint: 'Private demo only' },
  { id: 'education', label: 'Education mode', hint: 'Prices at least 90 days old' },
]

export default function ModeToggle({ value, onChange }) {
  return (
    <div role="radiogroup" aria-label="Price data mode" className="flex items-center gap-1 rounded-full border border-white/10 p-1">
      {MODES.map((m) => (
        <button key={m.id} role="radio" aria-checked={value === m.id} title={m.hint} onClick={() => onChange(m.id)}
          className={`h-8 rounded-full px-3.5 text-xs font-medium ${value === m.id ? 'bg-white/10 text-slate-100' : 'text-slate-400 hover:text-slate-200'}`}>
          {m.label}
        </button>
      ))}
    </div>
  )
}
