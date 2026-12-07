import { useState } from 'react'
import { tokens } from '../../api/client.js'

export default function TokenGate({ kind = 'access', onSaved }) {
  const [value, setValue] = useState('')
  const label = kind === 'reviewer' ? 'Reviewer token' : 'Demo access token'
  const save = (e) => {
    e.preventDefault()
    tokens[kind] = value.trim()
    onSaved?.()
  }
  return (
    <form onSubmit={save} className="glass mx-auto mt-16 max-w-md rounded-3xl p-8">
      <h2 className="text-xl font-semibold text-slate-50">FinLens is a private demo</h2>
      <p className="mt-2 text-sm text-slate-400">Enter the {label.toLowerCase()} you were given.</p>
      <label htmlFor="tok" className="mt-6 block text-xs text-slate-400">{label}</label>
      <input id="tok" type="password" value={value} onChange={(e) => setValue(e.target.value)}
        className="mt-1.5 h-11 w-full rounded-xl border border-white/10 bg-white/[0.03] px-3 text-slate-100 outline-none focus:border-indigo-400" />
      <button className="btn-primary mt-5 w-full" disabled={!value.trim()}>Continue</button>
    </form>
  )
}
