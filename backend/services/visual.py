"""Visual deepfake detection service: OpenFake SwinV2, SigLIP2, GenD CLIP, and optional Smaug."""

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
    ENABLE_SMAUG_DETECTOR,
    LOW_SHARPNESS_THRESHOLD,
    MAX_FLAGGED_FRAMES,
    MIN_FACE_AREA_RATIO,
    MIN_IMAGE_DIMENSION,
    OPENFAKE_SWIN_MODEL_ID,
    SIGLIP_IMAGE_MODEL_ID,
    SMAUG_IMAGE_MODEL_ID,
    VISUAL_BATCH_SIZE,
    VISUAL_ENSEMBLE_MODEL_ID,
    VISUAL_FLAG_THRESHOLD,
    VISUAL_HIGH_RISK_THRESHOLD,
)
from backend.media_utils import SampledFrame, encode_frame_thumbnail_b64
from backend.schemas import FlaggedFrame

_GEND_REPO = Path(__file__).resolve().parents[1] / "vendor" / "GenD"
if str(_GEND_REPO) not in sys.path:
    sys.path.insert(0, str(_GEND_REPO))

_gend_model: Optional[object] = None
_siglip_proc: Optional[AutoImageProcessor] = None
_siglip_model: Optional[AutoModelForImageClassification] = None
_openfake_proc: Optional[AutoImageProcessor] = None
_openfake_model: Optional[AutoModelForImageClassification] = None
_smaug_proc: Optional[AutoImageProcessor] = None
_smaug_model: Optional[AutoModelForImageClassification] = None
_smaug_attempted: bool = False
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
    face_ratio: Optional[float] = None
    sharpness_variance: Optional[float] = None
    quality_warning: Optional[str] = None


def is_visual_model_loaded() -> bool:
    return (_gend_model is not None) or (_siglip_model is not None) or (_openfake_model is not None)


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

        cfg = GenD.config_class.from_pretrained(VISUAL_ENSEMBLE_MODEL_ID)
        model = GenD(cfg)
        weights_path = hf_hub_download(VISUAL_ENSEMBLE_MODEL_ID, "model.safetensors")
        model.load_state_dict(load_file(weights_path), strict=True)
        _gend_model = model.to(device)
        _gend_model.eval()
        print(f"[visual] {VISUAL_ENSEMBLE_MODEL_ID} loaded on {device}", flush=True)
    return _gend_model, device


def _get_image_models():
    """Load SigLIP2 (close-up face specialist), OpenFake SwinV2 (compression-robust), and optional Smaug."""
    global _siglip_proc, _siglip_model, _openfake_proc, _openfake_model
    global _smaug_proc, _smaug_model, _smaug_attempted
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

    if _openfake_model is None:
        try:
            _openfake_proc = AutoImageProcessor.from_pretrained(OPENFAKE_SWIN_MODEL_ID)
            _openfake_model = AutoModelForImageClassification.from_pretrained(
                OPENFAKE_SWIN_MODEL_ID
            ).to(device)
            _openfake_model.eval()
            print(
                f"[visual] Loaded {OPENFAKE_SWIN_MODEL_ID} id2label={_openfake_model.config.id2label}",
                flush=True,
            )
        except Exception as exc:
            print(f"[visual] OpenFake SwinV2 failed to load: {exc}", flush=True)
            _openfake_model = None

    if ENABLE_SMAUG_DETECTOR and not _smaug_attempted:
        _smaug_attempted = True
        try:
            _smaug_proc = AutoImageProcessor.from_pretrained(SMAUG_IMAGE_MODEL_ID)
            _smaug_model = AutoModelForImageClassification.from_pretrained(
                SMAUG_IMAGE_MODEL_ID
            ).to(device)
            _smaug_model.eval()
            print(
                f"[visual] Loaded {SMAUG_IMAGE_MODEL_ID} id2label={_smaug_model.config.id2label}",
                flush=True,
            )
        except Exception as exc:
            print(f"[visual] Optional Smaug detector failed to load: {exc}", flush=True)
            _smaug_model = None

    return (
        _siglip_proc,
        _siglip_model,
        _openfake_proc,
        _openfake_model,
        _smaug_proc,
        _smaug_model,
        device,
    )


def _get_face_cascade() -> cv2.CascadeClassifier:
    global _face_cascade
    if _face_cascade is None:
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_alt2.xml"
        if not cascade_path.is_file():
            cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(str(cascade_path))
    return _face_cascade


def compute_laplacian_sharpness(image_rgb: np.ndarray) -> float:
    """Compute Laplacian variance as a sharpness/blurriness indicator."""
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def extract_native_multicrops(image_rgb: np.ndarray, crop_size: int = 384) -> list[np.ndarray]:
    """Extract native-resolution center + quadrant crops without downscaling away sensor traces."""
    h, w = image_rgb.shape[:2]
    if min(h, w) < crop_size:
        return [image_rgb]

    cy, cx = h // 2, w // 2
    half = crop_size // 2
    crops = [image_rgb[cy - half : cy + half, cx - half : cx + half]]

    if h >= crop_size * 1.4 or w >= crop_size * 1.4:
        crops.append(image_rgb[0:crop_size, 0:crop_size])
        crops.append(image_rgb[h - crop_size : h, w - crop_size : w])
    return crops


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


