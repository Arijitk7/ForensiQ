export default function ClosingPanel({ onLaunch }) {
  return (
    <section className="border-b border-[#d6d5d2] bg-[#ecebe8] py-20 lg:py-24 dark:border-[#2f2e32] dark:bg-[#1c1b1d]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] p-8 sm:p-12 dark:border-[#2f2e32] dark:bg-[#222124]">
          <div className="max-w-2xl">
            <h2 className="font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              Inspect your first media file now.
            </h2>
            <p className="mt-4 text-base text-[#373737] dark:text-[#d1d0d4]">
              Upload any video, image, or audio file to run deterministic C2PA validation
              and four-modality forensic scoring side by side.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={onLaunch}
                className="rounded-lg bg-[#131313] px-5 py-3 text-sm font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 dark:bg-[#fcfcfd] dark:text-[#131313]"
              >
                Launch Verifier
              </button>
              <a
                href="https://github.com/Arijitk7/verimedia"
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-[#d6d5d2] px-5 py-3 text-sm font-medium text-[#000000] transition-colors hover:bg-[#ecebe8] dark:border-[#2f2e32] dark:text-[#fcfcfd] dark:hover:bg-[#1c1b1d]"
              >
                View on GitHub
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
