import { useState, useEffect } from 'react'
import { API_BASE_URL } from './config'
import Header from './components/Header'
import Hero from './components/Hero'
import Comparison from './components/Comparison'
import LogoCloud from './components/LogoCloud'
import Features from './components/Features'
import DownloadSection from './components/DownloadSection'
import ResearchNotes from './components/ResearchNotes'
import ClosingPanel from './components/ClosingPanel'
import Footer from './components/Footer'
import VerifierWorkspace from './components/VerifierWorkspace'

export default function App() {
  const [view, setView] = useState('landing')
  const [isDark, setIsDark] = useState(() =>
    typeof document !== 'undefined' && document.documentElement.classList.contains('dark')
  )
  const [apiConnected, setApiConnected] = useState(false)

  useEffect(() => {
    const root = document.documentElement
    if (isDark) {
      root.classList.add('dark')
      localStorage.setItem('verimedia-theme', 'dark')
    } else {
      root.classList.remove('dark')
      localStorage.setItem('verimedia-theme', 'light')
    }
  }, [isDark])

  useEffect(() => {
    let active = true
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/health`)
        if (active) setApiConnected(res.ok)
      } catch {
        if (active) setApiConnected(false)
      }
    }
    checkHealth()
    const timer = setInterval(checkHealth, 15000)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [])

  const handleNavigate = (nextView) => {
    setView(nextView)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen bg-[#f5f4f0] text-[#000000] dark:bg-[#141314] dark:text-[#fcfcfd]">
      <Header
        view={view}
        onNavigate={handleNavigate}
        isDark={isDark}
        onToggleTheme={() => setIsDark((prev) => !prev)}
        apiConnected={apiConnected}
      />

      {view === 'verifier' ? (
        <>
          <VerifierWorkspace />
          <Footer onLaunch={() => handleNavigate('verifier')} />
        </>
      ) : (
        <>
          <main>
            <Hero onLaunch={() => handleNavigate('verifier')} />
            <Comparison />
            <LogoCloud />
            <Features />
            <DownloadSection />
            <ResearchNotes />
            <ClosingPanel onLaunch={() => handleNavigate('verifier')} />
          </main>
          <Footer onLaunch={() => handleNavigate('verifier')} />
        </>
      )}
    </div>
  )
}
