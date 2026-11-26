import { useState } from 'react'
import { Check, Copy, ArrowRight } from 'lucide-react'

export default function Hero({ onLaunch }) {
  const [copied, setCopied] = useState(false)
  const command = 'uvicorn backend.main:app --reload --port 8000'

  const handleCopy = () => {
    navigator.clipboard?.writeText(command)
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }

  return (
    <section className="border-b border-[#d6d5d2] bg-[#ecebe8] py-20 lg:py-28 dark:border-[#2f2e32] dark:bg-[#1c1b1d]">
      <div className="mx-auto grid max-w-[1200px] items-center gap-12 px-6 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <h1 className="font-display text-4xl leading-[1.08] font-medium tracking-tight text-[#000000] sm:text-5xl lg:text-6xl dark:text-[#fcfcfd]">
            Verify every frame, prove every origin.
          </h1>
          <p className="mt-6 max-w-xl text-base leading-relaxed text-[#373737] sm:text-lg dark:text-[#d1d0d4]">
            VeriMedia runs deterministic C2PA cryptographic manifest checks alongside a
            four-modality forensic pipeline. Provenance and probabilistic forensics are
            always reported as two separate scores.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={onLaunch}
              className="inline-flex items-center gap-2 rounded-lg bg-[#131313] px-5 py-3 text-sm font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 dark:bg-[#fcfcfd] dark:text-[#131313]"
            >
              Launch Verifier
              <ArrowRight className="h-4 w-4" />
            </button>
            <a
              href="#forensics"
              className="rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] px-5 py-3 text-sm font-medium text-[#000000] transition-colors hover:bg-[#e3e1dc] dark:border-[#2f2e32] dark:bg-[#222124] dark:text-[#fcfcfd] dark:hover:bg-[#2a292d]"
            >
              Read Architecture
            </a>
          </div>

          <div className="mt-6 flex max-w-sm items-center justify-between rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] px-3.5 py-2.5 font-mono text-xs text-[#373737] dark:border-[#2f2e32] dark:bg-[#141314] dark:text-[#d1d0d4]">
            <span>$ {command}</span>
            <button
              type="button"
              onClick={handleCopy}
              aria-label="Copy install command"
              className="ml-3 rounded p-1 text-[#505050] hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            </button>
          </div>

          <p className="mt-3 text-xs text-[#505050] dark:text-[#9e9ca3]">
            Local-first inference. Handles silent video gracefully by re-normalizing active weights.
          </p>

          <div className="mt-10 grid grid-cols-3 gap-6 border-t border-[#d6d5d2] pt-6 dark:border-[#2f2e32]">
            <div>
              <div className="font-display text-2xl font-medium text-[#000000] sm:text-3xl dark:text-[#fcfcfd]">
                4 Modalities
              </div>
              <div className="mt-1 text-xs text-[#505050] dark:text-[#9e9ca3]">
                Visual, Audio, Lip-Sync, Temporal
              </div>
            </div>
            <div>
              <div className="font-display text-2xl font-medium text-[#000000] sm:text-3xl dark:text-[#fcfcfd]">
                2 Separate Scores
              </div>
              <div className="mt-1 text-xs text-[#505050] dark:text-[#9e9ca3]">
                Never merged into one number
              </div>
            </div>
            <div>
              <div className="font-display text-2xl font-medium text-[#000000] sm:text-3xl dark:text-[#fcfcfd]">
                &lt; 2.4s
              </div>
              <div className="mt-1 text-xs text-[#505050] dark:text-[#9e9ca3]">
                Median clip turnaround
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-6">
          <div className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] shadow-sm dark:border-[#2f2e32] dark:bg-[#141314]">
            <div className="flex items-center justify-between border-b border-[#d6d5d2] bg-[#ecebe8] px-4 py-2.5 dark:border-[#2f2e32] dark:bg-[#222124]">
              <div className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#ffc61a]" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
              </div>
              <span className="font-mono text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                POST /analyze
              </span>
              <span className="text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
                200 OK
              </span>
            </div>

            <div className="grid gap-4 p-5 sm:grid-cols-2">
              <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-4 dark:border-[#2f2e32] dark:bg-[#222124]">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold tracking-wide text-[#505050] uppercase dark:text-[#9e9ca3]">
                    C2PA Provenance
                  </span>
                  <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300">
                    VERIFIED
                  </span>
                </div>
                <div className="mt-4 space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-[#505050] dark:text-[#9e9ca3]">Signature</span>
                    <span className="font-medium text-emerald-700 dark:text-emerald-300">Valid</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#505050] dark:text-[#9e9ca3]">Signer</span>
                    <span className="font-medium text-[#000000] dark:text-[#fcfcfd]">Sony Corp CA</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#505050] dark:text-[#9e9ca3]">Generator</span>
                    <span className="font-medium text-[#000000] dark:text-[#fcfcfd]">C2PA-CLI 0.39</span>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-4 dark:border-[#2f2e32] dark:bg-[#222124]">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold tracking-wide text-[#505050] uppercase dark:text-[#9e9ca3]">
                    Forensic Trust
                  </span>
                  <span className="rounded-md bg-[#ffc61a]/20 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:text-[#ffc61a]">
                    UNCERTAIN
                  </span>
                </div>
                <div className="mt-3 flex items-baseline gap-2">
                  <span className="font-display text-3xl font-semibold text-[#000000] dark:text-[#fcfcfd]">
                    64.8
                  </span>
                  <span className="text-xs text-[#505050] dark:text-[#9e9ca3]">/ 100</span>
                </div>
                <div className="mt-3 space-y-2">
                  <div>
                    <div className="mb-1 flex justify-between text-[11px]">
                      <span className="text-[#373737] dark:text-[#d1d0d4]">Visual</span>
                      <span className="font-medium text-[#000000] dark:text-[#fcfcfd]">78.4</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                      <div className="h-full w-[78%] rounded-full bg-emerald-500" />
                    </div>
                  </div>
                  <div>
                    <div className="mb-1 flex justify-between text-[11px]">
                      <span className="text-[#373737] dark:text-[#d1d0d4]">Audio</span>
                      <span className="font-medium text-[#000000] dark:text-[#fcfcfd]">41.2</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                      <div className="h-full w-[41%] rounded-full bg-rose-500" />
                    </div>
                  </div>
                  <div>
                    <div className="mb-1 flex justify-between text-[11px]">
                      <span className="text-[#373737] dark:text-[#d1d0d4]">Lip-Sync</span>
                      <span className="font-medium text-[#000000] dark:text-[#fcfcfd]">62.0</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                      <div className="h-full w-[62%] rounded-full bg-[#ffc61a]" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
