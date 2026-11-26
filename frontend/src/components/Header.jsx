import { Moon, Sun, ArrowLeft } from 'lucide-react'

function ForensiQLogo() {
  return (
    <svg
      width="26"
      height="26"
      viewBox="0 0 36 36"
      fill="none"
      aria-hidden="true"
      className="shrink-0 transition-transform duration-300 group-hover:scale-105"
    >
      <rect width="36" height="36" rx="9" className="fill-[#131313] dark:fill-[#fcfcfd]" />
      <circle
        cx="17"
        cy="17"
        r="8.5"
        strokeWidth="2"
        className="stroke-[#fcfcfd] dark:stroke-[#131313]"
      />
      <circle cx="17" cy="17" r="3" className="fill-emerald-500" />
      <path
        d="M22.5 22.5L28 28"
        strokeWidth="2.2"
        strokeLinecap="round"
        className="stroke-[#fcfcfd] dark:stroke-[#131313]"
      />
    </svg>
  )
}

export default function Header({
  view,
  onNavigate,
  isDark,
  onToggleTheme,
  apiConnected,
}) {
  return (
    <header className="sticky top-0 z-40 border-b border-[#d6d5d2] bg-[#f5f4f0]/90 backdrop-blur-md transition-colors dark:border-[#2f2e32] dark:bg-[#141314]/90">
      <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between px-6">
        <button
          type="button"
          onClick={() => onNavigate('landing')}
          className="group flex items-center gap-2.5 text-left focus:outline-none"
        >
          <ForensiQLogo />
          <span className="font-display text-xl font-semibold tracking-tight text-[#000000] dark:text-[#fcfcfd]">
            ForensiQ
          </span>
        </button>

        {view === 'landing' && (
          <nav className="hidden items-center gap-7 text-sm md:flex">
            <a
              href="#forensics"
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Pipelines
            </a>
            <a
              href="#comparison"
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              Dual-Score
            </a>
            <a
              href="https://github.com/Arijitk7/verimedia"
              target="_blank"
              rel="noreferrer"
              className="text-[#505050] transition-colors hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              GitHub
            </a>
          </nav>
        )}

        <div className="flex items-center gap-2.5 sm:gap-3">
          <div className="hidden items-center gap-2 rounded-full border border-[#d6d5d2] px-3 py-1 text-xs font-medium text-[#373737] sm:flex dark:border-[#2f2e32] dark:text-[#d1d0d4]">
            <span
              className={`h-2 w-2 rounded-full ${
                apiConnected ? 'animate-pulse bg-emerald-500' : 'bg-rose-500'
              }`}
            />
            <span>{apiConnected ? 'API Online' : 'API Offline'}</span>
          </div>

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label="Toggle color theme"
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#d6d5d2] text-[#373737] transition-all hover:bg-[#ecebe8] active:scale-95 dark:border-[#2f2e32] dark:text-[#d1d0d4] dark:hover:bg-[#222124]"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {view === 'verifier' ? (
            <button
              type="button"
              onClick={() => onNavigate('landing')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#d6d5d2] px-3.5 py-2 text-sm font-medium text-[#000000] transition-all hover:bg-[#ecebe8] active:scale-[0.98] dark:border-[#2f2e32] dark:text-[#fcfcfd] dark:hover:bg-[#222124]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Overview
            </button>
          ) : (
            <button
              type="button"
              onClick={() => onNavigate('verifier')}
              className="rounded-lg bg-[#131313] px-4 py-2 text-sm font-medium text-[#fcfcfd] transition-all hover:opacity-90 active:scale-[0.98] dark:bg-[#fcfcfd] dark:text-[#131313]"
            >
              Launch Verifier
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
