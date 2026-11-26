import { useState, useEffect, useRef } from 'react'
import { Upload, Loader2, ShieldCheck, ShieldAlert, FileWarning, ChevronDown, Link2, Download, Printer } from 'lucide-react'
import { getApiBaseUrl, setApiBaseUrl } from '../config'

function getMediaKind(file) {
  if (!file) return 'unknown'
  if (file.type.startsWith('video/')) return 'video'
  if (file.type.startsWith('image/')) return 'image'
  if (file.type.startsWith('audio/')) return 'audio'
  const ext = file.name.split('.').pop()?.toLowerCase() || ''
  if (['mp4', 'mov', 'avi', 'mkv', 'webm', 'm4v'].includes(ext)) return 'video'
  if (['jpg', 'jpeg', 'png', 'webp', 'bmp', 'tiff', 'tif'].includes(ext)) return 'image'
  if (['wav', 'mp3', 'flac', 'aac', 'ogg', 'm4a'].includes(ext)) return 'audio'
  return 'unknown'
}

function provenanceBadgeClasses(status) {
  if (status === 'VERIFIED') {
    return 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
  }
  if (status === 'TAMPERED') {
    return 'bg-rose-500/15 text-rose-700 dark:text-rose-300'
  }
  if (status === 'UNTRUSTED_SIGNER' || status === 'NO_MANIFEST') {
    return 'bg-[#ffc61a]/20 text-amber-800 dark:text-[#ffc61a]'
  }
  return 'bg-[#d6d5d2] text-[#373737] dark:bg-[#2f2e32] dark:text-[#d1d0d4]'
}

function verdictBadgeClasses(verdict) {
  if (verdict === 'LIKELY_AUTHENTIC') {
    return 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
  }
  if (verdict === 'LIKELY_MANIPULATED' || verdict === 'LIKELY_FAKE') {
    return 'bg-rose-500/15 text-rose-700 dark:text-rose-300'
  }
  return 'bg-[#ffc61a]/20 text-amber-800 dark:text-[#ffc61a]'
}

function scoreColorHex(score) {
  if (score > 68) return '#10b981'
  if (score >= 35) return '#ffc61a'
  return '#f43f5e'
}

function verdictColorHex(verdict) {
  if (verdict === 'LIKELY_AUTHENTIC') return '#10b981'
  if (verdict === 'LIKELY_FAKE' || verdict === 'LIKELY_MANIPULATED') return '#f43f5e'
  return '#ffc61a'
}

function ScoreRing({ score, verdict }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0))
  const radius = 42
  const circumference = 2 * Math.PI * radius
  const dashOffset = circumference - (clamped / 100) * circumference
  const strokeColor = verdict ? verdictColorHex(verdict) : scoreColorHex(clamped)

  return (
    <div className="relative flex h-28 w-28 shrink-0 items-center justify-center">
      <svg width="108" height="108" viewBox="0 0 108 108" className="-rotate-90">
        <circle
          cx="54"
          cy="54"
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          className="text-[#d6d5d2] dark:text-[#2f2e32]"
        />
        <circle
          cx="54"
          cy="54"
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <div className="absolute text-center">
        <div className="font-display text-2xl font-semibold text-[#000000] dark:text-[#fcfcfd]">
          {clamped.toFixed(1)}
        </div>
        <div className="text-[10px] text-[#505050] dark:text-[#9e9ca3]">/ 100</div>
      </div>
    </div>
  )
}

