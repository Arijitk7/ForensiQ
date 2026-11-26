export default function Features() {
  return (
    <section
      id="forensics"
      className="border-b border-[#d6d5d2] bg-[#ecebe8] py-20 lg:py-28 dark:border-[#2f2e32] dark:bg-[#1c1b1d]"
    >
      <div className="mx-auto max-w-[1200px] space-y-24 px-6">
        {/* Row 1: C2PA Manifest Inspection */}
        <div id="provenance" className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <span className="text-xs font-semibold tracking-wider text-[#505050] uppercase dark:text-[#9e9ca3]">
              Pipeline 01
            </span>
            <h2 className="mt-2 font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              C2PA Manifest Inspection
            </h2>
            <p className="mt-4 text-base leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              Every upload is parsed by c2pa-python before any neural model runs. VeriMedia
              verifies cryptographic signatures, extracts the active manifest, and separates
              VERIFIED and UNTRUSTED_SIGNER (unrecognized certificate chain) from actual
              TAMPERED hash mismatches or NO_MANIFEST files.
            </p>
          </div>
          <div className="lg:col-span-7">
            <div className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
              <div className="flex items-center justify-between border-b border-[#d6d5d2] bg-[#ecebe8] px-4 py-2 dark:border-[#2f2e32] dark:bg-[#222124]">
                <span className="font-mono text-xs text-[#505050] dark:text-[#9e9ca3]">
                  c2pa_reader.get_active_manifest()
                </span>
                <span className="rounded bg-rose-500/15 px-2 py-0.5 text-[11px] font-semibold text-rose-700 dark:text-rose-300">
                  TAMPERED
                </span>
              </div>
              <div className="space-y-3 p-5 font-mono text-xs">
                <div className="flex justify-between border-b border-[#d6d5d2] pb-2 dark:border-[#2f2e32]">
                  <span className="text-[#505050] dark:text-[#9e9ca3]">validation_state</span>
                  <span className="text-rose-600 dark:text-rose-400">Invalid</span>
                </div>
                <div className="flex justify-between border-b border-[#d6d5d2] pb-2 dark:border-[#2f2e32]">
                  <span className="text-[#505050] dark:text-[#9e9ca3]">signer</span>
                  <span className="text-[#000000] dark:text-[#fcfcfd]">Example Newsroom CA</span>
                </div>
                <div className="rounded-lg bg-rose-500/10 p-3 text-rose-700 dark:text-rose-300">
                  assertion.hashedURI.mismatch: Hard binding hash does not match media bytes.
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Row 2: Visual & Audio Forensics */}
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="order-2 lg:order-1 lg:col-span-7">
            <div className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
              <div className="flex items-center justify-between border-b border-[#d6d5d2] bg-[#ecebe8] px-4 py-2 dark:border-[#2f2e32] dark:bg-[#222124]">
                <span className="font-mono text-xs text-[#505050] dark:text-[#9e9ca3]">
                  GenD_CLIP_L_14 + SigLIP2 + Audio Ensemble
                </span>
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300">
                  88.2 / 100
                </span>
              </div>
              <div className="grid gap-4 p-5 sm:grid-cols-2">
                <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-4 dark:border-[#2f2e32] dark:bg-[#222124]">
                  <div className="text-xs font-medium text-[#505050] dark:text-[#9e9ca3]">
                    Visual (GenD + SigLIP2 / Swin)
                  </div>
                  <div className="mt-1 font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                    91.4%
                  </div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                    <div className="h-full w-[91%] rounded-full bg-emerald-500" />
                  </div>
                </div>
                <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-4 dark:border-[#2f2e32] dark:bg-[#222124]">
                  <div className="text-xs font-medium text-[#505050] dark:text-[#9e9ca3]">
                    Audio (MelodyMachine + Hemgg)
                  </div>
                  <div className="mt-1 font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                    82.6%
                  </div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                    <div className="h-full w-[83%] rounded-full bg-[#ffc61a]" />
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="order-1 lg:order-2 lg:col-span-5">
            <span className="text-xs font-semibold tracking-wider text-[#505050] uppercase dark:text-[#9e9ca3]">
              Pipeline 02
            </span>
            <h2 className="mt-2 font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              Visual &amp; Audio Forensics
            </h2>
            <p className="mt-4 text-base leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              Videos are evaluated with GenD_CLIP_L_14 and SigLIP2 on face-cropped frames,
              while standalone images use SigLIP2 and Swin. Audio tracks are scored by
              MelodyMachine/Deepfake-audio-detection-V2 and Hemgg/Deepfake-audio-detection
              after 80 Hz high-pass filtering.
            </p>
          </div>
        </div>

        {/* Row 3: Lip-Sync & Temporal Stability */}
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <span className="text-xs font-semibold tracking-wider text-[#505050] uppercase dark:text-[#9e9ca3]">
              Pipeline 03
            </span>
            <h2 className="mt-2 font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              Lip-Sync &amp; Temporal Stability
            </h2>
            <p className="mt-4 text-base leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              Inner-lip aperture is correlated with librosa RMS audio energy across +/-1 frame
              offsets, while second-order landmark acceleration and probability variance expose
              frame-to-frame face-swap flicker.
            </p>
          </div>
          <div className="lg:col-span-7">
            <div className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
              <div className="flex items-center justify-between border-b border-[#d6d5d2] bg-[#ecebe8] px-4 py-2 dark:border-[#2f2e32] dark:bg-[#222124]">
                <span className="font-mono text-xs text-[#505050] dark:text-[#9e9ca3]">
                  lipsync_temporal.py
                </span>
                <span className="rounded bg-[#ffc61a]/20 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:text-[#ffc61a]">
                  r = 0.74
                </span>
              </div>
              <div className="space-y-3 p-5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-[#373737] dark:text-[#d1d0d4]">Mouth-RMS Correlation</span>
                  <span className="font-mono font-medium text-emerald-600 dark:text-emerald-400">
                    94.4 / 100
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#373737] dark:text-[#d1d0d4]">Temporal Consistency</span>
                  <span className="font-mono font-medium text-[#000000] dark:text-[#fcfcfd]">
                    89.1 / 100
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#373737] dark:text-[#d1d0d4]">Missing Audio Fallback</span>
                  <span className="font-mono text-[#505050] dark:text-[#9e9ca3]">
                    Visual 0.75 / Temporal 0.25
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
