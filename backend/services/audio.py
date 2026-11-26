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
_vad_model: Optional[object] = None
_vad_attempted: bool = False

_device: Optional[torch.device] = None
_CALIBRATION_TEMPERATURE = 2.0


@dataclass
class AudioAnalysisResult:
    audio_trust: Optional[float]
    fake_probability: Optional[float]
    duration_sec: float
    chunks_analyzed: int
    has_speech: bool = False
    speech_timestamps: list | None = None
    audio_status_note: Optional[str] = None
    model_breakdown: dict | None = None


def _get_vad_model():
    global _vad_model, _vad_attempted
    if not _vad_attempted:
        _vad_attempted = True
        try:
            from silero_vad import load_silero_vad

            _vad_model = load_silero_vad()
            print("[audio] Silero VAD loaded", flush=True)
        except Exception as exc:
            print(f"[audio] Silero VAD unavailable ({exc}); using energy fallback", flush=True)
            _vad_model = None
    return _vad_model


def assess_speech_vs_music(
    waveform: np.ndarray,
    sr: int,
    speech_timestamps: Optional[list[dict]] = None,
) -> tuple[bool, list[dict], Optional[str]]:
    """Use Silero VAD + 100ms RMS floor (p20/p80) + sub-bass ratio to separate speech from music."""
    if waveform.size < int(0.5 * sr):
        return False, [], "Audio clip too short (<0.5s) for voice-spoof analysis."

    y = waveform.astype(np.float32)
    total_sec = float(len(y) / sr)
    rms_all = float(np.sqrt(np.mean(y**2)))
    if rms_all < 0.006:
        return False, [], "Near-silent audio track — voice spoof check skipped."

    if speech_timestamps is None:
        vad = _get_vad_model()
        if vad is not None:
            from silero_vad import get_speech_timestamps

            speech_timestamps = get_speech_timestamps(
                torch.from_numpy(y), vad, sampling_rate=sr, return_seconds=True
            )
        else:
            speech_timestamps = [{"start": 0.0, "end": total_sec}]

    total_speech_sec = sum(max(0.0, float(s["end"]) - float(s["start"])) for s in speech_timestamps)
    speech_ratio = total_speech_sec / max(total_sec, 1e-6)

    # 100ms RMS floor: real speech has quiet pauses (p20/p80 < 0.22), music fills pauses
    hop = max(1, int(0.10 * sr))
    frame_rms = librosa.feature.rms(y=y, frame_length=hop, hop_length=hop)[0]
    p20 = float(np.percentile(frame_rms, 20)) if frame_rms.size else 0.0
    p80 = float(np.percentile(frame_rms, 80)) if frame_rms.size else 1e-6
    p25 = float(np.percentile(frame_rms, 25)) if frame_rms.size else 0.0
    p85 = float(np.percentile(frame_rms, 85)) if frame_rms.size else 1e-6
    floor_20_80 = p20 / max(p80, 1e-6)
    floor_25_85 = p25 / max(p85, 1e-6)

    # Sub-bass (<180 Hz) vs vocal band (300-3400 Hz) energy ratio
    freqs = np.fft.rfftfreq(len(y), d=1.0 / sr)
    mag2 = np.abs(np.fft.rfft(y)) ** 2
    sub_bass_e = float(np.sum(mag2[freqs < 180.0]))
    vocal_e = float(np.sum(mag2[(freqs >= 300.0) & (freqs <= 3400.0)])) + 1e-12
    sub_bass_ratio = sub_bass_e / vocal_e

    spectral_bw = float(np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr)))
    tempo_strength = float(np.mean(librosa.onset.onset_strength(y=y, sr=sr)))

    print(
        f"[audio] VAD speech_sec={total_speech_sec:.2f}s/{total_sec:.2f}s (ratio={speech_ratio:.2f}) "
        f"p20/p80={floor_20_80:.2f} p25/p85={floor_25_85:.2f} sub_bass={sub_bass_ratio:.2f} "
        f"bw={spectral_bw:.0f}Hz onset={tempo_strength:.2f}",
        flush=True,
    )

    if total_speech_sec < 1.0:
        return False, speech_timestamps, "No sustained human speech detected (<1.0s) — voice spoof check skipped."
    if floor_20_80 >= 0.25 or (floor_20_80 >= 0.18 and sub_bass_ratio >= 0.18):
        return False, speech_timestamps, "Music or singing accompaniment detected — voice spoof check skipped."
    return True, speech_timestamps, None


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
    waveform = _preprocess_audio(waveform, sr)

    has_speech, speech_timestamps, status_note = assess_speech_vs_music(waveform, sr)
    if not has_speech:
        print(f"[audio] {status_note}", flush=True)
        return AudioAnalysisResult(
            audio_trust=None,
            fake_probability=None,
            duration_sec=round(duration_sec, 3),
            chunks_analyzed=0,
            has_speech=False,
            speech_timestamps=speech_timestamps,
            audio_status_note=status_note,
            model_breakdown={},
        )

    # Concatenate only VAD-verified speech segments before slicing into 4.0s chunks
    vad_segments = [
        waveform[int(float(s["start"]) * sr) : int(float(s["end"]) * sr)]
        for s in speech_timestamps
        if int(float(s["end"]) * sr) > int(float(s["start"]) * sr)
    ]
    speech_audio = np.concatenate(vad_segments) if vad_segments else waveform

    chunk_samples = max(sr, int(chunk_sec * sr))
    step_samples = max(sr, int(max(1.0, chunk_sec - AUDIO_CHUNK_OVERLAP_SEC) * sr))

    all_chunks: list[np.ndarray] = []
    for start in range(0, len(speech_audio), step_samples):
        segment = speech_audio[start : start + chunk_samples]
        if segment.size < int(AUDIO_MIN_CHUNK_SEC * sr):
            continue
        all_chunks.append(segment)
        if start + chunk_samples >= len(speech_audio):
            break

    if not all_chunks:
        all_chunks = [speech_audio]
    chunks = all_chunks[:max_chunks]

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
        has_speech=True,
        speech_timestamps=speech_timestamps,
    )
