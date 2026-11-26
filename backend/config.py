"""Central configuration for models, sampling limits, weights, and thresholds."""

VISUAL_MODEL_ID = "prithivMLmods/Deep-Fake-Detector-v2-Model"
VISUAL_ENSEMBLE_MODEL_ID = "yermandy/GenD_CLIP_L_14"

AUDIO_MODEL_ID = "Gustking/wav2vec2-large-xlsr-deepfake-audio-classification"
AUDIO_ENSEMBLE_MODEL_ID = "MelodyMachine/Deepfake-audio-detection-V2"
AUDIO_FALLBACK_MODEL_ID = "DavidCombei/wavLM-base-Deepfake_V2"

BASE_MODALITY_WEIGHTS = {
    "visual": 0.45,
    "audio": 0.25,
    "lipsync": 0.15,
    "temporal": 0.15,
}

# Frame sampling and thumbnail limits
DEFAULT_MAX_FRAMES = 24
VISUAL_BATCH_SIZE = 8
VISUAL_FLAG_THRESHOLD = 0.5
VISUAL_HIGH_RISK_THRESHOLD = 0.75
MAX_FLAGGED_FRAMES = 8
THUMBNAIL_MAX_WIDTH = 320
THUMBNAIL_JPEG_QUALITY = 75

# Audio extraction and chunking
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHUNK_SEC = 10.0
AUDIO_MAX_CHUNKS = 6
AUDIO_MIN_CHUNK_SEC = 0.25

# Forensic verdict thresholds (0-100 trust scale)
VERDICT_AUTHENTIC_THRESHOLD = 70.0
VERDICT_UNCERTAIN_THRESHOLD = 40.0
VISUAL_ALERT_THRESHOLD = 45.0
AUDIO_ALERT_THRESHOLD = 40.0
HIGH_RISK_FRAMES_ALERT_COUNT = 3
