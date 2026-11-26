import { useState, useEffect } from 'react'
import { getApiBaseUrl } from './config'
import Header from './components/Header'
import Hero from './components/Hero'
import LogoCloud from './components/LogoCloud'
import Features from './components/Features'
import Comparison from './components/Comparison'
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
      localStorage.setItem('forensiq-theme', 'dark')
    } else {
      root.classList.remove('dark')
      localStorage.setItem('forensiq-theme', 'light')
    }
  }, [isDark])

  useEffect(() => {
    let active = true
    const checkHealth = async () => {
      try {
        const res = await fetch(`${getApiBaseUrl()}/health`)
        if (active) setApiConnected(res.ok)
      } catch {
        if (active) setApiConnected(false)
      }
    }
    checkHealth()
    const timer = setInterval(checkHealth, 15000)
    window.addEventListener('forensiq-api-changed', checkHealth)
    return () => {
      active = false
      clearInterval(timer)
      window.removeEventListener('forensiq-api-changed', checkHealth)
    }
  }, [])

  const handleNavigate = (nextView) => {
    setView(nextView)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen bg-[#f5f4f0] text-[#000000] transition-colors duration-200 dark:bg-[#141314] dark:text-[#fcfcfd]">
      <Header
        view={view}
        onNavigate={handleNavigate}
        isDark={isDark}
        onToggleTheme={() => setIsDark((prev) => !prev)}
        apiConnected={apiConnected}
      />

      {view === 'verifier' ? (
        <div key="verifier" className="animate-fade-in">
          <VerifierWorkspace />
          <Footer onLaunch={() => handleNavigate('verifier')} />
        </div>
      ) : (
        <div key="landing" className="animate-fade-in">
          <main>
            <Hero onLaunch={() => handleNavigate('verifier')} />
            <LogoCloud />
            <Features />
            <Comparison />
            <ClosingPanel onLaunch={() => handleNavigate('verifier')} />
          </main>
          <Footer onLaunch={() => handleNavigate('verifier')} />
        </div>
      )}
    </div>
  )
}
