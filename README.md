<div align="center">

# ForensiQ

**Deterministic C2PA Cryptographic Provenance + Multimodal Deepfake Forensics**

[![Live Demo](https://img.shields.io/badge/Live_Demo-forensi--q--ten.vercel.app-10b981?style=for-the-badge&logo=vercel&logoColor=white)](https://forensi-q-ten.vercel.app/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![C2PA](https://img.shields.io/badge/C2PA_2.1-Content_Credentials-131313?style=for-the-badge)](https://c2pa.org/)

[Live Demo](https://forensi-q-ten.vercel.app/) · [Architecture](#architecture) · [Quick Start](#quick-start) · [Cloud + Tunnel](#cloud--tunnel-setup) · [Known Limitations](#known-limitations)

</div>

---

ForensiQ verifies digital media through **two strictly independent pipelines**:

1. **Cryptographic Provenance (`C2PA`)** — Deterministic manifest, hard-binding hash, and certificate-chain verification via `c2pa-python`.
2. **Multimodal Forensic Trust (`0–100`)** — Probabilistic ensemble across visual, audio, lip-sync, and temporal consistency signals.

> Keeping provenance and neural forensics separate prevents stripped social-media metadata from looking like a deepfake, and prevents an untrusted certificate from being masked by a neural score.

---

## Architecture

```mermaid
flowchart LR
    A["Media Upload<br/>(Video · Image · Audio)"] --> B["C2PA Reader<br/>(Deterministic)"]
    A --> C["Forensic Pipeline<br/>(Probabilistic)"]

    B --> B1["VERIFIED / UNTRUSTED_SIGNER<br/>TAMPERED / NO_MANIFEST"]

    C --> C1["Visual<br/>GenD CLIP + OpenFake SwinV2 / SigLIP2"]
    C --> C2["Audio<br/>ASVspoof5 XLSR-300M + MelodyMachine"]
    C --> C3["Lip-Sync<br/>10 FPS Aperture vs RMS"]
    C --> C4["Temporal<br/>Landmark Jitter + Variance"]

    C1 & C2 & C3 & C4 --> D["Risk-Aware Fusion<br/>(0–100 Trust Score)"]
```

### Verification Pipelines

| Pipeline | Signals & Models | Key Behavior |
|---|---|---|
| **C2PA Provenance** | `c2pa-python` (`Reader` + optional trust anchors) | Separates `VERIFIED` and `UNTRUSTED_SIGNER` from `TAMPERED` hash mismatches or `NO_MANIFEST`. |
| **Visual Forensics** | `bendavidsteel/openfake-swinv2-base` + `SigLIP2` (image) / `GenD_CLIP_L_14` + `openfake-swinv2-base` (video) | Uses native-resolution multi-crops, `face_ratio` gating (`>= 0.04`), Laplacian sharpness weighting, and low-quality outlier dampening. Optional `ENABLE_SMAUG_DETECTOR=true` adds `abacusai/Smaug-AI-Image-Detector`. |
| **Audio Forensics** | `ThakiCloud/Thaki-VoiceSpoof-W2V2-Large` (ASVspoof 5 / `XLSR-300M` fallback) + `MelodyMachine/Deepfake-audio-detection-V2` | Extracts 16 kHz mono WAV via FFmpeg, trims silence (`top_db=35`), applies 80 Hz high-pass filter, slices overlapping 4.0s speech windows, and maps borderline standalone audio (`50–82`) to `UNCERTAIN`. |
| **Lip-Sync & Temporal** | MediaPipe Face Landmarks + `scipy` / RMS energy | Correlates inner-lip aperture at 10 FPS against RMS audio energy across ±2 frame lags and penalizes second-order landmark jitter. |
| **Risk-Aware Fusion** | `0.65 * weighted_avg + 0.35 * min(active_scores)` | Forces `LIKELY_FAKE` if `visual_trust < 45`, `audio_trust < 40`, or `>= 3` face frames exceed 75% fake probability. |

---

## Quick Start

### Prerequisites
- Python **3.11+**
- Node.js **18+** and `npm`
- FFmpeg on `PATH` (or bundled via `imageio-ffmpeg`)

### 1. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

Open `http://localhost:5173` and click **Launch Verifier**.

### 3. Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Cloud + Tunnel Setup

The frontend is hosted on Vercel at **[forensi-q-ten.vercel.app](https://forensi-q-ten.vercel.app/)**. Because the ML backend requires ~4–6 GB RAM for PyTorch/Transformers weights, you can run the backend on your machine (or a GPU VM) and expose it securely with a free Cloudflare Quick Tunnel:

1. **Install `cloudflared` (first time only):**
   ```powershell
   winget install Cloudflare.cloudflared
   ```
2. **Start the backend and tunnel in two terminals:**
   ```powershell
   # Terminal 1: Start inference API
   .\.venv\Scripts\uvicorn.exe backend.main:app --port 8000

   # Terminal 2: Expose publicly
   cloudflared tunnel --url http://localhost:8000
   ```
3. **Connect from any browser or phone:**
   - **Direct link:** Open `https://forensi-q-ten.vercel.app/?api=https://<your-tunnel>.trycloudflare.com`
   - **Manual:** Open **[forensi-q-ten.vercel.app](https://forensi-q-ten.vercel.app/)**, click **Launch Verifier** → **Backend URL**, paste the `trycloudflare.com` URL, and click **Connect**. Once the top-right badge turns green (**API Online**), upload any video, image, or audio file.

<details>
<summary><strong>Environment Variables</strong></summary>

| Variable | Scope | Description | Default |
|---|---|---|---|
| `VITE_API_BASE_URL` | Frontend | Base URL of the FastAPI backend | Current host `:8000` |
| `CORS_ORIGINS` | Backend | Comma-separated allowed frontend origins | `localhost:5173` + `*.vercel.app` |
| `C2PA_TRUST_ANCHORS_PATH` | Backend | Path to PEM trust bundle for C2PA issuer verification | `backend/c2pa_trust_anchors.pem` |
| `MEDIAPIPE_FACE_LANDMARKER_PATH` | Backend | Optional local MediaPipe `face_landmarker.task` file | `models/face_landmarker.task` |
| `HF_HUB_OFFLINE` | Backend | Set to `1` to load only from local Hugging Face cache | Unset |

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

```text
ForensiQ/
├── backend/
│   ├── config.py                  # Model IDs, modality weights, thresholds
│   ├── main.py                    # FastAPI service (/health, /analyze)
│   ├── media_utils.py             # OpenCV frame sampling & FFmpeg WAV extraction
│   ├── schemas.py                 # Pydantic v2 request/response models
│   ├── services/
│   │   ├── provenance.py          # C2PA Reader & trust anchor validation
│   │   ├── visual.py              # Face-cropped visual ensemble
│   │   ├── audio.py               # Audio deepfake ensemble & 80 Hz preprocessing
│   │   └── lipsync_temporal.py    # 10 FPS mouth-RMS correlation & landmark jitter
│   └── vendor/GenD/               # Vendored GenD CLIP architecture helpers
├── frontend/                      # React 19 + Vite + Tailwind v4 web interface
├── tests/                         # Unit & API tests (unittest + TestClient)
├── Dockerfile                     # Container image for FastAPI + FFmpeg + OpenCV
└── requirements.txt               # Python runtime dependencies
```

</details>

---

## Known Limitations

- **Social Media Re-encoding**: Platforms like WhatsApp, Instagram, and X strip C2PA metadata (`NO_MANIFEST`) and heavily recompress video/audio, which can lower forensic scores on authentic clips.
- **Short or Noisy Audio**: Clips under ~1 second or recorded in loud environments offer limited acoustic evidence. Videos without an audio stream skip Audio and Lip-Sync scoring and re-normalize Visual/Temporal weights.
- **Neural TTS & Voice Cloning**: High-fidelity neural TTS can evade individual acoustic detectors; per-model chunk probabilities are logged to the backend console for inspection.
- **Independent Interpretation**: Cryptographic provenance verifies origin/integrity from the signing tool, whereas forensic trust is a probabilistic estimate. Always read both cards separately.
