import { Moon, Sun, ArrowLeft } from 'lucide-react'

export default function Header({
  view,
  onNavigate,
  isDark,
  onToggleTheme,
  apiConnected,
}) {
  return (
    <header className="sticky top-0 z-40 border-b border-[#d6d5d2] bg-[#f5f4f0]/95 backdrop-blur-sm dark:border-[#2f2e32] dark:bg-[#141314]/95">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="flex h-16 items-center justify-between border-b border-[#d6d5d2] dark:border-[#2f2e32]">
          <button
            type="button"
            onClick={() => onNavigate('landing')}
            className="flex items-center gap-2.5 text-left focus:outline-none"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="text-[#000000] dark:text-[#fcfcfd]"
            >
              <circle cx="12" cy="12" r="9.5" stroke="currentColor" strokeWidth="1.5" />
              <circle cx="12" cy="12" r="4.5" stroke="currentColor" strokeWidth="1.5" />
            </svg>
            <span className="font-display text-xl font-semibold tracking-tight text-[#000000] dark:text-[#fcfcfd]">
              VeriMedia
            </span>
          </button>

          <div className="flex items-center gap-3 sm:gap-4">
            <div className="hidden items-center gap-2 rounded-lg border border-[#d6d5d2] px-2.5 py-1 text-xs font-medium text-[#373737] sm:flex dark:border-[#2f2e32] dark:text-[#d1d0d4]">
              <span
                className={`h-2 w-2 rounded-full ${
                  apiConnected ? 'bg-emerald-500' : 'bg-rose-500'
                }`}
              />
              <span>{apiConnected ? 'API Connected' : 'API Offline'}</span>
            </div>

            <button
              type="button"
              onClick={onToggleTheme}
              aria-label="Toggle color theme"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#d6d5d2] text-[#373737] transition-colors hover:bg-[#ecebe8] dark:border-[#2f2e32] dark:text-[#d1d0d4] dark:hover:bg-[#222124]"
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <a
              href="https://github.com/Arijitk7/verimedia"
              target="_blank"
              rel="noreferrer"
              className="hidden text-sm font-medium text-[#373737] transition-colors hover:text-[#000000] sm:inline-block dark:text-[#d1d0d4] dark:hover:text-[#fcfcfd]"
            >
              GitHub
            </a>

            {view === 'verifier' ? (
              <button
                type="button"
                onClick={() => onNavigate('landing')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#d6d5d2] px-3.5 py-2 text-sm font-medium text-[#000000] transition-colors hover:bg-[#ecebe8] dark:border-[#2f2e32] dark:text-[#fcfcfd] dark:hover:bg-[#222124]"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Overview
              </button>
            ) : (
              <button
                type="button"
                onClick={() => onNavigate('verifier')}
                className="rounded-lg bg-[#131313] px-4 py-2 text-sm font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 dark:bg-[#fcfcfd] dark:text-[#131313]"
              >
                Launch Verifier
              </button>
            )}
          </div>
        </div>

        <div className="flex h-11 items-center justify-between text-xs sm:text-sm">
          <nav className="flex items-center gap-5 sm:gap-7">
            <a
              href="#forensics"
              onClick={() => view !== 'landing' && onNavigate('landing')}
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Forensics
            </a>
            <a
              href="#provenance"
              onClick={() => view !== 'landing' && onNavigate('landing')}
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Provenance
            </a>
            <a
              href="#comparison"
              onClick={() => view !== 'landing' && onNavigate('landing')}
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Benchmarks
            </a>
            <a
              href="#research"
              onClick={() => view !== 'landing' && onNavigate('landing')}
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Research
            </a>
          </nav>
          <span className="hidden font-medium text-[#505050] md:inline-block dark:text-[#9e9ca3]">
            C2PA 2.1 · Dual-Score Engine
          </span>
        </div>
      </div>
    </header>
  )
}
