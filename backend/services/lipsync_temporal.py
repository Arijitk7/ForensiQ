"""Lip-sync (MediaPipe + librosa RMS) and temporal consistency scoring."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import librosa
import mediapipe as mp
import numpy as np
from scipy.stats import pearsonr

from backend.config import AUDIO_SAMPLE_RATE
from backend.media_utils import SampledFrame, sample_dense_video_window

_UPPER_INNER_LIP = 13
_LOWER_INNER_LIP = 14
_LEFT_MOUTH_CORNER = 78
_RIGHT_MOUTH_CORNER = 308
_STABLE_FACE_INDICES = (1, 33, 263, 152)


@dataclass
class LipSyncTemporalResult:
    lipsync_trust: Optional[float]
    temporal_trust: Optional[float]
    lipsync_correlation: Optional[float]
    prob_variance: Optional[float]
    landmark_jitter: Optional[float]
    faces_detected_frames: int
    backend_used: str


def _normalize_face_anchors(pts: np.ndarray) -> np.ndarray:
    """Center landmarks on nose tip (index 0) and scale by inter-ocular distance (indices 1, 2)."""
    nose = pts[0]
    inter_ocular = float(np.linalg.norm(pts[2] - pts[1])) + 1e-6
    return (pts - nose) / inter_ocular


def _find_face_landmarker_task() -> Optional[Path]:
    env_path = os.environ.get("MEDIAPIPE_FACE_LANDMARKER_PATH")
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    default_path = Path("models") / "face_landmarker.task"
    if default_path.is_file():
        return default_path
    return None


def _extract_landmarks_mediapipe_solutions(
    frames: list[SampledFrame],
) -> tuple[list[Optional[float]], list[Optional[np.ndarray]]]:
    lip_openings: list[Optional[float]] = []
    anchors: list[Optional[np.ndarray]] = []

    with mp.solutions.face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        refine_landmarks=False,
        min_detection_confidence=0.5,
    ) as face_mesh:
        for frame in frames:
            res = face_mesh.process(frame.image_rgb)
            if not res.multi_face_landmarks:
                lip_openings.append(None)
                anchors.append(None)
                continue
            lm = res.multi_face_landmarks[0].landmark
            upper = np.array([lm[_UPPER_INNER_LIP].x, lm[_UPPER_INNER_LIP].y])
            lower = np.array([lm[_LOWER_INNER_LIP].x, lm[_LOWER_INNER_LIP].y])
            left_c = np.array([lm[_LEFT_MOUTH_CORNER].x, lm[_LEFT_MOUTH_CORNER].y])
            right_c = np.array([lm[_RIGHT_MOUTH_CORNER].x, lm[_RIGHT_MOUTH_CORNER].y])

            mouth_width = float(np.linalg.norm(right_c - left_c)) + 1e-6
            lip_openings.append(float(np.linalg.norm(lower - upper)) / mouth_width)
            pts = np.array([[lm[i].x, lm[i].y] for i in _STABLE_FACE_INDICES], dtype=np.float32)
            anchors.append(_normalize_face_anchors(pts))

    return lip_openings, anchors


def _extract_landmarks_mediapipe_tasks(
    frames: list[SampledFrame],
    task_path: Path,
) -> tuple[list[Optional[float]], list[Optional[np.ndarray]]]:
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision

    options = mp_vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(task_path)),
        num_faces=1,
        running_mode=mp_vision.RunningMode.IMAGE,
    )
    lip_openings: list[Optional[float]] = []
    anchors: list[Optional[np.ndarray]] = []

    with mp_vision.FaceLandmarker.create_from_options(options) as landmarker:
        for frame in frames:
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame.image_rgb)
            res = landmarker.detect(mp_img)
            if not res.face_landmarks:
                lip_openings.append(None)
                anchors.append(None)
                continue
            lm = res.face_landmarks[0]
            upper = np.array([lm[_UPPER_INNER_LIP].x, lm[_UPPER_INNER_LIP].y])
            lower = np.array([lm[_LOWER_INNER_LIP].x, lm[_LOWER_INNER_LIP].y])
            left_c = np.array([lm[_LEFT_MOUTH_CORNER].x, lm[_LEFT_MOUTH_CORNER].y])
            right_c = np.array([lm[_RIGHT_MOUTH_CORNER].x, lm[_RIGHT_MOUTH_CORNER].y])

            mouth_width = float(np.linalg.norm(right_c - left_c)) + 1e-6
            lip_openings.append(float(np.linalg.norm(lower - upper)) / mouth_width)
            pts = np.array([[lm[i].x, lm[i].y] for i in _STABLE_FACE_INDICES], dtype=np.float32)
            anchors.append(_normalize_face_anchors(pts))

    return lip_openings, anchors


def _extract_face_proxy_opencv(
    frames: list[SampledFrame],
) -> tuple[list[Optional[float]], list[Optional[np.ndarray]]]:
    """Fallback tracker when MediaPipe solutions or a local .task model are unavailable."""
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_alt2.xml"
    if not cascade_path.is_file():
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(str(cascade_path))

    lip_proxies: list[Optional[float]] = []
    anchors: list[Optional[np.ndarray]] = []

    for frame in frames:
        h, w = frame.image_rgb.shape[:2]
        gray = cv2.cvtColor(frame.image_rgb, cv2.COLOR_RGB2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40))
        if len(faces) == 0:
            lip_proxies.append(None)
            anchors.append(None)
            continue

        x, y, fw, fh = max(faces, key=lambda b: int(b[2]) * int(b[3]))
        mouth_roi = gray[
            y + int(0.62 * fh) : y + int(0.90 * fh),
            x + int(0.25 * fw) : x + int(0.75 * fw),
        ]
        if mouth_roi.size > 0:
            dy = cv2.Sobel(mouth_roi, cv2.CV_32F, 0, 1, ksize=3)
            lip_proxies.append(float(np.mean(np.abs(dy)) / 255.0))
        else:
            lip_proxies.append(None)

        pts = np.array(
            [
                [(x + 0.5 * fw) / w, (y + 0.5 * fh) / h],
                [x / w, y / h],
                [(x + fw) / w, y / h],
                [(x + 0.5 * fw) / w, (y + fh) / h],
            ],
            dtype=np.float32,
        )
        anchors.append(_normalize_face_anchors(pts))

    return lip_proxies, anchors


def _find_peak_audio_window(
    y: np.ndarray,
    sr: int,
    window_sec: float = 4.0,
) -> float:
    """Return start_sec of the 4-second window with highest RMS audio energy."""
    total_sec = len(y) / float(sr)
    if total_sec <= window_sec:
        return 0.0

    hop_length = 256
    rms = librosa.feature.rms(y=y, frame_length=512, hop_length=hop_length)[0]
    win_frames = max(1, int(round(window_sec * sr / hop_length)))
    if len(rms) <= win_frames:
        return 0.0

    cumsum = np.cumsum(np.insert(rms, 0, 0.0))
    window_sums = cumsum[win_frames:] - cumsum[:-win_frames]
    best_frame = int(np.argmax(window_sums))
    return float(best_frame * hop_length / sr)


def _compute_lipsync_trust(
    frames: list[SampledFrame],
    lip_series: list[Optional[float]],
    wav_path: Optional[str | Path],
    y: Optional[np.ndarray] = None,
    sr: int = AUDIO_SAMPLE_RATE,
) -> tuple[Optional[float], Optional[float]]:
    if wav_path is None and y is None:
        return None, None

    if y is None:
        path = Path(wav_path)  # type: ignore[arg-type]
        if not path.is_file():
            return None, None
        y, sr = librosa.load(str(path), sr=AUDIO_SAMPLE_RATE, mono=True)

    if y.size == 0:
        return None, None

    valid_indices = [i for i, v in enumerate(lip_series) if v is not None]
    if len(valid_indices) < 4:
        return None, None

    # Bandpass filter vocal range (300-3400 Hz) before RMS energy
    from scipy.signal import butter, sosfiltfilt

    if y.size > 32:
        sos = butter(4, [300.0, 3400.0], btype="bandpass", fs=sr, output="sos")
        y_vocal = sosfiltfilt(sos, y).astype(np.float32)
    else:
        y_vocal = y

    hop_length = 256
    rms = librosa.feature.rms(y=y_vocal, frame_length=512, hop_length=hop_length)[0]
    if rms.size < 2:
        return None, None

    rms_times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop_length)
    lip_vals = np.array([lip_series[i] for i in valid_indices], dtype=np.float64)
    frame_times = np.array([frames[i].timestamp_sec for i in valid_indices], dtype=np.float64)
    audio_vals = np.interp(frame_times, rms_times, rms)

    if np.std(lip_vals) < 1e-6 or np.std(audio_vals) < 1e-6:
        return 50.0, 0.0

    # Test -3 to +3 frame lags (+/-200ms at 14 FPS)
    best_r = -1.0
    for shift in (-3, -2, -1, 0, 1, 2, 3):
        if shift == 0:
            a, b = lip_vals, audio_vals
        elif shift > 0 and len(lip_vals) > shift + 3:
            a, b = lip_vals[shift:], audio_vals[:-shift]
        elif shift < 0 and len(lip_vals) > abs(shift) + 3:
            a, b = lip_vals[:shift], audio_vals[-shift:]
        else:
            continue
        if np.std(a) < 1e-6 or np.std(b) < 1e-6:
            continue
        r, _ = pearsonr(a, b)
        if not np.isnan(r) and r > best_r:
            best_r = float(r)

    if best_r < -1.0 + 1e-9:
        best_r = 0.0

    # Map positive correlation (r >= 0.25) cleanly into 70-95/100 trust.
    if best_r >= 0.25:
        trust = 70.0 + min(1.0, (best_r - 0.25) / 0.60) * 25.0
    elif best_r >= 0.0:
        trust = 50.0 + (best_r / 0.25) * 20.0
    else:
        trust = max(15.0, 50.0 + best_r * 35.0)

    return round(float(np.clip(trust, 0.0, 100.0)), 2), round(best_r, 4)


def _compute_temporal_trust(
    frame_fake_probs: list[float],
    anchors: list[Optional[np.ndarray]],
) -> tuple[Optional[float], Optional[float], Optional[float]]:
    if len(frame_fake_probs) < 2:
        return None, None, None

    probs = np.asarray(frame_fake_probs, dtype=np.float64)
    prob_var = float(np.var(probs))
    prob_diff_std = float(np.std(np.diff(probs)))
    prob_penalty = min(40.0, (prob_var * 150.0) + (prob_diff_std * 60.0))

    # Second-order difference captures high-frequency landmark jitter rather than smooth motion.
    accelerations: list[float] = []
    valid_anchors = [a for a in anchors if a is not None]
    if len(valid_anchors) >= 3:
        for i in range(1, len(valid_anchors) - 1):
            acc = valid_anchors[i + 1] - 2.0 * valid_anchors[i] + valid_anchors[i - 1]
            accelerations.append(float(np.mean(np.linalg.norm(acc, axis=-1))))

    jitter = float(np.mean(accelerations)) if accelerations else 0.0
    jitter_penalty = min(40.0, jitter * 200.0)

    temporal_trust = float(np.clip(100.0 - prob_penalty - jitter_penalty, 0.0, 100.0))
    return round(temporal_trust, 2), round(prob_var, 6), round(jitter, 6)


def _extract_lip_and_anchors(
    frames: list[SampledFrame],
) -> tuple[list[Optional[float]], list[Optional[np.ndarray]], str]:
    task_path = _find_face_landmarker_task()
    if hasattr(mp, "solutions") and hasattr(mp.solutions, "face_mesh"):
        lip_series, anchors = _extract_landmarks_mediapipe_solutions(frames)
        return lip_series, anchors, "mediapipe_solutions"
    if task_path is not None:
        lip_series, anchors = _extract_landmarks_mediapipe_tasks(frames, task_path)
        return lip_series, anchors, "mediapipe_tasks"
    lip_series, anchors = _extract_face_proxy_opencv(frames)
    return lip_series, anchors, "opencv_haar_fallback"


def analyze_lipsync_and_temporal(
    frames: list[SampledFrame],
    frame_fake_probs: list[float],
    wav_path: Optional[str | Path] = None,
    video_path: Optional[str | Path] = None,
    has_speech: bool = True,
    speech_timestamps: Optional[list[dict]] = None,
    audio_available: bool = True,
) -> LipSyncTemporalResult:
    if not frames:
        raise ValueError("No frames provided for lip-sync/temporal analysis")

    _, anchors, backend_used = _extract_lip_and_anchors(frames)
    faces_detected = sum(1 for a in anchors if a is not None)
    temporal_trust, prob_var, jitter = _compute_temporal_trust(frame_fake_probs, anchors)

    lipsync_trust: Optional[float] = None
    lipsync_corr: Optional[float] = None

    # Strict gate: never run Lip-Sync if audio was skipped/music/silent or no speech detected
    if (
        audio_available
        and has_speech
        and wav_path is not None
        and Path(wav_path).is_file()
        and video_path is not None
        and Path(video_path).is_file()
    ):
        y, sr = librosa.load(str(wav_path), sr=AUDIO_SAMPLE_RATE, mono=True)
        if y.size > 0:
            if speech_timestamps:
                longest = max(
                    speech_timestamps,
                    key=lambda s: float(s["end"]) - float(s["start"]),
                )
                mid = 0.5 * (float(longest["start"]) + float(longest["end"]))
                start_sec = max(0.0, mid - 2.0)
            else:
                start_sec = _find_peak_audio_window(y, sr, window_sec=4.0)

            dense_frames = sample_dense_video_window(
                video_path, start_sec=start_sec, duration_sec=4.0, target_fps=14.0
            )
            if len(dense_frames) >= 12:
                ls_lips, _, _ = _extract_lip_and_anchors(dense_frames)
                valid_count = sum(1 for v in ls_lips if v is not None)
                if valid_count / len(dense_frames) >= 0.60:
                    lipsync_trust, lipsync_corr = _compute_lipsync_trust(
                        dense_frames, ls_lips, wav_path=wav_path, y=y, sr=sr
                    )

    return LipSyncTemporalResult(
        lipsync_trust=lipsync_trust,
        temporal_trust=temporal_trust,
        lipsync_correlation=lipsync_corr,
        prob_variance=prob_var,
        landmark_jitter=jitter,
        faces_detected_frames=faces_detected,
        backend_used=backend_used,
    )
