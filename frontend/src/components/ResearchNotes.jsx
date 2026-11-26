export default function ResearchNotes() {
  return (
    <section
      id="research"
      className="border-b border-[#d6d5d2] bg-[#f5f4f0] py-20 lg:py-24 dark:border-[#2f2e32] dark:bg-[#141314]"
    >
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="max-w-2xl">
          <h2 className="font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
            Research Notes
          </h2>
          <p className="mt-3 text-base text-[#373737] dark:text-[#d1d0d4]">
            Engineering notes on dual-pipeline verification, weight re-normalization, and
            temporal landmark scoring.
          </p>
        </div>

        <article className="mt-10 grid items-center gap-8 rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 lg:grid-cols-12 lg:p-8 dark:border-[#2f2e32] dark:bg-[#222124]">
          <div className="lg:col-span-6">
            <span className="text-xs font-medium text-[#505050] uppercase dark:text-[#9e9ca3]">
              Featured Note · Methodology
            </span>
            <h3 className="mt-2 font-display text-2xl font-medium text-[#000000] sm:text-3xl dark:text-[#fcfcfd]">
              Why Provenance and Forensics Must Never Share a Score
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              Cryptographic provenance is binary and deterministic: a signature either
              validates against a trusted certificate chain or it does not. Neural forensic
              detectors are probabilistic estimates sensitive to compression and lighting.
              Keeping both scores independent preserves evidentiary clarity.
            </p>
          </div>
          <div className="lg:col-span-6">
            <div className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] p-5 dark:border-[#2f2e32] dark:bg-[#141314]">
              <div className="grid grid-cols-2 gap-4 text-xs">
                <div className="rounded-lg border border-[#d6d5d2] p-3.5 dark:border-[#2f2e32]">
                  <div className="text-[#505050] dark:text-[#9e9ca3]">Deterministic</div>
                  <div className="mt-1 font-display text-lg font-medium text-emerald-600 dark:text-emerald-400">
                    C2PA Status
                  </div>
                  <div className="mt-1 text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                    VERIFIED / UNTRUSTED_SIGNER / TAMPERED / NO_MANIFEST
                  </div>
                </div>
                <div className="rounded-lg border border-[#d6d5d2] p-3.5 dark:border-[#2f2e32]">
                  <div className="text-[#505050] dark:text-[#9e9ca3]">Probabilistic</div>
                  <div className="mt-1 font-display text-lg font-medium text-[#ffc61a]">
                    Forensic Trust
                  </div>
                  <div className="mt-1 text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                    0 to 100 weighted modality score
                  </div>
                </div>
              </div>
            </div>
          </div>
        </article>

        <div className="mt-6 grid gap-6 md:grid-cols-2">
          <article className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
            <span className="text-xs font-medium text-[#505050] uppercase dark:text-[#9e9ca3]">
              Audio Handling
            </span>
            <h3 className="mt-2 font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
              Graceful Weight Re-Normalization on Silent Clips
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              When FFprobe finds no audio stream, audio and lip-sync return null and the
              remaining visual and temporal weights (0.45 and 0.15) re-normalize cleanly to
              0.75 and 0.25.
            </p>
          </article>

          <article className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
            <span className="text-xs font-medium text-[#505050] uppercase dark:text-[#9e9ca3]">
              Temporal Signals
            </span>
            <h3 className="mt-2 font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
              Detecting Face-Swap Flicker with Second-Order Jitter
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-[#373737] dark:text-[#d1d0d4]">
              By combining frame-to-frame visual probability variance with second-order
              facial anchor acceleration, VeriMedia penalizes temporal instability typical
              of frame-by-frame synthesis.
            </p>
          </article>
        </div>
      </div>
    </section>
  )
}
