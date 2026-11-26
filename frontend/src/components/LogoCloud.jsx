const STACK_MARKS = [
  { name: 'C2PA', role: 'Content Credentials' },
  { name: 'PyTorch', role: 'Tensor Runtime' },
  { name: 'OpenCV', role: 'Frame Sampling' },
  { name: 'FastAPI', role: 'Inference API' },
  { name: 'MediaPipe', role: 'Face Landmarks' },
  { name: 'Hugging Face', role: 'Model Registry' },
]

export default function LogoCloud() {
  return (
    <section className="border-b border-[#d6d5d2] bg-[#f5f4f0] py-16 dark:border-[#2f2e32] dark:bg-[#141314]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="grid grid-cols-2 overflow-hidden rounded-lg border border-[#d6d5d2] sm:grid-cols-3 lg:grid-cols-6 dark:border-[#2f2e32]">
          {STACK_MARKS.map((mark, idx) => (
            <div
              key={mark.name}
              className={`flex flex-col items-center justify-center border-[#d6d5d2] px-4 py-7 text-center dark:border-[#2f2e32] ${
                idx !== STACK_MARKS.length - 1 ? 'border-b sm:border-r lg:border-b-0' : ''
              }`}
            >
              <span className="font-display text-xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                {mark.name}
              </span>
              <span className="mt-1 text-xs text-[#505050] dark:text-[#9e9ca3]">
                {mark.role}
              </span>
            </div>
          ))}
        </div>
        <p className="mt-4 text-center text-xs text-[#505050] dark:text-[#9e9ca3]">
          Built on open standards and reproducible open-weights forensic models.
        </p>
      </div>
    </section>
  )
}
