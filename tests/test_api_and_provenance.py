"""Lightweight unit and API verification tests for ForensiQ."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from backend.main import _compute_forensic_score, app
from backend.schemas import (
    AnalysisResponse,
    ForensicResult,
    MediaMetadata,
    ModalityScores,
    ProvenanceResult,
)
from backend.services.provenance import _classify_manifest_result, verify_provenance
from backend.services.visual import compute_laplacian_sharpness, extract_native_multicrops


class TestBackendHealthAndSchemas(unittest.TestCase):
    def test_health_endpoint(self) -> None:
        client = TestClient(app)
        resp = client.get("/health")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ok")
        self.assertIn("visual", body["models_loaded"])
        self.assertIn("audio", body["models_loaded"])

    def test_provenance_status_serialization(self) -> None:
        statuses = (
            "VERIFIED",
            "UNTRUSTED_SIGNER",
            "TAMPERED",
            "NO_MANIFEST",
            "UNSUPPORTED",
            "ERROR",
        )
        for status in statuses:
            item = ProvenanceResult(status=status, summary=f"status={status}")
            self.assertIn(status, item.model_dump_json())

    def test_analysis_response_keeps_scores_separate(self) -> None:
        resp = AnalysisResponse(
            media=MediaMetadata(filename="clip.mp4", media_type="video", has_audio=False),
            provenance=ProvenanceResult(status="NO_MANIFEST", summary="No manifest"),
            forensic=ForensicResult(
                trust_score=82.5,
                verdict="LIKELY_AUTHENTIC",
                has_audio=False,
                modality_scores=ModalityScores(visual_trust=85.0, temporal_trust=75.0),
                weights_used={"visual": 0.75, "temporal": 0.25},
            ),
        )
        self.assertEqual(resp.provenance.status, "NO_MANIFEST")
        self.assertIsNone(resp.forensic.modality_scores.audio_trust)
        self.assertEqual(resp.forensic.trust_score, 82.5)


class TestForensicFusion(unittest.TestCase):
    def test_missing_audio_renormalizes_weights(self) -> None:
        scores = ModalityScores(
            visual_trust=80.0,
            audio_trust=None,
            lipsync_trust=None,
            temporal_trust=80.0,
        )
        trust, weights, verdict = _compute_forensic_score(scores)
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=3)
        self.assertEqual(weights, {"visual": 0.75, "temporal": 0.25})
        self.assertEqual(trust, 80.0)
        self.assertEqual(verdict, "LIKELY_AUTHENTIC")

    def test_single_modality_alerts_force_likely_fake(self) -> None:
        low_visual = ModalityScores(
            visual_trust=40.0, audio_trust=95.0, lipsync_trust=90.0, temporal_trust=92.0
        )
        _, _, verdict_vis = _compute_forensic_score(low_visual)
        self.assertEqual(verdict_vis, "LIKELY_FAKE")

        low_audio = ModalityScores(
            visual_trust=90.0, audio_trust=35.0, lipsync_trust=85.0, temporal_trust=88.0
        )
        _, _, verdict_aud = _compute_forensic_score(low_audio)
        self.assertEqual(verdict_aud, "LIKELY_FAKE")

        high_risk_frames = ModalityScores(visual_trust=75.0, audio_trust=90.0)
        _, _, verdict_frames = _compute_forensic_score(high_risk_frames, high_risk_frame_count=3)
        self.assertEqual(verdict_frames, "LIKELY_FAKE")

    def test_standalone_audio_borderline_maps_to_uncertain(self) -> None:
        borderline = ModalityScores(audio_trust=72.0)
        _, _, verdict_mid = _compute_forensic_score(borderline)
        self.assertEqual(verdict_mid, "UNCERTAIN")

        strong_real = ModalityScores(audio_trust=88.0)
        _, _, verdict_high = _compute_forensic_score(strong_real)
        self.assertEqual(verdict_high, "LIKELY_AUTHENTIC")


class TestVisualQualityHelpers(unittest.TestCase):
    def test_native_multicrops_and_sharpness(self) -> None:
        flat_img = np.zeros((768, 768, 3), dtype=np.uint8)
        self.assertEqual(compute_laplacian_sharpness(flat_img), 0.0)
        crops = extract_native_multicrops(flat_img, crop_size=384)
        self.assertEqual(len(crops), 3)
        self.assertEqual(crops[0].shape, (384, 384, 3))

        small_img = np.zeros((200, 200, 3), dtype=np.uint8)
        self.assertEqual(len(extract_native_multicrops(small_img, crop_size=384)), 1)


class TestProvenanceVerification(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = {
            "signature_info": {"issuer": "OpenAI OpCo, LLC", "time": "2026-11-26T10:00:00Z"},
            "claim_generator_info": [{"name": "OpenAI Media Service API"}],
            "assertions": [{"label": "c2pa.actions"}],
        }

    def test_classify_verified_untrusted_and_tampered(self) -> None:
        verified = _classify_manifest_result(self.manifest, "Valid", None)
        self.assertEqual(verified.status, "VERIFIED")
        self.assertTrue(verified.is_valid)

        untrusted = _classify_manifest_result(
            self.manifest,
            "Invalid",
            {
                "activeManifest": {
                    "failure": [
                        {
                            "code": "signingCredential.untrusted",
                            "explanation": "signing certificate untrusted",
                        }
                    ]
                }
            },
        )
        self.assertEqual(untrusted.status, "UNTRUSTED_SIGNER")
        self.assertFalse(untrusted.is_valid)
        self.assertEqual(untrusted.signer, "OpenAI OpCo, LLC")

        tampered = _classify_manifest_result(
            self.manifest,
            "Invalid",
            {
                "activeManifest": {
                    "failure": [
                        {"code": "assertion.hashedURI.mismatch", "explanation": "hash mismatch"}
                    ]
                }
            },
        )
        self.assertEqual(tampered.status, "TAMPERED")
        self.assertFalse(tampered.is_valid)

    def test_verify_provenance_no_manifest_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            jpg = tmp / "unsigned.jpg"
            cv2.imwrite(str(jpg), np.zeros((32, 32, 3), dtype=np.uint8))

            res_unsigned = verify_provenance(jpg)
            self.assertEqual(res_unsigned.status, "NO_MANIFEST")
            self.assertFalse(res_unsigned.has_manifest)

            res_missing = verify_provenance(tmp / "does_not_exist.jpg")
            self.assertEqual(res_missing.status, "ERROR")


if __name__ == "__main__":
    unittest.main()