export default function VerifierWorkspace() {
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [showEndpoint, setShowEndpoint] = useState(false)
  const [endpointInput, setEndpointInput] = useState(() => getApiBaseUrl())
  const fileInputRef = useRef(null)

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl(null)
      return undefined
    }
    const url = URL.createObjectURL(selectedFile)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [selectedFile])

  const handleFile = (file) => {
    if (!file) return
    setSelectedFile(file)
    setResult(null)
    setError(null)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const dropped = e.dataTransfer?.files?.[0]
    if (dropped) handleFile(dropped)
  }

  const handleAnalyze = async () => {
    if (!selectedFile) return
    setIsLoading(true)
    setError(null)
    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      const res = await fetch(`${getApiBaseUrl()}/analyze`, {
        method: 'POST',
        body: formData,
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `Server responded with ${res.status}`)
      }
      const data = await res.json()
      setResult(data)
    } catch (err) {
      setError(err.message || 'Analysis failed. Please verify the backend service is reachable.')
    } finally {
      setIsLoading(false)
    }
  }

  const mediaKind = getMediaKind(selectedFile)
  const provenance = result?.provenance
  const forensic = result?.forensic
  const modalityScores = forensic?.modality_scores || {}
  const weightsUsed = forensic?.weights_used || {}
  const flaggedFrames = forensic?.flagged_frames || []

  const modalityRows = [
    { label: 'Visual', score: modalityScores.visual_trust, weight: weightsUsed.visual },
    { label: 'Audio', score: modalityScores.audio_trust, weight: weightsUsed.audio },
    { label: 'Lip-Sync', score: modalityScores.lipsync_trust, weight: weightsUsed.lipsync },
    { label: 'Temporal', score: modalityScores.temporal_trust, weight: weightsUsed.temporal },
  ]

  return (
    <main className="min-h-[calc(100vh-140px)] bg-[#f5f4f0] py-12 dark:bg-[#141314]">
      <div className="mx-auto max-w-[1200px] px-6">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-3xl font-medium text-[#000000] sm:text-4xl dark:text-[#fcfcfd]">
              Media Verification Workspace
            </h1>
            <p className="mt-2 text-sm text-[#505050] dark:text-[#9e9ca3]">
              Upload a video, image, or audio file to inspect C2PA provenance and multimodal forensic scores.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowEndpoint((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#d6d5d2] bg-[#ecebe8] px-3 py-1.5 text-xs font-medium text-[#373737] transition-colors hover:bg-[#e3e1dc] dark:border-[#2f2e32] dark:bg-[#222124] dark:text-[#d1d0d4] dark:hover:bg-[#2a292d]"
          >
            <Link2 className="h-3.5 w-3.5" />
            Backend URL
          </button>
        </div>

        {showEndpoint && (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              const next = setApiBaseUrl(endpointInput)
              setEndpointInput(next)
              setShowEndpoint(false)
            }}
            className="animate-fade-in mb-6 flex flex-wrap items-center gap-2 rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-3 dark:border-[#2f2e32] dark:bg-[#222124]"
          >
            <input
              type="url"
              value={endpointInput}
              onChange={(e) => setEndpointInput(e.target.value)}
              placeholder="https://your-tunnel.trycloudflare.com"
              className="min-w-[240px] flex-1 rounded-md border border-[#d6d5d2] bg-[#f5f4f0] px-3 py-1.5 font-mono text-xs text-[#000000] focus:outline-none dark:border-[#2f2e32] dark:bg-[#141314] dark:text-[#fcfcfd]"
            />
            <button
              type="submit"
              className="rounded-md bg-[#131313] px-3.5 py-1.5 text-xs font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 dark:bg-[#fcfcfd] dark:text-[#131313]"
            >
              Connect
            </button>
          </form>
        )}

        <div className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click()
            }}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors ${
              isDragging
                ? 'border-[#000000] bg-[#f5f4f0] dark:border-[#fcfcfd] dark:bg-[#1c1b1d]'
                : 'border-[#d6d5d2] bg-[#f5f4f0]/60 hover:bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]/60 dark:hover:bg-[#141314]'
            }`}
          >
            <Upload className="h-6 w-6 text-[#505050] dark:text-[#9e9ca3]" />
            <p className="mt-3 text-sm font-medium text-[#000000] dark:text-[#fcfcfd]">
              {selectedFile ? selectedFile.name : 'Drop a media file here, or click to browse'}
            </p>
            <p className="mt-1 text-xs text-[#505050] dark:text-[#9e9ca3]">
              Supports MP4, MOV, AVI, MKV, WebM, JPG, PNG, WebP, WAV, MP3, FLAC, M4A
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept="video/*,image/*,audio/*"
              className="hidden"
              onChange={(e) => handleFile(e.target.files?.[0])}
            />
          </div>

          {previewUrl && (
            <div className="mt-6 flex flex-col items-start justify-between gap-6 border-t border-[#d6d5d2] pt-6 sm:flex-row sm:items-center dark:border-[#2f2e32]">
              <div className="relative w-full max-w-md overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
                {isLoading && (
                  <div className="animate-fade-in pointer-events-none absolute inset-0 z-10 flex items-center justify-center bg-[#141314]/45 backdrop-blur-[2px]">
                    <div className="flex items-center gap-2 rounded-full border border-[#fcfcfd]/20 bg-[#141314]/85 px-3.5 py-1.5 text-xs font-medium text-[#fcfcfd] shadow-sm">
                      <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-400" />
                      <span>Analyzing media...</span>
                    </div>
                  </div>
                )}
                {mediaKind === 'video' && (
                  <video src={previewUrl} controls className="max-h-56 w-full object-contain" />
                )}
                {mediaKind === 'image' && (
                  <img src={previewUrl} alt="Upload preview" className="max-h-56 w-full object-contain" />
                )}
                {mediaKind === 'audio' && (
                  <div className="p-4">
                    <audio src={previewUrl} controls className="w-full" />
                  </div>
                )}
              </div>

              <button
                type="button"
                onClick={handleAnalyze}
                disabled={isLoading}
                className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-[#131313] px-5 py-3 text-sm font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 disabled:opacity-50 dark:bg-[#fcfcfd] dark:text-[#131313]"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analyzing Media...
                  </>
                ) : (
                  'Analyze Media'
                )}
              </button>
            </div>
          )}

          {error && (
            <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-700 dark:text-rose-300">
              {error}
            </div>
          )}
        </div>

        {result && provenance && forensic && (
          <div className="animate-fade-up mt-8 space-y-6">
            {/* Forensic Fingerprint & Report Export Bar */}
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-[#d6d5d2] bg-[#ecebe8] px-5 py-3.5 text-xs dark:border-[#2f2e32] dark:bg-[#222124]">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                  <span className="font-semibold text-[#000000] dark:text-[#fcfcfd]">
                    {result.media?.filename}
                  </span>
                  {result.media?.width && result.media?.height && (
                    <span className="text-[#505050] dark:text-[#9e9ca3]">
                      {result.media.width}×{result.media.height}
                    </span>
                  )}
                  {result.media?.video_codec && (
                    <span className="font-mono text-[#505050] dark:text-[#9e9ca3]">
                      {result.media.video_codec}
                      {result.media.audio_codec ? ` / ${result.media.audio_codec}` : ''}
                    </span>
                  )}
                </div>
                {result.media?.sha256 && (
                  <div className="font-mono text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                    SHA-256: {result.media.sha256}
                  </div>
                )}
              </div>

              <div className="flex items-center gap-2 print:hidden">
                <button
                  type="button"
                  onClick={() => {
                    const blob = new Blob([JSON.stringify(result, null, 2)], {
                      type: 'application/json',
                    })
                    const url = URL.createObjectURL(blob)
                    const a = document.createElement('a')
                    a.href = url
                    a.download = `${result.media?.filename || 'forensiq'}-report.json`
                    a.click()
                    URL.revokeObjectURL(url)
                  }}
                  className="inline-flex items-center gap-1.5 rounded-md border border-[#d6d5d2] bg-[#f5f4f0] px-3 py-1.5 font-medium text-[#000000] transition-colors hover:bg-[#e3e1dc] dark:border-[#2f2e32] dark:bg-[#141314] dark:text-[#fcfcfd] dark:hover:bg-[#2a292d]"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export JSON
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-md bg-[#131313] px-3 py-1.5 font-medium text-[#fcfcfd] transition-opacity hover:opacity-90 dark:bg-[#fcfcfd] dark:text-[#131313]"
                >
                  <Printer className="h-3.5 w-3.5" />
                  Print / PDF
                </button>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {/* Card 1: Cryptographic Provenance */}
              <section className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {provenance.is_valid ? (
                      <ShieldCheck className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                    ) : provenance.status === 'TAMPERED' ? (
                      <ShieldAlert className="h-5 w-5 text-rose-600 dark:text-rose-400" />
                    ) : (
                      <FileWarning className="h-5 w-5 text-[#ffc61a]" />
                    )}
                    <h2 className="font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                      Cryptographic Provenance (C2PA)
                    </h2>
                  </div>
                  <span
                    className={`rounded-md px-2.5 py-1 text-xs font-semibold ${provenanceBadgeClasses(
                      provenance.status
                    )}`}
                  >
                    {provenance.status}
                  </span>
                </div>

                <p className="mt-3 text-sm text-[#373737] dark:text-[#d1d0d4]">
                  {provenance.summary}
                </p>

                {provenance.status === 'UNTRUSTED_SIGNER' && (
                  <p className="mt-2 text-xs text-[#505050] dark:text-[#9e9ca3]">
                    An untrusted signing certificate chain means the issuer is not in the local trust list; it does not indicate file tampering.
                  </p>
                )}

                <dl className="mt-5 space-y-2.5 border-t border-[#d6d5d2] pt-4 text-xs dark:border-[#2f2e32]">
                  <div className="flex justify-between gap-4">
                    <dt className="text-[#505050] dark:text-[#9e9ca3]">Valid Signature</dt>
                    <dd className="font-medium text-[#000000] dark:text-[#fcfcfd]">
                      {provenance.is_valid ? 'Yes' : 'No'}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-[#505050] dark:text-[#9e9ca3]">Signer</dt>
                    <dd className="font-medium text-[#000000] dark:text-[#fcfcfd]">
                      {provenance.signer || 'None'}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-[#505050] dark:text-[#9e9ca3]">Claim Generator</dt>
                    <dd className="font-medium text-[#000000] dark:text-[#fcfcfd]">
                      {provenance.claim_generator || 'None'}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-[#505050] dark:text-[#9e9ca3]">Signing Time</dt>
                    <dd className="font-medium text-[#000000] dark:text-[#fcfcfd]">
                      {provenance.signing_time || 'None'}
                    </dd>
                  </div>
                </dl>

                {provenance.validation_errors?.length > 0 && (
                  <div
                    className={`mt-4 space-y-1.5 rounded-lg border p-3 text-xs ${
                      provenance.status === 'UNTRUSTED_SIGNER'
                        ? 'border-[#ffc61a]/40 bg-[#ffc61a]/15 text-amber-900 dark:text-[#ffc61a]'
                        : 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300'
                    }`}
                  >
                    {provenance.validation_errors.map((err, i) => (
                      <div key={i}>{err}</div>
                    ))}
                  </div>
                )}

                <details className="mt-5 rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
                  <summary className="flex cursor-pointer items-center justify-between px-3.5 py-2.5 text-xs font-medium text-[#373737] dark:text-[#d1d0d4]">
                    <span>Raw C2PA Provenance JSON</span>
                    <ChevronDown className="h-4 w-4" />
                  </summary>
                  <pre className="max-h-60 overflow-auto border-t border-[#d6d5d2] p-3.5 font-mono text-[11px] text-[#373737] dark:border-[#2f2e32] dark:text-[#d1d0d4]">
                    {JSON.stringify(provenance, null, 2)}
                  </pre>
                </details>
              </section>

              {/* Card 2: Multimodal Forensic Trust */}
              <section className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                    Multimodal Forensic Trust
                  </h2>
                  <span
                    className={`rounded-md px-2.5 py-1 text-xs font-semibold ${verdictBadgeClasses(
                      forensic.verdict
                    )}`}
                  >
                    {forensic.verdict}
                  </span>
                </div>

                <div className="mt-5 flex items-center gap-6">
                  <ScoreRing score={forensic.trust_score} verdict={forensic.verdict} />
                  <div className="space-y-1.5 text-xs">
                    <div className="text-sm font-medium text-[#000000] dark:text-[#fcfcfd]">
                      Probabilistic Forensic Score
                    </div>
                    <div className="text-[#505050] dark:text-[#9e9ca3]">
                      Audio track: {forensic.has_audio ? 'Detected' : 'Not detected'}
                    </div>
                    <div className="text-[#505050] dark:text-[#9e9ca3]">
                      Frames sampled: {result.media?.frame_count_sampled ?? 0}
                    </div>
                    <div className="text-[#505050] dark:text-[#9e9ca3]">
                      Signal reliability:{' '}
                      <span className="font-semibold text-[#000000] dark:text-[#fcfcfd]">
                        {forensic.signal_reliability || 'MEDIUM'}
                      </span>
                    </div>
                  </div>
                </div>

                {(forensic.quality_warnings?.length > 0 || forensic.details?.quality_warning) && (
                  <div className="mt-4 space-y-1 rounded-lg border border-[#ffc61a]/40 bg-[#ffc61a]/15 px-3.5 py-2.5 text-xs text-amber-900 dark:text-[#ffc61a]">
                    {(forensic.quality_warnings?.length > 0
                      ? forensic.quality_warnings
                      : [forensic.details.quality_warning]
                    ).map((w, i) => (
                      <div key={i}>{w}</div>
                    ))}
                  </div>
                )}

                <div className="mt-6 space-y-3.5 border-t border-[#d6d5d2] pt-5 dark:border-[#2f2e32]">
                  {modalityRows.map((m) => {
                    const available = m.score !== null && m.score !== undefined
                    const weightPct = m.weight !== undefined ? `${Math.round(m.weight * 100)}%` : null
                    return (
                      <div key={m.label}>
                        <div className="mb-1.5 flex items-center justify-between text-xs">
                          <span className="font-medium text-[#373737] dark:text-[#d1d0d4]">
                            {m.label}
                            {weightPct ? ` (weight ${weightPct})` : ''}
                          </span>
                          <span className="font-mono text-[#000000] dark:text-[#fcfcfd]">
                            {available ? `${Number(m.score).toFixed(1)} / 100` : 'N/A'}
                          </span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-[#d6d5d2] dark:bg-[#2f2e32]">
                          {available && (
                            <div
                              className="h-full rounded-full transition-all duration-700 ease-out"
                              style={{
                                width: `${Math.max(0, Math.min(100, Number(m.score)))}%`,
                                backgroundColor: scoreColorHex(Number(m.score)),
                              }}
                            />
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>

                {forensic.model_breakdown && Object.keys(forensic.model_breakdown).length > 0 && (
                  <details className="mt-5 rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]">
                    <summary className="flex cursor-pointer items-center justify-between px-3.5 py-2.5 text-xs font-medium text-[#373737] dark:text-[#d1d0d4]">
                      <span>Per-Model Breakdown</span>
                      <ChevronDown className="h-4 w-4" />
                    </summary>
                    <pre className="max-h-48 overflow-auto border-t border-[#d6d5d2] p-3.5 font-mono text-[11px] text-[#373737] dark:border-[#2f2e32] dark:text-[#d1d0d4]">
                      {JSON.stringify(forensic.model_breakdown, null, 2)}
                    </pre>
                  </details>
                )}
              </section>
            </div>

            {/* Flagged Frames Grid */}
            <section className="rounded-lg border border-[#d6d5d2] bg-[#ecebe8] p-6 dark:border-[#2f2e32] dark:bg-[#222124]">
              <h2 className="font-display text-2xl font-medium text-[#000000] dark:text-[#fcfcfd]">
                Flagged Frames
              </h2>
              {flaggedFrames.length === 0 ? (
                <p className="mt-3 text-sm text-[#505050] dark:text-[#9e9ca3]">
                  No sampled frames exceeded the visual manipulation threshold.
                </p>
              ) : (
                <div className="mt-5 grid gap-4 sm:grid-cols-2 md:grid-cols-4">
                  {flaggedFrames.map((frame) => (
                    <div
                      key={`${frame.frame_index}-${frame.timestamp_sec}`}
                      className="overflow-hidden rounded-lg border border-[#d6d5d2] bg-[#f5f4f0] dark:border-[#2f2e32] dark:bg-[#141314]"
                    >
                      {frame.thumbnail_b64 && (
                        <img
                          src={`data:image/jpeg;base64,${frame.thumbnail_b64}`}
                          alt={`Flagged frame ${frame.frame_index}`}
                          className="h-36 w-full object-cover"
                        />
                      )}
                      <div className="space-y-1 p-3 text-xs">
                        <div className="flex items-center justify-between font-medium text-[#000000] dark:text-[#fcfcfd]">
                          <span>Frame #{frame.frame_index}</span>
                          <span>{frame.timestamp_sec}s</span>
                        </div>
                        <div className="font-mono text-rose-600 dark:text-rose-400">
                          Fake Prob: {(frame.fake_probability * 100).toFixed(1)}%
                        </div>
                        {frame.reason && (
                          <p className="text-[11px] text-[#505050] dark:text-[#9e9ca3]">
                            {frame.reason}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}
      </div>
    </main>
  )
}
