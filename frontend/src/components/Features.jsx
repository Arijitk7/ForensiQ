import { ShieldCheck, Eye, Activity } from 'lucide-react'

const PIPELINES = [
  {
    id: 'provenance',
    step: '01 · Provenance',
    title: 'C2PA Manifest Inspection',
    description:
      'Parses Content Credentials before any neural model runs — separating VERIFIED and UNTRUSTED_SIGNER from TAMPERED hash mismatches or NO_MANIFEST files.',
    badge: 'Deterministic',
    icon: ShieldCheck,
  },
  {
    id: 'visual-audio',
    step: '02 · Visual & Audio',
    title: 'Multimodal Ensemble',
    description:
      'Runs GenD_CLIP_L_14 + openfake-swinv2-base on video frames (openfake-swinv2-base + SigLIP2 for images) alongside a MelodyMachine + ASVspoof5/XLSR-300M audio ensemble.',
    badge: 'Probabilistic',
    icon: Eye,
  },
  {
    id: 'temporal',
    step: '03 · Consistency',
    title: 'Lip-Sync & Temporal Jitter',
    description:
      'Correlates inner-lip aperture at 10 FPS against RMS audio energy across ±2 frame lags while tracking landmark acceleration to catch frame-level flicker.',
    badge: 'Cross-Modal',
    icon: Activity,
  },
]

export default function Features() {
  return (
    <section
      id="forensics"
      className="border-b border-[#d6d5d2] bg-[#ecebe8] py-16 lg:py-24 dark:border-[#2f2e32] dark:bg-[#1c1b1d]"
    >
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="max-w-2xl animate-fade-up">
          <h2 className="font-display text-3xl font-medium tracking-tight text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
            Three independent verification stages
          </h2>
          <p className="mt-3 text-base text-[#373737] dark:text-[#d1d0d4]">
            Each stage produces transparent evidence without collapsing cryptographic origin
            into a neural guess.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {PIPELINES.map((item, idx) => {
            const Icon = item.icon
            return (
              <div
                key={item.id}
                id={item.id === 'provenance' ? 'provenance' : undefined}
                style={{ animationDelay: `${idx * 90}ms` }}
                className="animate-fade-up flex flex-col justify-between rounded-xl border border-[#d6d5d2] bg-[#f5f4f0] p-6 transition-all duration-200 hover:-translate-y-1 hover:shadow-sm dark:border-[#2f2e32] dark:bg-[#141314]"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold tracking-wider text-[#505050] uppercase dark:text-[#9e9ca3]">
                      {item.step}
                    </span>
                    <Icon className="h-4 w-4 text-[#000000] dark:text-[#fcfcfd]" />
                  </div>
                  <h3 className="mt-4 font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                    {item.title}
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
                    {item.description}
                  </p>
                </div>

                <div className="mt-6 border-t border-[#d6d5d2] pt-3 dark:border-[#2f2e32]">
                  <span className="font-mono text-[11px] font-medium text-[#505050] dark:text-[#9e9ca3]">
                    {item.badge}
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
