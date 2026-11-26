import { X, Check } from 'lucide-react'

const SINGLE_SCORE_ROWS = [
  'Blends cryptographic signatures and neural guesses into one opaque score',
  'Fails or outputs arbitrary defaults when video lacks an audio track',
  'Analyzes isolated frames without tracking facial landmark stability',
  'Ignores audio-visual lip-sync correlation across speech segments',
  'Drops C2PA signer chains, assertions, and validation failure codes',
  'Returns a single label with no per-frame evidence for review',
]

const DUAL_SCORE_ROWS = [
  'Keeps deterministic C2PA provenance strictly separate from forensic trust',
  'Detects missing audio streams and re-normalizes active modality weights',
  'Measures frame-to-frame probability variance and facial landmark jitter',
  'Correlates MediaPipe inner-lip aperture against librosa RMS audio energy',
  'Extracts full signer identity, claim generator, assertions, and errors',
  'Surfaces flagged frame thumbnails with timestamps and fake probabilities',
]

export default function Comparison() {
  return (
    <section
      id="comparison"
      className="border-b border-[#d6d5d2] bg-[#f5f4f0] py-20 lg:py-24 dark:border-[#2f2e32] dark:bg-[#141314]"
    >
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="max-w-2xl">
          <h2 className="font-display text-3xl font-medium tracking-tight text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
            Why separate provenance from forensics
          </h2>
          <p className="mt-3 text-base text-[#373737] dark:text-[#d1d0d4]">
            A valid cryptographic signature proves chain of custody, while forensic models
            estimate manipulation probability. Merging them hides critical evidence.
          </p>
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-2">
          <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-7 dark:border-[#2f2e32] dark:bg-[#222124]">
            <h3 className="font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
              Single-Score Detectors
            </h3>
            <ul className="mt-6 space-y-4">
              {SINGLE_SCORE_ROWS.map((item) => (
                <li key={item} className="flex items-start gap-3 text-sm text-[#373737] dark:text-[#d1d0d4]">
                  <X className="mt-0.5 h-4 w-4 shrink-0 text-[#505050] dark:text-[#9e9ca3]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-7 dark:border-[#2f2e32] dark:bg-[#222124]">
            <h3 className="font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
              VeriMedia Dual-Score Engine
            </h3>
            <ul className="mt-6 space-y-4">
              {DUAL_SCORE_ROWS.map((item) => (
                <li key={item} className="flex items-start gap-3 text-sm text-[#000000] dark:text-[#fcfcfd]">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#000000] dark:text-[#fcfcfd]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <p className="mt-6 text-xs text-[#505050] dark:text-[#9e9ca3]">
          Note: An unmanipulated clip stripped of metadata by social platforms will report
          NO_MANIFEST in C2PA while still scoring authentically in multimodal forensics.
        </p>
      </div>
    </section>
  )
}
