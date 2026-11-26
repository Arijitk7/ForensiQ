export default function Footer({ onLaunch }) {
  return (
    <footer className="bg-[#f5f4f0] py-14 text-sm dark:bg-[#141314]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="grid gap-10 border-b border-[#d6d5d2] pb-10 md:grid-cols-12 dark:border-[#2f2e32]">
          <div className="md:col-span-5">
            <div className="flex items-center gap-2.5">
              <svg
                width="22"
                height="22"
                viewBox="0 0 36 36"
                fill="none"
                aria-hidden="true"
              >
                <rect width="36" height="36" rx="9" className="fill-[#131313] dark:fill-[#fcfcfd]" />
                <circle cx="17" cy="17" r="8.5" strokeWidth="2" className="stroke-[#fcfcfd] dark:stroke-[#131313]" />
                <circle cx="17" cy="17" r="3" className="fill-emerald-500" />
                <path d="M22.5 22.5L28 28" strokeWidth="2.2" strokeLinecap="round" className="stroke-[#fcfcfd] dark:stroke-[#131313]" />
              </svg>
              <span className="font-display text-xl font-semibold text-[#000000] dark:text-[#fcfcfd]">
                ForensiQ
              </span>
            </div>
            <p className="mt-3 max-w-sm text-xs leading-relaxed text-[#505050] dark:text-[#9e9ca3]">
              Multimodal deepfake detection paired with deterministic C2PA cryptographic
              provenance verification.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-6 md:col-span-7">
            <div>
              <div className="text-xs font-semibold text-[#000000] uppercase dark:text-[#fcfcfd]">
                Product
              </div>
              <ul className="mt-3 space-y-2 text-xs text-[#505050] dark:text-[#9e9ca3]">
                <li>
                  <button
                    type="button"
                    onClick={onLaunch}
                    className="hover:text-[#000000] dark:hover:text-[#fcfcfd]"
                  >
                    Live Verifier
                  </button>
                </li>
                <li>
                  <a href="#forensics" className="hover:text-[#000000] dark:hover:text-[#fcfcfd]">
                    Pipelines
                  </a>
                </li>
              </ul>
            </div>

            <div>
              <div className="text-xs font-semibold text-[#000000] uppercase dark:text-[#fcfcfd]">
                Methodology
              </div>
              <ul className="mt-3 space-y-2 text-xs text-[#505050] dark:text-[#9e9ca3]">
                <li>
                  <a href="#comparison" className="hover:text-[#000000] dark:hover:text-[#fcfcfd]">
                    Dual-Score Engine
                  </a>
                </li>
                <li>
                  <a href="#provenance" className="hover:text-[#000000] dark:hover:text-[#fcfcfd]">
                    C2PA Provenance
                  </a>
                </li>
              </ul>
            </div>

            <div>
              <div className="text-xs font-semibold text-[#000000] uppercase dark:text-[#fcfcfd]">
                Resources
              </div>
              <ul className="mt-3 space-y-2 text-xs text-[#505050] dark:text-[#9e9ca3]">
                <li>
                  <a
                    href="https://c2pa.org"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-[#000000] dark:hover:text-[#fcfcfd]"
                  >
                    C2PA Spec
                  </a>
                </li>
                <li>
                  <a
                    href="https://github.com/Arijitk7/verimedia"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-[#000000] dark:hover:text-[#fcfcfd]"
                  >
                    GitHub
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-7 flex flex-col justify-between gap-4 text-xs text-[#505050] sm:flex-row dark:text-[#9e9ca3]">
          <span>ForensiQ · Open Media Verification</span>
          <span>Provenance and forensic trust scores are always reported independently.</span>
        </div>
      </div>
    </footer>
  )
}
