"""Central configuration for models, sampling limits, weights, and thresholds."""

import os

VISUAL_ENSEMBLE_MODEL_ID = "yermandy/GenD_CLIP_L_14"
SIGLIP_IMAGE_MODEL_ID = "prithivMLmods/deepfake-detector-model-v1"
OPENFAKE_SWIN_MODEL_ID = "bendavidsteel/openfake-swinv2-base"
SMAUG_IMAGE_MODEL_ID = "abacusai/Smaug-AI-Image-Detector"
ENABLE_SMAUG_DETECTOR = (
    os.environ.get("ENABLE_SMAUG_DETECTOR", "false").strip().lower() in ("1", "true", "yes")
)

AUDIO_MODEL_ID = "ThakiCloud/Thaki-VoiceSpoof-W2V2-Large"
AUDIO_FALLBACK_MODEL_ID = "Gustking/wav2vec2-large-xlsr-deepfake-audio-classification"
AUDIO_ENSEMBLE_MODEL_ID = "MelodyMachine/Deepfake-audio-detection-V2"

BASE_MODALITY_WEIGHTS = {
    "visual": 0.45,
    "audio": 0.25,
    "lipsync": 0.15,
    "temporal": 0.15,
}

# Frame sampling, quality gates, and thumbnail limits
DEFAULT_MAX_FRAMES = 24
VISUAL_BATCH_SIZE = 8
VISUAL_FLAG_THRESHOLD = 0.70
VISUAL_HIGH_RISK_THRESHOLD = 0.75
MAX_FLAGGED_FRAMES = 8
THUMBNAIL_MAX_WIDTH = 320
THUMBNAIL_JPEG_QUALITY = 75
MIN_FACE_AREA_RATIO = 0.04
VIDEO_MIN_FACE_AREA_RATIO = 0.015
LOW_SHARPNESS_THRESHOLD = 35.0
LOW_LUMA_THRESHOLD = 60.0
MIN_IMAGE_DIMENSION = 256

# Audio extraction and overlapping speech chunking
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHUNK_SEC = 4.0
AUDIO_CHUNK_OVERLAP_SEC = 1.0
AUDIO_MAX_CHUNKS = 8
AUDIO_MIN_CHUNK_SEC = 0.25

# Forensic verdict thresholds (0-100 trust scale)
VERDICT_AUTHENTIC_THRESHOLD = 68.0
VERDICT_UNCERTAIN_THRESHOLD = 35.0
STANDALONE_AUDIO_AUTHENTIC_THRESHOLD = 80.0
STANDALONE_AUDIO_UNCERTAIN_THRESHOLD = 50.0
VISUAL_ALERT_THRESHOLD = 35.0
AUDIO_ALERT_THRESHOLD = 35.0
HIGH_RISK_FRAMES_ALERT_COUNT = 3
