import { useState } from 'react'
import { Check, Copy, Terminal, Cpu, Globe } from 'lucide-react'

const PLATFORMS = [
  {
    name: 'Python / FastAPI',
    detail: 'uvicorn backend.main:app --port 8000',
    description: 'Runs C2PA verification and PyTorch inference locally in your virtual environment.',
    icon: Terminal,
  },
  {
    name: 'Docker GPU',
    detail: 'CUDA 12.x + FFmpeg container',
    description: 'Accelerates GenD_CLIP_L_14, SigLIP2, Swin, and audio ensemble inference on GPUs.',
    icon: Cpu,
  },
  {
    name: 'React Web UI',
    detail: 'npm run dev -- --port 5173',
    description: 'Interactive Vite + Tailwind workspace connected directly to /health and /analyze.',
    icon: Globe,
  },
]

export default function DownloadSection() {
  const [copied, setCopied] = useState(false)
  const cmd = 'uvicorn backend.main:app --reload --port 8000'

  const handleCopy = () => {
    navigator.clipboard?.writeText(cmd)
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }

  return (
    <section className="border-b border-[#d6d5d2] bg-[#f5f4f0] py-20 lg:py-24 dark:border-[#2f2e32] dark:bg-[#141314]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="grid items-start gap-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <h2 className="font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              Run locally in minutes
            </h2>
            <p className="mt-3 text-base text-[#373737] dark:text-[#d1d0d4]">
              Start the FastAPI inference server and open the VeriMedia workspace in your
              browser. No external telemetry or cloud upload required.
            </p>
            <div className="mt-6 flex items-center justify-between rounded-lg border border-[#d6d5d2] bg-[#ecebe8] px-4 py-3 font-mono text-xs text-[#000000] dark:border-[#2f2e32] dark:bg-[#222124] dark:text-[#fcfcfd]">
              <span className="truncate">$ {cmd}</span>
              <button
                type="button"
                onClick={handleCopy}
                aria-label="Copy backend startup command"
                className="ml-3 shrink-0 rounded p-1 text-[#505050] hover:text-[#000000] dark:text-[#9e9ca3] dark:hover:text-[#fcfcfd]"
              >
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3 lg:col-span-7">
            {PLATFORMS.map((item) => {
              const Icon = item.icon
              return (
                <div
                  key={item.name}
                  className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-5 dark:border-[#2f2e32] dark:bg-[#222124]"
                >
                  <Icon className="h-5 w-5 text-[#000000] dark:text-[#fcfcfd]" />
                  <h3 className="mt-4 font-display text-xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                    {item.name}
                  </h3>
                  <p className="mt-2 font-mono text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                    {item.detail}
                  </p>
                  <p className="mt-3 text-xs leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
                    {item.description}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </section>
  )
}
