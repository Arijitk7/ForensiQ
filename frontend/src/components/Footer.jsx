export default function Footer({ onLaunch }) {
  return (
    <footer className="bg-[#f5f4f0] py-16 text-sm dark:bg-[#141314]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="grid gap-10 border-b border-[#d6d5d2] pb-12 md:grid-cols-12 dark:border-[#2f2e32]">
          <div className="md:col-span-5">
            <div className="font-display text-xl font-semibold text-[#000000] dark:text-[#fcfcfd]">
              VeriMedia
            </div>
            <p className="mt-3 max-w-sm text-xs leading-relaxed text-[#505050] dark:text-[#9e9ca3]">
              Multimodal deepfake detection paired with deterministic C2PA cryptographic
              provenance verification. Designed for transparent media forensics.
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
                    Forensics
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
                Research
              </div>
              <ul className="mt-3 space-y-2 text-xs text-[#505050] dark:text-[#9e9ca3]">
                <li>
                  <a href="#comparison" className="hover:text-[#000000] dark:hover:text-[#fcfcfd]">
                    Dual-Score Model
                  </a>
                </li>
                <li>
                  <a href="#research" className="hover:text-[#000000] dark:hover:text-[#fcfcfd]">
                    Research Notes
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

        <div className="mt-8 flex flex-col justify-between gap-4 text-xs text-[#505050] sm:flex-row dark:text-[#9e9ca3]">
          <span>VeriMedia · Open Media Verification</span>
          <span>Provenance and forensic trust scores are always reported independently.</span>
        </div>
      </div>
    </footer>
  )
}
