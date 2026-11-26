"""Audio deepfake detection service with two-model ensemble and per-chunk logging."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import librosa
import numpy as np
import torch
from scipy.signal import butter, sosfiltfilt
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification

from backend.config import (
    AUDIO_CHUNK_OVERLAP_SEC,
    AUDIO_CHUNK_SEC,
    AUDIO_ENSEMBLE_MODEL_ID,
    AUDIO_FALLBACK_MODEL_ID,
    AUDIO_MAX_CHUNKS,
    AUDIO_MIN_CHUNK_SEC,
    AUDIO_MODEL_ID,
    AUDIO_SAMPLE_RATE,
)

_feature_extractor: Optional[AutoFeatureExtractor] = None
_model: Optional[AutoModelForAudioClassification] = None
_active_model_id: Optional[str] = None

_ens_feature_extractor: Optional[AutoFeatureExtractor] = None
_ens_model: Optional[AutoModelForAudioClassification] = None
_ens_attempted: bool = False

_device: Optional[torch.device] = None
_CALIBRATION_TEMPERATURE = 2.0


@dataclass
class AudioAnalysisResult:
    audio_trust: float
    fake_probability: float
    duration_sec: float
    chunks_analyzed: int


def is_audio_model_loaded() -> bool:
    return _model is not None and _feature_extractor is not None


def get_audio_model() -> tuple[AutoFeatureExtractor, AutoModelForAudioClassification, torch.device]:
    global _feature_extractor, _model, _active_model_id
    global _ens_feature_extractor, _ens_model, _ens_attempted, _device

    if _feature_extractor is None or _model is None:
        _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        try:
            _feature_extractor = AutoFeatureExtractor.from_pretrained(AUDIO_MODEL_ID)
            _model = AutoModelForAudioClassification.from_pretrained(AUDIO_MODEL_ID).to(_device)
            _active_model_id = AUDIO_MODEL_ID
        except Exception as exc:
            print(
                f"[audio] Failed to load {AUDIO_MODEL_ID} ({exc}); falling back to {AUDIO_FALLBACK_MODEL_ID}",
                flush=True,
            )
            _feature_extractor = AutoFeatureExtractor.from_pretrained(AUDIO_FALLBACK_MODEL_ID)
            _model = AutoModelForAudioClassification.from_pretrained(AUDIO_FALLBACK_MODEL_ID).to(_device)
            _active_model_id = AUDIO_FALLBACK_MODEL_ID
        _model.eval()
        id2label = getattr(_model.config, "id2label", {})
        print(f"[audio] Primary model={_active_model_id} id2label={id2label}", flush=True)

    if not _ens_attempted:
        _ens_attempted = True
        try:
            _ens_feature_extractor = AutoFeatureExtractor.from_pretrained(AUDIO_ENSEMBLE_MODEL_ID)
            _ens_model = AutoModelForAudioClassification.from_pretrained(
                AUDIO_ENSEMBLE_MODEL_ID
            ).to(_device)
            _ens_model.eval()
            ens_labels = getattr(_ens_model.config, "id2label", {})
            print(
                f"[audio] Ensemble model={AUDIO_ENSEMBLE_MODEL_ID} id2label={ens_labels}",
                flush=True,
            )
        except Exception as exc:
            print(
                f"[audio] Ensemble model {AUDIO_ENSEMBLE_MODEL_ID} unavailable ({exc}); using primary only",
                flush=True,
            )
            _ens_feature_extractor = None
            _ens_model = None

    return _feature_extractor, _model, _device


def _extract_fake_probability(
    probs: np.ndarray,
    id2label: dict[int, str],
    model_id: Optional[str] = None,
) -> float:
    fake_keywords = ("fake", "deepfake", "spoof", "manipulated", "synthetic", "ai")
    real_keywords = ("real", "authentic", "human", "bonafide", "bona-fide", "genuine")

    fake_idx: Optional[int] = None
    real_idx: Optional[int] = None
    for idx, label in id2label.items():
        low = str(label).lower()
        if any(k in low for k in fake_keywords):
            fake_idx = int(idx)
        elif any(k in low for k in real_keywords):
            real_idx = int(idx)

    if fake_idx is not None:
        return float(np.clip(probs[fake_idx], 0.0, 1.0))
    if real_idx is not None:
        return float(np.clip(1.0 - probs[real_idx], 0.0, 1.0))

    # Generic LABEL_0/LABEL_1 checkpoints (e.g., wavLM-base-Deepfake_V2) map 0=spoof, 1=bonafide.
    if model_id == "DavidCombei/wavLM-base-Deepfake_V2" or any(
        "label_0" in str(v).lower() for v in id2label.values()
    ):
        return float(np.clip(probs[0], 0.0, 1.0))
    return float(np.clip(probs[-1], 0.0, 1.0))


def _preprocess_audio(waveform: np.ndarray, sr: int) -> np.ndarray:
    """Apply 80 Hz high-pass filter to remove mic/fan hum, then peak-normalize."""
    if waveform.size > 32:
        sos = butter(4, 80.0, btype="highpass", fs=sr, output="sos")
        waveform = sosfiltfilt(sos, waveform).astype(np.float32)
    peak = float(np.max(np.abs(waveform)))
    if peak > 1e-6:
        waveform = (waveform / peak) * 0.95
    return waveform.astype(np.float32)


def _infer_chunk(
    chunk: np.ndarray,
    sr: int,
    feature_extractor: AutoFeatureExtractor,
    model: AutoModelForAudioClassification,
    device: torch.device,
    model_id: Optional[str],
) -> float:
    id2label = getattr(model.config, "id2label", {0: "fake", 1: "real"})
    inputs = feature_extractor(
        chunk,
        sampling_rate=sr,
        return_tensors="pt",
        padding=True,
    )
    inputs = {k: v.to(device) for k, v in inputs.items()}
    logits = model(**inputs).logits
    probs = torch.softmax(logits / _CALIBRATION_TEMPERATURE, dim=-1).cpu().numpy()[0]
    return _extract_fake_probability(probs, id2label, model_id)


def analyze_audio_track(
    wav_path: Optional[str | Path],
    target_sr: int = AUDIO_SAMPLE_RATE,
    chunk_sec: float = AUDIO_CHUNK_SEC,
    max_chunks: int = AUDIO_MAX_CHUNKS,
) -> Optional[AudioAnalysisResult]:
    """Run audio deepfake inference, returning None if wav_path is None or empty."""
    if wav_path is None:
        return None

    path = Path(wav_path)
    if not path.is_file():
        return None

    waveform, sr = librosa.load(str(path), sr=target_sr, mono=True)
    if waveform.size == 0:
        return None

    duration_sec = float(len(waveform) / sr)
    trimmed, _ = librosa.effects.trim(waveform, top_db=35)
    if trimmed.size >= int(AUDIO_MIN_CHUNK_SEC * sr):
        waveform = trimmed
    waveform = _preprocess_audio(waveform, sr)
    chunk_samples = max(sr, int(chunk_sec * sr))
    step_samples = max(sr, int(max(1.0, chunk_sec - AUDIO_CHUNK_OVERLAP_SEC) * sr))

    all_chunks: list[np.ndarray] = []
    for start in range(0, len(waveform), step_samples):
        segment = waveform[start : start + chunk_samples]
        if segment.size < int(AUDIO_MIN_CHUNK_SEC * sr):
            continue
        all_chunks.append(segment)
        if start + chunk_samples >= len(waveform):
            break

    if not all_chunks:
        all_chunks = [waveform]

    # Skip silent chunks without tiling short clips; fall back to highest-energy chunk if all quiet.
    speech_chunks = [c for c in all_chunks if float(np.sqrt(np.mean(c**2))) >= 0.015]
    if not speech_chunks:
        speech_chunks = [max(all_chunks, key=lambda c: float(np.sqrt(np.mean(c**2))))]
    chunks = speech_chunks[:max_chunks]

    feature_extractor, model, device = get_audio_model()

    chunk_fake_probs: list[float] = []
    with torch.no_grad():
        for idx, chunk in enumerate(chunks):
            p_primary = _infer_chunk(chunk, sr, feature_extractor, model, device, _active_model_id)
            if _ens_model is not None and _ens_feature_extractor is not None:
                p_ens = _infer_chunk(
                    chunk, sr, _ens_feature_extractor, _ens_model, device, AUDIO_ENSEMBLE_MODEL_ID
                )
                combined = 0.5 * p_primary + 0.5 * p_ens
                print(
                    f"[audio] chunk={idx} primary={p_primary:.4f} ensemble={p_ens:.4f} combined={combined:.4f}",
                    flush=True,
                )
                chunk_fake_probs.append(combined)
            else:
                print(f"[audio] chunk={idx} primary={p_primary:.4f}", flush=True)
                chunk_fake_probs.append(p_primary)

    mean_fake = float(np.mean(chunk_fake_probs))
    audio_trust = float(np.clip((1.0 - mean_fake) * 100.0, 0.0, 100.0))

    return AudioAnalysisResult(
        audio_trust=round(audio_trust, 2),
        fake_probability=round(mean_fake, 4),
        duration_sec=round(duration_sec, 3),
        chunks_analyzed=len(chunks),
    )
