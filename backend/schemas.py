"""Pydantic v2 response and domain schemas."""

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

ProvenanceStatus = Literal[
    "VERIFIED",
    "UNTRUSTED_SIGNER",
    "TAMPERED",
    "NO_MANIFEST",
    "UNSUPPORTED",
    "ERROR",
]
ForensicVerdict = Literal["LIKELY_AUTHENTIC", "UNCERTAIN", "LIKELY_MANIPULATED", "LIKELY_FAKE"]
MediaType = Literal["video", "image", "audio", "unknown"]


class ProvenanceResult(BaseModel):
    status: ProvenanceStatus
    has_manifest: bool = False
    is_valid: bool = False
    validation_state: Optional[str] = None
    signer: Optional[str] = None
    claim_generator: Optional[str] = None
    signing_time: Optional[str] = None
    assertions: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    ingredients: list[str] = Field(default_factory=list)
    ai_generated_assertion: Optional[str] = None
    validation_errors: list[str] = Field(default_factory=list)
    summary: str


class FlaggedFrame(BaseModel):
    frame_index: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    fake_probability: float = Field(ge=0.0, le=1.0)
    reason: str = ""
    thumbnail_b64: Optional[str] = None


class ModalityScores(BaseModel):
    visual_trust: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    audio_trust: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    lipsync_trust: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    temporal_trust: Optional[float] = Field(default=None, ge=0.0, le=100.0)


class ForensicResult(BaseModel):
    trust_score: float = Field(ge=0.0, le=100.0)
    verdict: ForensicVerdict
    has_audio: bool
    signal_reliability: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    quality_warnings: list[str] = Field(default_factory=list)
    modality_scores: ModalityScores
    weights_used: dict[str, float] = Field(default_factory=dict)
    model_breakdown: dict[str, Any] = Field(default_factory=dict)
    flagged_frames: list[FlaggedFrame] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class MediaMetadata(BaseModel):
    filename: str
    media_type: MediaType
    sha256: Optional[str] = None
    file_size_bytes: Optional[int] = Field(default=None, ge=0)
    mime_type: Optional[str] = None
    width: Optional[int] = Field(default=None, ge=0)
    height: Optional[int] = Field(default=None, ge=0)
    video_codec: Optional[str] = None
    audio_codec: Optional[str] = None
    duration_sec: Optional[float] = Field(default=None, ge=0.0)
    fps: Optional[float] = Field(default=None, ge=0.0)
    frame_count_sampled: int = Field(default=0, ge=0)
    has_audio: bool = False


class AnalysisResponse(BaseModel):
    media: MediaMetadata
    provenance: ProvenanceResult
    forensic: ForensicResult


class HealthResponse(BaseModel):
    status: str = "ok"
    models_loaded: dict[str, bool] = Field(default_factory=dict)