def _detect_face_box_and_crop(
    image_rgb: np.ndarray, scale: float = 1.3
) -> tuple[Optional[np.ndarray], float]:
    """Detect the largest face and return (1.3x square crop, face_area / image_area)."""
    h, w = image_rgb.shape[:2]
    image_area = float(max(1, h * w))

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
                    fw = max(1, int(round(box.width * w)))
                    fh = max(1, int(round(box.height * h)))
                    face_ratio = float((fw * fh) / image_area)
                    crop = _square_crop(
                        image_rgb,
                        int(round(box.xmin * w)),
                        int(round(box.ymin * h)),
                        fw,
                        fh,
                        scale=scale,
                    )
                    return crop, face_ratio
        return None, 0.0

    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    faces = _get_face_cascade().detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40)
    )
    if len(faces) == 0:
        return None, 0.0
    x, y, fw, fh = max(faces, key=lambda b: int(b[2]) * int(b[3]))
    face_ratio = float((int(fw) * int(fh)) / image_area)
    return _square_crop(image_rgb, int(x), int(y), int(fw), int(fh), scale=scale), face_ratio


def _detect_face_crop(image_rgb: np.ndarray, scale: float = 1.3) -> Optional[np.ndarray]:
    crop, _ = _detect_face_box_and_crop(image_rgb, scale=scale)
    return crop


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
    use_flip_tta: bool = False,
) -> float:
    id2label = getattr(model.config, "id2label", {0: "Fake", 1: "Real"})
    images = [pil_img, pil_img.transpose(Image.FLIP_LEFT_RIGHT)] if use_flip_tta else [pil_img]
    inputs = proc(images=images, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).cpu().numpy()
    fake_probs = [_extract_fake_prob(row, id2label) for row in probs]
    return float(np.mean(fake_probs))


def _infer_multicrops(
    crops: list[np.ndarray],
    proc: AutoImageProcessor,
    model: AutoModelForImageClassification,
    device: torch.device,
    use_flip_tta: bool = True,
) -> float:
    scores = []
    for idx, crop in enumerate(crops):
        pil_crop = Image.fromarray(crop).convert("RGB")
        scores.append(
            _infer_classifier(
                pil_crop, proc, model, device, use_flip_tta=(use_flip_tta and idx == 0)
            )
        )
    return float(np.mean(scores))


def _analyze_single_image(frame: SampledFrame, flag_threshold: float) -> VisualAnalysisResult:
    """Quality-aware, face-area-gated image forensics using OpenFake SwinV2 + SigLIP2."""
    (
        siglip_proc,
        siglip_model,
        openfake_proc,
        openfake_model,
        smaug_proc,
        smaug_model,
        device,
    ) = _get_image_models()

    h, w = frame.image_rgb.shape[:2]
    sharpness = compute_laplacian_sharpness(frame.image_rgb)
    face_crop, face_ratio = _detect_face_box_and_crop(frame.image_rgb, scale=1.3)
    native_crops = extract_native_multicrops(frame.image_rgb, crop_size=384)
    is_low_quality = sharpness < LOW_SHARPNESS_THRESHOLD or min(h, w) < MIN_IMAGE_DIMENSION

    quality_warning: Optional[str] = None
    if is_low_quality:
        quality_warning = (
            f"Low input sharpness ({sharpness:.1f}) or small resolution ({w}x{h}); "
            "extreme single-model outliers are dampened toward UNCERTAIN."
        )

    p_openfake: Optional[float] = None
    p_siglip: Optional[float] = None
    p_smaug: Optional[float] = None

    with torch.no_grad():
        if openfake_model is not None and openfake_proc is not None:
            p_openfake = _infer_multicrops(
                native_crops, openfake_proc, openfake_model, device, use_flip_tta=True
            )

        if face_crop is not None and face_ratio >= MIN_FACE_AREA_RATIO:
            pil_face = Image.fromarray(face_crop).convert("RGB")
            p_siglip = _infer_classifier(
                pil_face, siglip_proc, siglip_model, device, use_flip_tta=True
            )
        elif p_openfake is None:
            # Fallback to SigLIP2 on native center crop only if OpenFake failed to load
            pil_center = Image.fromarray(native_crops[0]).convert("RGB")
            p_siglip = _infer_classifier(
                pil_center, siglip_proc, siglip_model, device, use_flip_tta=True
            )

        if smaug_model is not None and smaug_proc is not None:
            pil_center = Image.fromarray(native_crops[0]).convert("RGB")
            p_smaug = _infer_classifier(
                pil_center, smaug_proc, smaug_model, device, use_flip_tta=False
            )

    if p_openfake is not None and p_siglip is not None:
        fake_prob = 0.70 * max(p_openfake, p_siglip) + 0.30 * min(p_openfake, p_siglip)
    elif p_openfake is not None:
        fake_prob = p_openfake
    else:
        fake_prob = float(p_siglip if p_siglip is not None else 0.5)

    if p_smaug is not None:
        fake_prob = 0.75 * fake_prob + 0.25 * p_smaug

    if is_low_quality:
        # Dampen extreme outliers toward UNCERTAIN (~0.45) on blurry/tiny uploads
        fake_prob = 0.55 * fake_prob + 0.45 * 0.45

    print(
        f"[visual] Image mode openfake={p_openfake if p_openfake is not None else -1:.3f} "
        f"siglip={p_siglip if p_siglip is not None else -1:.3f} "
        f"smaug={p_smaug if p_smaug is not None else -1:.3f} "
        f"face_ratio={face_ratio:.4f} sharpness={sharpness:.1f} "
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
        faces_detected_count=1 if face_crop is not None else 0,
        high_risk_frame_count=1 if fake_prob > VISUAL_HIGH_RISK_THRESHOLD else 0,
        face_ratio=round(face_ratio, 4),
        sharpness_variance=round(sharpness, 2),
        quality_warning=quality_warning,
    )


