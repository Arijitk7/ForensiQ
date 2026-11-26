"""FastAPI backend exposing /health and /analyze endpoints."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.config import (
    AUDIO_ALERT_THRESHOLD,
    BASE_MODALITY_WEIGHTS,
    DEFAULT_MAX_FRAMES,
    HIGH_RISK_FRAMES_ALERT_COUNT,
    STANDALONE_AUDIO_AUTHENTIC_THRESHOLD,
    STANDALONE_AUDIO_UNCERTAIN_THRESHOLD,
    VERDICT_AUTHENTIC_THRESHOLD,
    VERDICT_UNCERTAIN_THRESHOLD,
    VISUAL_ALERT_THRESHOLD,
)
from backend.media_utils import (
    detect_media_type,
    extract_audio_wav,
    load_image_frame,
    sample_video_frames,
)
from backend.schemas import (
    AnalysisResponse,
    ForensicResult,
    ForensicVerdict,
    HealthResponse,
    MediaMetadata,
    ModalityScores,
)
from backend.services.audio import analyze_audio_track, is_audio_model_loaded
from backend.services.lipsync_temporal import analyze_lipsync_and_temporal
from backend.services.provenance import verify_provenance
from backend.services.visual import analyze_visual_frames, is_visual_model_loaded

app = FastAPI(
    title="ForensiQ — Deepfake & Cryptographic Provenance Verifier",
    version="1.0.0",
)

_DEFAULT_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
_env_origins = [
    o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(_DEFAULT_ORIGINS + _env_origins)),
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)


def _compute_forensic_score(
    scores: ModalityScores,
    high_risk_frame_count: int = 0,
) -> tuple[float, dict[str, float], ForensicVerdict]:
    """Risk-aware fusion where only neural detectors (visual & audio) trigger weakest-link penalties."""
    available: dict[str, float] = {}
    if scores.visual_trust is not None:
        available["visual"] = scores.visual_trust
    if scores.audio_trust is not None:
        available["audio"] = scores.audio_trust
    if scores.lipsync_trust is not None:
        available["lipsync"] = scores.lipsync_trust
    if scores.temporal_trust is not None:
        available["temporal"] = scores.temporal_trust

    if not available:
        return 50.0, {}, "UNCERTAIN"

    raw_weight_sum = sum(BASE_MODALITY_WEIGHTS[k] for k in available)
    normalized_weights = {
        k: round(BASE_MODALITY_WEIGHTS[k] / raw_weight_sum, 4) for k in available
    }
    weighted_avg = sum(
        available[k] * (BASE_MODALITY_WEIGHTS[k] / raw_weight_sum) for k in available
    )

    # Only neural detectors (visual & audio) can trigger the weakest-link penalty;
    # heuristic lip-sync/temporal signals should not veto an authentic webcam clip.
    neural_scores = [
        s for s in (scores.visual_trust, scores.audio_trust) if s is not None
    ]
    weakest = min(neural_scores) if neural_scores else weighted_avg
    overall_trust = round(0.65 * weighted_avg + 0.35 * weakest, 2)

    single_modality_alert = (
        (scores.visual_trust is not None and scores.visual_trust < VISUAL_ALERT_THRESHOLD)
        or (scores.audio_trust is not None and scores.audio_trust < AUDIO_ALERT_THRESHOLD)
        or high_risk_frame_count >= HIGH_RISK_FRAMES_ALERT_COUNT
    )

    is_standalone_audio = scores.visual_trust is None and scores.audio_trust is not None

    if single_modality_alert:
        verdict: ForensicVerdict = "LIKELY_FAKE"
    elif is_standalone_audio:
        # Calibrate standalone audio so borderline scores (50-82) stay UNCERTAIN
        if overall_trust > STANDALONE_AUDIO_AUTHENTIC_THRESHOLD:
            verdict = "LIKELY_AUTHENTIC"
        elif overall_trust >= STANDALONE_AUDIO_UNCERTAIN_THRESHOLD or overall_trust >= VERDICT_UNCERTAIN_THRESHOLD:
            verdict = "UNCERTAIN"
        else:
            verdict = "LIKELY_FAKE"
    elif scores.visual_trust is not None and scores.visual_trust < 60.0 and overall_trust >= VERDICT_AUTHENTIC_THRESHOLD:
        # Never call a video LIKELY_AUTHENTIC when visual detector sees suspicious face artifacts
        verdict = "UNCERTAIN"
    elif overall_trust >= VERDICT_AUTHENTIC_THRESHOLD:
        verdict = "LIKELY_AUTHENTIC"
    elif overall_trust >= VERDICT_UNCERTAIN_THRESHOLD:
        verdict = "UNCERTAIN"
    else:
        verdict = "LIKELY_FAKE"

    return overall_trust, normalized_weights, verdict


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        models_loaded={
            "visual": is_visual_model_loaded(),
            "audio": is_audio_model_loaded(),
        },
    )


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_media(file: UploadFile = File(...)) -> AnalysisResponse:
    filename = file.filename or "upload.bin"
    suffix = Path(filename).suffix.lower()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / f"input{suffix}"
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        tmp_path.write_bytes(content)

        media_type = detect_media_type(tmp_path)
        if media_type == "unknown":
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported media file format '{suffix}'.",
            )

        provenance = verify_provenance(tmp_path)

        visual_trust: Optional[float] = None
        audio_trust: Optional[float] = None
        lipsync_trust: Optional[float] = None
        temporal_trust: Optional[float] = None
        high_risk_frame_count = 0
        flagged_frames = []
        details: dict = {}

        duration_sec: Optional[float] = None
        fps: Optional[float] = None
        frame_count_sampled = 0
        has_audio = False
        wav_path: Optional[Path] = None

        try:
            if media_type == "image":
                frame = load_image_frame(tmp_path)
                frame_count_sampled = 1
                vis_res = analyze_visual_frames([frame])
                visual_trust = vis_res.visual_trust
                high_risk_frame_count = vis_res.high_risk_frame_count
                flagged_frames = vis_res.flagged_frames
                details["visual"] = {
                    "mean_fake_prob": vis_res.mean_fake_prob,
                    "max_fake_prob": vis_res.max_fake_prob,
                    "frames_analyzed": vis_res.frames_analyzed,
                    "faces_detected_count": vis_res.faces_detected_count,
                    "high_risk_frame_count": vis_res.high_risk_frame_count,
                    "face_ratio": vis_res.face_ratio,
                    "sharpness_variance": vis_res.sharpness_variance,
                }
                if vis_res.quality_warning:
                    details["quality_warning"] = vis_res.quality_warning

            elif media_type == "video":
                frames, video_info = sample_video_frames(tmp_path, max_frames=DEFAULT_MAX_FRAMES)
                if not frames:
                    raise HTTPException(status_code=400, detail="Could not decode any frames from video.")
                duration_sec = video_info.duration_sec
                fps = video_info.fps
                frame_count_sampled = len(frames)

                wav_path = extract_audio_wav(tmp_path, output_wav_path=Path(tmpdir) / "audio.wav")
                has_audio = wav_path is not None

                vis_res = analyze_visual_frames(frames)
                visual_trust = vis_res.visual_trust
                high_risk_frame_count = vis_res.high_risk_frame_count
                flagged_frames = vis_res.flagged_frames
                details["visual"] = {
                    "mean_fake_prob": vis_res.mean_fake_prob,
                    "max_fake_prob": vis_res.max_fake_prob,
                    "frames_analyzed": vis_res.frames_analyzed,
                    "faces_detected_count": vis_res.faces_detected_count,
                    "high_risk_frame_count": vis_res.high_risk_frame_count,
                    "face_ratio": vis_res.face_ratio,
                    "sharpness_variance": vis_res.sharpness_variance,
                }
                if vis_res.quality_warning:
                    details["quality_warning"] = vis_res.quality_warning

                aud_res = analyze_audio_track(wav_path)
                if aud_res is not None:
                    audio_trust = aud_res.audio_trust
                    details["audio"] = {
                        "fake_probability": aud_res.fake_probability,
                        "duration_sec": aud_res.duration_sec,
                        "chunks_analyzed": aud_res.chunks_analyzed,
                    }

                lt_res = analyze_lipsync_and_temporal(
                    frames=frames,
                    frame_fake_probs=vis_res.frame_fake_probs,
                    wav_path=wav_path,
                    video_path=tmp_path,
                )
                lipsync_trust = lt_res.lipsync_trust
                temporal_trust = lt_res.temporal_trust
                details["lipsync_temporal"] = {
                    "lipsync_correlation": lt_res.lipsync_correlation,
                    "prob_variance": lt_res.prob_variance,
                    "landmark_jitter": lt_res.landmark_jitter,
                    "faces_detected_frames": lt_res.faces_detected_frames,
                    "backend_used": lt_res.backend_used,
                }

            elif media_type == "audio":
                wav_path = extract_audio_wav(tmp_path, output_wav_path=Path(tmpdir) / "audio.wav")
                has_audio = wav_path is not None
                aud_res = analyze_audio_track(wav_path)
                if aud_res is None:
                    raise HTTPException(status_code=400, detail="Could not decode audio stream.")
                audio_trust = aud_res.audio_trust
                duration_sec = aud_res.duration_sec
                details["audio"] = {
                    "fake_probability": aud_res.fake_probability,
                    "duration_sec": aud_res.duration_sec,
                    "chunks_analyzed": aud_res.chunks_analyzed,
                }
        finally:
            if wav_path is not None and wav_path.exists():
                wav_path.unlink(missing_ok=True)

        modality_scores = ModalityScores(
            visual_trust=visual_trust,
            audio_trust=audio_trust,
            lipsync_trust=lipsync_trust,
            temporal_trust=temporal_trust,
        )
        trust_score, weights_used, verdict = _compute_forensic_score(
            modality_scores,
            high_risk_frame_count=high_risk_frame_count,
        )

        forensic = ForensicResult(
            trust_score=trust_score,
            verdict=verdict,
            has_audio=has_audio,
            modality_scores=modality_scores,
            weights_used=weights_used,
            flagged_frames=flagged_frames,
            details=details,
        )
        media_meta = MediaMetadata(
            filename=filename,
            media_type=media_type,  # type: ignore[arg-type]
            duration_sec=duration_sec,
            fps=fps,
            frame_count_sampled=frame_count_sampled,
            has_audio=has_audio,
        )
        return AnalysisResponse(media=media_meta, provenance=provenance, forensic=forensic)
