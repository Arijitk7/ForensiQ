# ForensiQ — Multimodal Deepfake Detection & C2PA Provenance Verifier

A final-year engineering project that verifies digital media through two independent pipelines and reports **two separate assessments**:

1. **Cryptographic Provenance (C2PA)**: Deterministic manifest, hash, and certificate-chain checks using `c2pa-python`.
2. **Multimodal Forensic Trust (0–100)**: Probabilistic analysis across visual, audio, lip-sync, and temporal consistency signals.

Keeping provenance and ML forensics separate prevents a stripped metadata header from looking like a deepfake, and prevents an unverified certificate from being masked by a neural score.

## Architecture

```
deepfake-provenance-verifier/
├── backend/
│   ├── config.py                  # Model IDs, modality weights, thresholds
│   ├── main.py                    # FastAPI service (/health, /analyze)
│   ├── media_utils.py             # OpenCV frame sampling & FFmpeg WAV extraction
│   ├── schemas.py                 # Pydantic v2 request/response models
│   ├── services/
│   │   ├── provenance.py          # C2PA Reader & optional trust anchor validation
│   │   ├── visual.py              # Face-cropped visual ensemble
│   │   ├── audio.py               # Audio deepfake ensemble & 80 Hz preprocessing
│   │   └── lipsync_temporal.py    # 10 FPS mouth-RMS correlation & landmark jitter
│   └── vendor/GenD/               # Vendored GenD CLIP architecture helpers
├── frontend/                      # React 19 + Vite + Tailwind v4 web interface
├── tests/                         # Unit & API tests (unittest + TestClient)
├── .env.example                   # Sample environment variables
└── requirements.txt               # Python dependencies
```

### Verification Pipelines

- **C2PA Provenance (`backend/services/provenance.py`)**: Classifies embedded Content Credentials into `VERIFIED`, `UNTRUSTED_SIGNER` (manifest and asset hashes intact, but signing certificate is not in the local trust list), `TAMPERED`, `NO_MANIFEST`, `UNSUPPORTED`, or `ERROR`.
- **Visual Forensics (`backend/services/visual.py`)**: Samples up to 24 frames uniformly, detects and crops faces with 20% padding (skipping non-face frames unless zero faces appear), and runs `GenD_CLIP_L_14` + `SigLIP2` on video or `SigLIP2` + `Swin` on images. Video-level risk uses order statistics (`0.20*mean + 0.25*median + 0.30*P75 + 0.25*P90`).
- **Audio Forensics (`backend/services/audio.py`)**: Extracts 16 kHz mono PCM WAV via FFmpeg, applies an 80 Hz Butterworth high-pass filter and peak normalization, skips silent chunks, and runs `MelodyMachine/Deepfake-audio-detection-V2` paired with `Hemgg/Deepfake-audio-detection` (or configured fallback). Missing audio tracks return `null` and re-normalize active modality weights.
- **Lip-Sync & Temporal (`backend/services/lipsync_temporal.py`)**: Extracts a dense 10 FPS, 4-second window around peak RMS audio energy to correlate mouth aperture with audio energy across `-2` to `+2` frame lags, and measures nose-tip/inter-ocular normalized landmark jitter.
- **Risk-Aware Fusion (`backend/main.py`)**: Computes `0.65 * weighted_avg + 0.35 * min(active_scores)` and forces `LIKELY_FAKE` if `visual_trust < 45`, `audio_trust < 40`, or `>= 3` face frames exceed 75% fake probability.

## Local Setup

### Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- FFmpeg on `PATH` (or via `imageio-ffmpeg` in `.venv`)

### 1. Backend Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

Open `http://localhost:5173` and click **Launch Verifier**.

### 3. Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Environment Variables & Deployment

Copy `.env.example` when configuring local or hosted environments:

| Variable | Scope | Description | Default |
|---|---|---|---|
| `VITE_API_BASE_URL` | Frontend | Base URL of the FastAPI backend (e.g. `https://api.example.com`) | Current host `:8000` |
| `CORS_ORIGINS` | Backend | Comma-separated allowed frontend origins for CORS | `http://localhost:5173,http://127.0.0.1:5173` |
| `C2PA_TRUST_ANCHORS_PATH` | Backend | Path to PEM trust bundle for C2PA issuer verification | `backend/c2pa_trust_anchors.pem` |
| `MEDIAPIPE_FACE_LANDMARKER_PATH` | Backend | Optional local MediaPipe `face_landmarker.task` file | `models/face_landmarker.task` |
| `HF_HUB_OFFLINE` | Backend | Set to `1` to load only from local Hugging Face cache | Unset |

### Free Cloud Deployment (Vercel + Hugging Face Spaces)

- **Backend on Hugging Face Spaces (Free 16 GB RAM)**: Create a new **Docker** Space, push this repository (uses the root `Dockerfile` and `requirements.txt` on port `7860`), and set `CORS_ORIGINS` to your deployed frontend URL.
- **Frontend on Vercel / Cloudflare Pages (Free)**: Set root directory to `frontend`, build command to `npm run build`, output directory to `dist`, and `VITE_API_BASE_URL` to your Hugging Face Space URL (`https://<user>-<space>.hf.space`).
- **Local `.venv` vs. Split Cloud Deployment**: For local development, run the FastAPI backend inside `.venv` on port `8000` and the Vite dev server on port `5173` (without setting `VITE_API_BASE_URL`, the frontend automatically targets the current host on `:8000`). For hosted/split deployments, serve `frontend/dist` on a static host with `VITE_API_BASE_URL` pointing to your backend URL, and set `CORS_ORIGINS` on the backend to include your deployed frontend origin.
- **Memory & Compute**: Running multiple PyTorch/Transformers models (`GenD_CLIP_L_14`, `SigLIP2`, `Swin`, and audio classifiers) requires ~4–6 GB RAM on CPU (or a GPU instance for low-latency video inference). Free-tier PaaS containers with 512 MB RAM will OOM when loading all models; use an 8 GB+ VM or GPU container for the backend.
- **C2PA Trust List**: By default, manifests signed by third-party CAs (such as OpenAI or Adobe) report `UNTRUSTED_SIGNER` until you provide a C2PA root/intermediate PEM bundle at `backend/c2pa_trust_anchors.pem` or via `C2PA_TRUST_ANCHORS_PATH`.

## Known Limitations

- **Social Media Re-encoding**: Messaging apps and social platforms (WhatsApp, Instagram, X) strip C2PA metadata (`NO_MANIFEST`) and heavily recompress video/audio, which can lower forensic scores on authentic clips.
- **Short or Noisy Audio**: Clips under ~1 second or recorded in loud environments offer limited acoustic evidence. Videos without an audio stream skip Audio and Lip-Sync scoring and re-normalize Visual/Temporal weights.
- **Neural TTS & Voice Cloning**: High-fidelity neural TTS can evade individual acoustic detectors; per-model chunk probabilities are logged to the backend console for inspection.
- **Independent Interpretation**: Cryptographic provenance verifies origin/integrity from the signing tool, whereas forensic trust is a probabilistic estimate. Always read both cards separately.