def analyze_visual_frames(
    frames: list[SampledFrame],
    flag_threshold: float = VISUAL_FLAG_THRESHOLD,
    batch_size: int = VISUAL_BATCH_SIZE,
    max_flagged: int = MAX_FLAGGED_FRAMES,
) -> VisualAnalysisResult:
    if not frames:
        raise ValueError("No frames provided for visual analysis")

    if len(frames) == 1:
        return _analyze_single_image(frames[0], flag_threshold)

    # Videos -> GenD_CLIP_L_14 (face crops) + OpenFake SwinV2 (native center crops)
    model, device = get_visual_model()
    siglip_proc, siglip_model, openfake_proc, openfake_model, _, _, _ = _get_image_models()

    face_pairs: list[tuple[SampledFrame, np.ndarray, float]] = []
    for frame in frames:
        crop, ratio = _detect_face_box_and_crop(frame.image_rgb, scale=1.3)
        if crop is not None:
            face_pairs.append((frame, crop, ratio))

    faces_detected_count = len(face_pairs)
    if not face_pairs:
        face_pairs = [(f, f.image_rgb, 0.0) for f in frames]

    frame_fake_probs: list[float] = []
    frame_sharpness: list[float] = []
    gend_scores: list[float] = []
    openfake_scores: list[float] = []

    with torch.no_grad():
        for start in range(0, len(face_pairs), batch_size):
            batch = face_pairs[start : start + batch_size]
            pil_crops = [Image.fromarray(crop).convert("RGB") for _, crop, _ in batch]
            tensors = torch.stack(
                [_preprocess_pil_gend(model, img) for img in pil_crops]
            ).to(device)
            out = model(tensors)
            logits = out.logits if hasattr(out, "logits") else out
            gend_probs = torch.softmax(logits, dim=-1).cpu().numpy()

            for (frame, _, _), row in zip(batch, gend_probs):
                p_gend = float(np.clip(row[1], 0.0, 1.0))
                gend_scores.append(p_gend)
                sharp = compute_laplacian_sharpness(frame.image_rgb)
                frame_sharpness.append(sharp)

                center_crop = extract_native_multicrops(frame.image_rgb, crop_size=384)[0]
                pil_center = Image.fromarray(center_crop).convert("RGB")
                if openfake_model is not None and openfake_proc is not None:
                    p_aux = _infer_classifier(pil_center, openfake_proc, openfake_model, device)
                else:
                    p_aux = _infer_classifier(pil_center, siglip_proc, siglip_model, device)
                openfake_scores.append(p_aux)
                frame_fake_probs.append(0.55 * p_gend + 0.45 * p_aux)

    median_sharpness = float(np.median(frame_sharpness)) if frame_sharpness else 0.0
    mean_face_ratio = float(np.mean([r for _, _, r in face_pairs])) if face_pairs else 0.0
    h0, w0 = frames[0].image_rgb.shape[:2]
    quality_warning: Optional[str] = None
    if median_sharpness < LOW_SHARPNESS_THRESHOLD or min(h0, w0) < MIN_IMAGE_DIMENSION:
        quality_warning = (
            f"Low video sharpness (median={median_sharpness:.1f}) or resolution ({w0}x{h0}); "
            "blurry frames are down-weighted."
        )

    print(
        f"[visual] Video mode (GenD+OpenFake) faces={faces_detected_count}/{len(frames)} "
        f"gend_mean={float(np.mean(gend_scores)):.3f} openfake_mean={float(np.mean(openfake_scores)):.3f} "
        f"sharpness_med={median_sharpness:.1f} face_ratio_mean={mean_face_ratio:.4f}",
        flush=True,
    )

    flagged: list[FlaggedFrame] = []
    for (frame, _, _), fake_prob in zip(face_pairs, frame_fake_probs):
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
    sharp_weights = np.clip(np.asarray(frame_sharpness, dtype=np.float64), 10.0, 300.0)
    weighted_mean = float(np.average(probs_arr, weights=sharp_weights))

    agg_fake = (
        0.20 * weighted_mean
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
        face_ratio=round(mean_face_ratio, 4),
        sharpness_variance=round(median_sharpness, 2),
        quality_warning=quality_warning,
    )
