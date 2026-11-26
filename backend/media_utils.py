"""FFmpeg audio extraction and OpenCV frame sampling utilities."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import mimetypes
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)

from backend.config import (
    AUDIO_SAMPLE_RATE,
    DEFAULT_MAX_FRAMES,
    THUMBNAIL_JPEG_QUALITY,
    THUMBNAIL_MAX_WIDTH,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".aac", ".ogg", ".m4a"}


@dataclass
class SampledFrame:
    index: int
    timestamp_sec: float
    image_rgb: np.ndarray


@dataclass
class VideoInfo:
    duration_sec: float
    fps: float
    total_frames: int
    width: int
    height: int


def detect_media_type(file_path: str | Path) -> str:
    suffix = Path(file_path).suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    if suffix in VIDEO_EXTENSIONS:
        return "video"
    if suffix in AUDIO_EXTENSIONS:
        return "audio"
    return "unknown"


def compute_file_sha256(file_path: str | Path) -> str:
    """Compute exact SHA-256 hex digest for forensic file fingerprinting."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_forensic_metadata(file_path: str | Path, media_type: str) -> dict:
    """Extract SHA-256, file size, MIME type, resolution, and codec metadata."""
    path = Path(file_path)
    mime_type, _ = mimetypes.guess_type(str(path))
    meta: dict = {
        "sha256": compute_file_sha256(path),
        "file_size_bytes": path.stat().st_size,
        "mime_type": mime_type or "application/octet-stream",
        "width": None,
        "height": None,
        "video_codec": None,
        "audio_codec": None,
        "bits_per_pixel": None,
    }

    if media_type == "image":
        try:
            from PIL import Image

            with Image.open(path) as img:
                meta["width"], meta["height"] = img.size
        except Exception:
            pass
        return meta

    ffprobe_bin = shutil.which("ffprobe")
    if ffprobe_bin:
        try:
            proc = subprocess.run(
                [
                    ffprobe_bin,
                    "-v",
                    "quiet",
                    "-print_format",
                    "json",
                    "-show_streams",
                    "-show_format",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout:
                probe = json.loads(proc.stdout)
                streams = probe.get("streams", [])
                fmt = probe.get("format", {})
                v_bitrate: Optional[float] = None
                v_fps: Optional[float] = None
                for s in streams:
                    if s.get("codec_type") == "video" and meta["video_codec"] is None:
                        meta["video_codec"] = s.get("codec_name")
                        meta["width"] = s.get("width")
                        meta["height"] = s.get("height")
                        if s.get("bit_rate"):
                            v_bitrate = float(s["bit_rate"])
                        rate_str = s.get("avg_frame_rate") or s.get("r_frame_rate") or ""
                        if "/" in str(rate_str):
                            num, den = str(rate_str).split("/", 1)
                            if float(den) > 0:
                                v_fps = float(num) / float(den)
                    elif s.get("codec_type") == "audio" and meta["audio_codec"] is None:
                        meta["audio_codec"] = s.get("codec_name")

                w, h = meta.get("width"), meta.get("height")
                dur = float(fmt["duration"]) if fmt.get("duration") else None
                if v_bitrate is None and fmt.get("bit_rate"):
                    v_bitrate = float(fmt["bit_rate"])
                if v_bitrate is None and dur and dur > 0:
                    v_bitrate = (meta["file_size_bytes"] * 8.0) / dur
                if w and h and v_fps and v_fps > 0 and v_bitrate and v_bitrate > 0:
                    meta["bits_per_pixel"] = round(v_bitrate / (float(w) * float(h) * v_fps), 4)
        except Exception:
            pass

    return meta


def load_image_frame(image_path: str | Path) -> SampledFrame:
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {path}")

    bgr = cv2.imread(str(path))
    if bgr is None:
        raise ValueError(f"OpenCV could not decode image: {path}")

    return SampledFrame(
        index=0,
        timestamp_sec=0.0,
        image_rgb=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB),
    )


def sample_video_frames(
    video_path: str | Path,
    max_frames: int = DEFAULT_MAX_FRAMES,
    target_fps: Optional[float] = None,
) -> tuple[list[SampledFrame], VideoInfo]:
    path = Path(video_path)
    if not path.is_file():
        raise FileNotFoundError(f"Video file not found: {path}")
    if max_frames <= 0:
        raise ValueError("max_frames must be positive")

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError(f"OpenCV could not open video: {path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        if fps <= 0.0 or np.isnan(fps):
            fps = 25.0

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        if total_frames > 0:
            duration_sec = total_frames / fps
            if target_fps is not None and target_fps > 0.0:
                desired_count = max(1, int(round(duration_sec * target_fps)))
                sample_count = min(max_frames, desired_count, total_frames)
            else:
                sample_count = min(max_frames, total_frames)

            indices = np.unique(np.linspace(0, total_frames - 1, num=sample_count, dtype=int))
            sampled: list[SampledFrame] = []
            for idx in indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
                ok, frame = cap.read()
                if not ok or frame is None:
                    continue
                sampled.append(
                    SampledFrame(
                        index=int(idx),
                        timestamp_sec=round(float(idx) / fps, 3),
                        image_rgb=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                    )
                )
        else:
            # Containers without frame-count metadata require a sequential pass.
            all_frames: list[tuple[int, np.ndarray]] = []
            idx = 0
            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                all_frames.append((idx, frame))
                idx += 1
            total_frames = len(all_frames)
            duration_sec = total_frames / fps if total_frames > 0 else 0.0
            sampled = []
            if total_frames > 0:
                sample_count = min(max_frames, total_frames)
                chosen = np.unique(np.linspace(0, total_frames - 1, num=sample_count, dtype=int))
                for pos in chosen:
                    orig_idx, frame = all_frames[int(pos)]
                    sampled.append(
                        SampledFrame(
                            index=orig_idx,
                            timestamp_sec=round(float(orig_idx) / fps, 3),
                            image_rgb=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                        )
                    )

        info = VideoInfo(
            duration_sec=round(duration_sec, 3),
            fps=round(fps, 3),
            total_frames=total_frames,
            width=width,
            height=height,
        )
        return sampled, info
    finally:
        cap.release()


def sample_dense_video_window(
    video_path: str | Path,
    start_sec: float,
    duration_sec: float = 4.0,
    target_fps: float = 10.0,
) -> list[SampledFrame]:
    """Sample frames densely at target_fps over a [start_sec, start_sec + duration_sec] window."""
    path = Path(video_path)
    if not path.is_file():
        return []

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return []

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        if fps <= 0.0 or np.isnan(fps):
            fps = 25.0

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        start_frame = max(0, int(round(start_sec * fps)))
        end_sec = start_sec + duration_sec
        end_frame = int(round(end_sec * fps))
        if total_frames > 0:
            end_frame = min(total_frames - 1, end_frame)

        if end_frame <= start_frame:
            return []

        num_samples = max(2, int(round(duration_sec * target_fps)))
        indices = np.unique(np.linspace(start_frame, end_frame, num=num_samples, dtype=int))

        sampled: list[SampledFrame] = []
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            sampled.append(
                SampledFrame(
                    index=int(idx),
                    timestamp_sec=round(float(idx) / fps, 3),
                    image_rgb=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                )
            )
        return sampled
    finally:
        cap.release()


def _resolve_ffmpeg_bin() -> Optional[str]:
    """Resolve FFmpeg via PATH first, then imageio_ffmpeg fallback."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        return ffmpeg_bin
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        print(f"[media_utils] Failed to locate ffmpeg binary: {exc}")
        return None


def has_audio_stream(media_path: str | Path) -> bool:
    path = Path(media_path)
    if not path.is_file():
        return False

    ffprobe_bin = shutil.which("ffprobe")
    if ffprobe_bin is None:
        return True

    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=index",
        "-of",
        "csv=p=0",
        str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=15)
        if proc.returncode != 0:
            if proc.stderr.strip():
                print(f"[media_utils] ffprobe stderr for {path.name}: {proc.stderr.strip()}")
            return True
        return bool(proc.stdout.strip())
    except subprocess.TimeoutExpired:
        return True


def extract_audio_wav(
    media_path: str | Path,
    output_wav_path: Optional[str | Path] = None,
    sample_rate: int = AUDIO_SAMPLE_RATE,
) -> Optional[Path]:
    """Extract 16kHz mono PCM WAV audio, returning None if the media has no audio stream."""
    path = Path(media_path)
    if not path.is_file():
        raise FileNotFoundError(f"Media file not found: {path}")

    ffmpeg_bin = _resolve_ffmpeg_bin()
    if ffmpeg_bin is None:
        logger.error("ffmpeg binary not found on PATH or via imageio_ffmpeg.")
        return None

    if not has_audio_stream(path):
        return None

    if output_wav_path is None:
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        out_path = Path(tmp.name)
    else:
        out_path = Path(output_wav_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg_bin,
        "-y",
        "-v",
        "error",
        "-i",
        str(path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    if proc.returncode != 0 or not out_path.is_file() or out_path.stat().st_size == 0:
        stderr_msg = proc.stderr.strip()
        if stderr_msg:
            print(f"[media_utils] ffmpeg stderr for {path.name}: {stderr_msg}")
            logger.warning("ffmpeg audio extraction failed for %s: %s", path.name, stderr_msg)
        if output_wav_path is None and out_path.exists():
            out_path.unlink(missing_ok=True)
        return None

    return out_path


def encode_frame_thumbnail_b64(
    image_rgb: np.ndarray,
    max_width: int = THUMBNAIL_MAX_WIDTH,
    quality: int = THUMBNAIL_JPEG_QUALITY,
) -> str:
    h, w = image_rgb.shape[:2]
    if w > max_width and w > 0:
        scale = max_width / float(w)
        new_size = (max_width, max(1, int(round(h * scale))))
        resized = cv2.resize(image_rgb, new_size, interpolation=cv2.INTER_AREA)
    else:
        resized = image_rgb

    bgr = cv2.cvtColor(resized, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise ValueError("Failed to encode frame thumbnail as JPEG")
    return base64.b64encode(buf.tobytes()).decode("ascii")
