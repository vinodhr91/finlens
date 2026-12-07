import { Link, NavLink } from 'react-router-dom'

const links = [
  ['/compliance', 'Compliance'],
  ['/evals', 'Evals'],
  ['/review', 'Review queue'],
]

export default function NavBar() {
  return (
    <nav className="flex h-16 items-center justify-between">
      <Link to="/" className="flex items-center gap-2.5 text-slate-50">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#818cf8" strokeWidth="1.8" aria-hidden="true">
          <circle cx="11" cy="11" r="7" /><path d="M16.5 16.5L21 21" /><path d="M8 13l2-3 2 2 2-4" />
        </svg>
        <span className="text-[17px] font-semibold tracking-tight">FinLens</span>
      </Link>
      <div className="flex gap-5 sm:gap-7 text-[13px]">
        {links.map(([to, label]) => (
          <NavLink key={to} to={to} className={({ isActive }) => (isActive ? 'text-slate-100' : 'text-slate-400 hover:text-slate-200')}>
            {label}
          </NavLink>
        ))}
      </div>
    </nav>
  )
}
