import { Route, Routes } from 'react-router-dom'
import DisclaimerBanner from './components/shared/DisclaimerBanner.jsx'
import NavBar from './components/shared/NavBar.jsx'
import LandingPage from './pages/LandingPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import CompliancePage from './pages/CompliancePage.jsx'
import ReviewPage from './pages/ReviewPage.jsx'
import EvalsPage from './pages/EvalsPage.jsx'

export default function App() {
  return (
    <div className="min-h-screen bg-[radial-gradient(1200px_600px_at_50%_-10%,rgba(79,70,229,0.16),transparent_60%)]">
      <DisclaimerBanner />
      <div className="mx-auto max-w-[1180px] px-6 sm:px-8 pb-20">
        <NavBar />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/audit/:ticker" element={<ResultsPage />} />
          <Route path="/compliance" element={<CompliancePage />} />
          <Route path="/review" element={<ReviewPage />} />
          <Route path="/evals" element={<EvalsPage />} />
          <Route path="*" element={<LandingPage />} />
        </Routes>
      </div>
    </div>
  )
}
