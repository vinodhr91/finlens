import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Hero from '../components/landing/Hero.jsx'
import TickerSearch from '../components/landing/TickerSearch.jsx'
import DemoCards from '../components/landing/DemoCards.jsx'
import LensPills from '../components/shared/LensPills.jsx'

const TICKER_RE = /^[A-Z][A-Z0-9.-]{0,9}$/

export default function LandingPage() {
  const [lens, setLens] = useState('all')
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const go = (t) => {
    if (!TICKER_RE.test(t)) return setError('Enter a US ticker such as AAPL, or try one of the samples below.')
    navigate(`/audit/${t}?lens=${lens}`)
  }
  return (
    <section className="flex flex-col items-center pt-20 sm:pt-24 text-center">
      <Hero />
      <div className="mt-11"><LensPills value={lens} onChange={setLens} center /></div>
      <div className="mt-5 flex w-full justify-center"><TickerSearch onSubmit={go} error={error} /></div>
      <div className="mt-20 w-full sm:mt-[88px]"><DemoCards onPick={go} /></div>
    </section>
  )
}
