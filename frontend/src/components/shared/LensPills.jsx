import { LENSES } from '../../lib/lenses.js'

export default function LensPills({ value, onChange, center = false }) {
  return (
    <div role="radiogroup" aria-label="Investing framework" className={`flex flex-wrap gap-2 ${center ? 'justify-center' : ''}`}>
      {LENSES.map((l) => (
        <button key={l.id} role="radio" aria-checked={value === l.id} onClick={() => onChange(l.id)}
          className={`pill ${value === l.id ? 'pill-on' : 'pill-off'}`}>
          {l.label}
        </button>
      ))}
    </div>
  )
}
