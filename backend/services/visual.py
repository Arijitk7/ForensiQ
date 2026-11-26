"""Visual deepfake detection service: GenD + SigLIP2 for videos, SigLIP2 + Swin for images."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

from backend.config import (
    MAX_FLAGGED_FRAMES,
    VISUAL_BATCH_SIZE,
    VISUAL_FLAG_THRESHOLD,
    VISUAL_HIGH_RISK_THRESHOLD,
)
from backend.media_utils import SampledFrame, encode_frame_thumbnail_b64
from backend.schemas import FlaggedFrame

_GEND_REPO = Path(__file__).resolve().parents[1] / "vendor" / "GenD"
if str(_GEND_REPO) not in sys.path:
    sys.path.insert(0, str(_GEND_REPO))

SIGLIP_IMAGE_MODEL_ID = "prithivMLmods/deepfake-detector-model-v1"
SWIN_IMAGE_MODEL_ID = "umm-maybe/AI-image-detector"

_gend_model: Optional[object] = None
_siglip_proc: Optional[AutoImageProcessor] = None
_siglip_model: Optional[AutoModelForImageClassification] = None
_swin_proc: Optional[AutoImageProcessor] = None
_swin_model: Optional[AutoModelForImageClassification] = None
_device: Optional[torch.device] = None
_face_cascade: Optional[cv2.CascadeClassifier] = None


@dataclass
class VisualAnalysisResult:
    visual_trust: float
    frame_fake_probs: list[float]
    flagged_frames: list[FlaggedFrame]
    mean_fake_prob: float
    max_fake_prob: float
    frames_analyzed: int
    faces_detected_count: int
    high_risk_frame_count: int


def is_visual_model_loaded() -> bool:
    return (_gend_model is not None) or (_siglip_model is not None)


def _get_device() -> torch.device:
    global _device
    if _device is None:
        _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return _device


def get_visual_model():
    """Load GenD_CLIP_L_14 for video face-swap detection."""
    global _gend_model
    device = _get_device()
    if _gend_model is None:
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file
        from src.hf.modeling_gend import GenD

        cfg = GenD.config_class.from_pretrained("yermandy/GenD_CLIP_L_14")
        model = GenD(cfg)
        weights_path = hf_hub_download("yermandy/GenD_CLIP_L_14", "model.safetensors")
        model.load_state_dict(load_file(weights_path), strict=True)
        _gend_model = model.to(device)
        _gend_model.eval()
        print(f"[visual] GenD_CLIP_L_14 loaded on {device}", flush=True)
    return _gend_model, device


def _get_image_models():
    """Load SigLIP2 (diffusion/real calibration) + Swin (StyleGAN/Midjourney/diffusion)."""
    global _siglip_proc, _siglip_model, _swin_proc, _swin_model
    device = _get_device()

    if _siglip_model is None:
        _siglip_proc = AutoImageProcessor.from_pretrained(SIGLIP_IMAGE_MODEL_ID)
        _siglip_model = AutoModelForImageClassification.from_pretrained(
            SIGLIP_IMAGE_MODEL_ID
        ).to(device)
        _siglip_model.eval()
        print(
            f"[visual] Loaded {SIGLIP_IMAGE_MODEL_ID} id2label={_siglip_model.config.id2label}",
            flush=True,
        )

    if _swin_model is None:
        try:
            _swin_proc = AutoImageProcessor.from_pretrained(SWIN_IMAGE_MODEL_ID)
            _swin_model = AutoModelForImageClassification.from_pretrained(
                SWIN_IMAGE_MODEL_ID
            ).to(device)
            _swin_model.eval()
            print(
                f"[visual] Loaded {SWIN_IMAGE_MODEL_ID} id2label={_swin_model.config.id2label}",
                flush=True,
            )
        except Exception as exc:
            print(f"[visual] Optional Swin model failed to load: {exc}", flush=True)
            _swin_model = None

    return _siglip_proc, _siglip_model, _swin_proc, _swin_model, device


def _get_face_cascade() -> cv2.CascadeClassifier:
    global _face_cascade
    if _face_cascade is None:
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_alt2.xml"
        if not cascade_path.is_file():
            cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(str(cascade_path))
    return _face_cascade


def _square_crop(
    image_rgb: np.ndarray, x: int, y: int, fw: int, fh: int, scale: float = 1.3
) -> Optional[np.ndarray]:
    """Return a centered square crop enlarged by `scale`."""
    h, w = image_rgb.shape[:2]
    cx, cy = x + fw / 2.0, y + fh / 2.0
    side = max(fw, fh) * scale
    half = side / 2.0
    x1 = max(0, int(round(cx - half)))
    y1 = max(0, int(round(cy - half)))
    x2 = min(w, int(round(cx + half)))
    y2 = min(h, int(round(cy + half)))
    if x2 <= x1 or y2 <= y1:
        return None
    return image_rgb[y1:y2, x1:x2]


def _detect_face_crop(image_rgb: np.ndarray, scale: float = 1.3) -> Optional[np.ndarray]:
    """Detect the largest face (close-range first, then full-range) and return a 1.3x square crop."""
    h, w = image_rgb.shape[:2]

    if hasattr(mp, "solutions") and hasattr(mp.solutions, "face_detection"):
        for model_sel in (0, 1):
            with mp.solutions.face_detection.FaceDetection(
                model_selection=model_sel, min_detection_confidence=0.45
            ) as detector:
                res = detector.process(image_rgb)
                if res.detections:
                    best = max(
                        res.detections,
                        key=lambda d: d.location_data.relative_bounding_box.width
                        * d.location_data.relative_bounding_box.height,
                    )
                    box = best.location_data.relative_bounding_box
                    return _square_crop(
                        image_rgb,
                        int(round(box.xmin * w)),
                        int(round(box.ymin * h)),
                        int(round(box.width * w)),
                        int(round(box.height * h)),
                        scale=scale,
                    )
        return None

    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    faces = _get_face_cascade().detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40)
    )
    if len(faces) == 0:
        return None
    x, y, fw, fh = max(faces, key=lambda b: int(b[2]) * int(b[3]))
    return _square_crop(image_rgb, int(x), int(y), int(fw), int(fh), scale=scale)


def _preprocess_pil_gend(model: object, img: Image.Image) -> torch.Tensor:
    tensor = model.feature_extractor.preprocess(img)
    if tensor.ndim == 4:
        tensor = tensor.squeeze(0)
    return tensor


def _extract_fake_prob(probs: np.ndarray, id2label: dict[int, str]) -> float:
    for idx, label in id2label.items():
        low = str(label).lower()
        if any(k in low for k in ("fake", "deepfake", "synthetic", "artificial", "ai", "spoof")):
            return float(np.clip(probs[int(idx)], 0.0, 1.0))
    for idx, label in id2label.items():
        low = str(label).lower()
        if any(k in low for k in ("real", "authentic", "human", "original")):
            return float(np.clip(1.0 - probs[int(idx)], 0.0, 1.0))
    return float(np.clip(probs[0], 0.0, 1.0))


def _infer_classifier(
    pil_img: Image.Image,
    proc: AutoImageProcessor,
    model: AutoModelForImageClassification,
    device: torch.device,
) -> float:
    id2label = getattr(model.config, "id2label", {0: "Fake", 1: "Real"})
    inputs = proc(images=[pil_img], return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).cpu().numpy()[0]
    return _extract_fake_prob(probs, id2label)


def _analyze_single_image(frame: SampledFrame, flag_threshold: float) -> VisualAnalysisResult:
    """Ensemble SigLIP2 + Swin for AI-generated vs. real photo detection."""
    siglip_proc, siglip_model, swin_proc, swin_model, device = _get_image_models()
    pil_img = Image.fromarray(frame.image_rgb).convert("RGB")

    with torch.no_grad():
        p_siglip = _infer_classifier(pil_img, siglip_proc, siglip_model, device)
        if swin_model is not None and swin_proc is not None:
            p_swin = _infer_classifier(pil_img, swin_proc, swin_model, device)
            fake_prob = 0.40 * (0.5 * (p_siglip + p_swin)) + 0.60 * max(p_siglip, p_swin)
        else:
            p_swin = -1.0
            fake_prob = p_siglip

    print(
        f"[visual] Image mode siglip_fake={p_siglip:.3f} swin_fake={p_swin:.3f} "
        f"combined_fake={fake_prob:.3f} trust={(1.0 - fake_prob) * 100:.1f}",
        flush=True,
    )

    flagged: list[FlaggedFrame] = []
    if fake_prob >= flag_threshold:
        flagged.append(
            FlaggedFrame(
                frame_index=frame.index,
                timestamp_sec=frame.timestamp_sec,
                fake_probability=round(fake_prob, 4),
                reason=f"Synthetic-image ensemble probability {fake_prob:.1%} >= {flag_threshold:.0%}",
                thumbnail_b64=encode_frame_thumbnail_b64(frame.image_rgb),
            )
        )

    visual_trust = float(np.clip((1.0 - fake_prob) * 100.0, 0.0, 100.0))
    return VisualAnalysisResult(
        visual_trust=round(visual_trust, 2),
        frame_fake_probs=[round(fake_prob, 4)],
        flagged_frames=flagged,
        mean_fake_prob=round(fake_prob, 4),
        max_fake_prob=round(fake_prob, 4),
        frames_analyzed=1,
        faces_detected_count=1 if _detect_face_crop(frame.image_rgb) is not None else 0,
        high_risk_frame_count=1 if fake_prob > VISUAL_HIGH_RISK_THRESHOLD else 0,
    )


def analyze_visual_frames(
    frames: list[SampledFrame],
    flag_threshold: float = VISUAL_FLAG_THRESHOLD,
    batch_size: int = VISUAL_BATCH_SIZE,
    max_flagged: int = MAX_FLAGGED_FRAMES,
) -> VisualAnalysisResult:
    if not frames:
        raise ValueError("No frames provided for visual analysis")

    # Single images -> SigLIP2 + Swin
    if len(frames) == 1:
        return _analyze_single_image(frames[0], flag_threshold)

    # Videos -> 60% GenD (face-swap specialist) + 40% SigLIP2 (compression-robust stabilizer)
    model, device = get_visual_model()
    siglip_proc, siglip_model, _, _, _ = _get_image_models()

    face_pairs: list[tuple[SampledFrame, np.ndarray]] = []
    for frame in frames:
        crop = _detect_face_crop(frame.image_rgb, scale=1.3)
        if crop is not None:
            face_pairs.append((frame, crop))

    faces_detected_count = len(face_pairs)
    if not face_pairs:
        face_pairs = [(f, f.image_rgb) for f in frames]

    frame_fake_probs: list[float] = []
    with torch.no_grad():
        for start in range(0, len(face_pairs), batch_size):
            batch = face_pairs[start : start + batch_size]
            pil_crops = [Image.fromarray(crop).convert("RGB") for _, crop in batch]
            tensors = torch.stack(
                [_preprocess_pil_gend(model, img) for img in pil_crops]
            ).to(device)
            out = model(tensors)
            logits = out.logits if hasattr(out, "logits") else out
            gend_probs = torch.softmax(logits, dim=-1).cpu().numpy()

            for (frame, _), row in zip(batch, gend_probs):
                p_gend = float(np.clip(row[1], 0.0, 1.0))
                p_siglip = _infer_classifier(
                    Image.fromarray(frame.image_rgb).convert("RGB"),
                    siglip_proc,
                    siglip_model,
                    device,
                )
                frame_fake_probs.append(0.60 * p_gend + 0.40 * p_siglip)

    print(
        f"[visual] Video mode (GenD+SigLIP2) faces={faces_detected_count}/{len(frames)} "
        f"mean_fake={float(np.mean(frame_fake_probs)):.3f} "
        f"max_fake={float(np.max(frame_fake_probs)):.3f}",
        flush=True,
    )

    flagged: list[FlaggedFrame] = []
    for (frame, _), fake_prob in zip(face_pairs, frame_fake_probs):
        if fake_prob >= flag_threshold:
            flagged.append(
                FlaggedFrame(
                    frame_index=frame.index,
                    timestamp_sec=frame.timestamp_sec,
                    fake_probability=round(fake_prob, 4),
                    reason=f"Visual manipulation probability {fake_prob:.1%} >= {flag_threshold:.0%}",
                    thumbnail_b64=encode_frame_thumbnail_b64(frame.image_rgb),
                )
            )

    flagged.sort(key=lambda x: x.fake_probability, reverse=True)
    flagged = flagged[:max_flagged]

    probs_arr = np.asarray(frame_fake_probs, dtype=np.float64)
    agg_fake = (
        0.20 * float(np.mean(probs_arr))
        + 0.25 * float(np.median(probs_arr))
        + 0.30 * float(np.percentile(probs_arr, 75))
        + 0.25 * float(np.percentile(probs_arr, 90))
    )

    visual_trust = float(np.clip((1.0 - agg_fake) * 100.0, 0.0, 100.0))
    high_risk_count = sum(1 for p in frame_fake_probs if p > VISUAL_HIGH_RISK_THRESHOLD)

    return VisualAnalysisResult(
        visual_trust=round(visual_trust, 2),
        frame_fake_probs=[round(p, 4) for p in frame_fake_probs],
        flagged_frames=flagged,
        mean_fake_prob=round(agg_fake, 4),
        max_fake_prob=round(float(np.max(probs_arr)), 4),
        frames_analyzed=len(face_pairs),
        faces_detected_count=faces_detected_count,
        high_risk_frame_count=high_risk_count,
    )