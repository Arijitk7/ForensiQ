"""Deterministic C2PA cryptographic provenance verification."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Optional

import c2pa

from backend.schemas import ProvenanceResult

logger = logging.getLogger(__name__)

DEFAULT_TRUST_ANCHORS_PATH = Path(__file__).resolve().parent.parent / "c2pa_trust_anchors.pem"


def _build_c2pa_context() -> Optional[c2pa.Context]:
    """Load optional C2PA trust anchors PEM if present.

    To enable trusted-chain verification for issuers like OpenAI or Adobe, place a
    PEM bundle at backend/c2pa_trust_anchors.pem or set C2PA_TRUST_ANCHORS_PATH.
    """
    env_path = os.environ.get("C2PA_TRUST_ANCHORS_PATH")
    anchor_path = Path(env_path) if env_path else DEFAULT_TRUST_ANCHORS_PATH
    if not anchor_path.is_file():
        return None

    try:
        pem_text = anchor_path.read_text(encoding="utf-8").strip()
        if not pem_text:
            return None
        settings = c2pa.Settings()
        settings.update({"verify": {"verify_trust": True}, "trust": {"user_anchors": pem_text}})
        return c2pa.Context(settings=settings)
    except Exception as exc:
        logger.warning("Failed to load C2PA trust anchors from %s: %s", anchor_path, exc)
        return None


def _extract_validation_failures(
    validation_results: dict[str, Any] | None,
) -> list[tuple[str, str]]:
    """Return (code, formatted_message) pairs from C2PA validation_results."""
    if not validation_results:
        return []

    failures: list[tuple[str, str]] = []
    active = validation_results.get("activeManifest") or {}
    for item in active.get("failure", []) or []:
        code = str(item.get("code", "validation.failure"))
        explanation = item.get("explanation") or ""
        msg = f"{code}: {explanation}".strip(": ")
        failures.append((code, msg))

    for delta in validation_results.get("ingredientDeltas", []) or []:
        deltas = delta.get("validationDeltas") or {}
        for item in deltas.get("failure", []) or []:
            code = str(item.get("code", "ingredient.failure"))
            explanation = item.get("explanation") or ""
            msg = f"{code}: {explanation}".strip(": ")
            failures.append((code, msg))

    return failures


def _is_untrusted_only_failure(failures: list[tuple[str, str]]) -> bool:
    """Return True when all failures are untrusted-certificate errors with no tamper/hash errors."""
    if not failures:
        return False
    for code, _ in failures:
        low = code.lower()
        if "untrusted" not in low or "mismatch" in low or "invalid" in low:
            return False
    return True


def _extract_claim_generator(manifest: dict[str, Any]) -> str | None:
    if manifest.get("claim_generator"):
        return str(manifest["claim_generator"])
    info_list = manifest.get("claim_generator_info")
    if isinstance(info_list, list) and info_list:
        first = info_list[0]
        if isinstance(first, dict) and first.get("name"):
            version = first.get("version")
            return f"{first['name']} {version}".strip() if version else str(first["name"])
    return None


def _extract_c2pa_details(manifest: dict[str, Any]) -> tuple[list[str], list[str], Optional[str]]:
    """Extract edit actions, ingredient titles, and explicit AI-generation assertions."""
    actions: list[str] = []
    ai_assertion: Optional[str] = None
    for a in manifest.get("assertions") or []:
        if not isinstance(a, dict):
            continue
        label = str(a.get("label") or "")
        data = a.get("data") or {}
        if "actions" in label and isinstance(data, dict):
            for act in data.get("actions") or []:
                if isinstance(act, dict) and act.get("action"):
                    actions.append(str(act["action"]))
                    src_type = str(act.get("digitalSourceType") or "")
                    if "trainedAlgorithmicMedia" in src_type:
                        ai_assertion = "trainedAlgorithmicMedia"
        if "ai_generative_training" in label or "trainedAlgorithmicMedia" in str(data):
            ai_assertion = ai_assertion or label

    ingredients: list[str] = []
    for ing in manifest.get("ingredients") or []:
        if isinstance(ing, dict):
            title = ing.get("title") or ing.get("format")
            if title:
                ingredients.append(str(title))
    return actions, ingredients, ai_assertion


def _classify_manifest_result(
    active_manifest: dict[str, Any],
    validation_state: Optional[str],
    validation_results: Optional[dict[str, Any]],
) -> ProvenanceResult:
    """Classify an extracted active C2PA manifest into VERIFIED, UNTRUSTED_SIGNER, or TAMPERED."""
    sig_info = active_manifest.get("signature_info") or {}
    signer = sig_info.get("issuer") or sig_info.get("common_name")
    signing_time = sig_info.get("time")
    claim_generator = _extract_claim_generator(active_manifest)
    assertions = [
        str(a["label"])
        for a in (active_manifest.get("assertions") or [])
        if isinstance(a, dict) and a.get("label")
    ]
    actions, ingredients, ai_generated_assertion = _extract_c2pa_details(active_manifest)
    failures = _extract_validation_failures(validation_results)
    validation_errors = [msg for _, msg in failures]
    state_norm = (validation_state or "").strip().lower()

    common_kwargs: dict[str, Any] = {
        "has_manifest": True,
        "validation_state": validation_state,
        "signer": signer,
        "claim_generator": claim_generator,
        "signing_time": signing_time,
        "assertions": assertions,
        "actions": actions,
        "ingredients": ingredients,
        "ai_generated_assertion": ai_generated_assertion,
    }

    if state_norm in {"valid", "trusted"} and not failures:
        signer_desc = f" signed by {signer}" if signer else ""
        return ProvenanceResult(
            status="VERIFIED",
            is_valid=True,
            validation_errors=[],
            summary=f"Valid C2PA manifest verified{signer_desc}.",
            **common_kwargs,
        )

    if _is_untrusted_only_failure(failures):
        signer_label = signer or "Unknown signer"
        return ProvenanceResult(
            status="UNTRUSTED_SIGNER",
            is_valid=False,
            validation_errors=validation_errors,
            summary=(
                f"C2PA manifest intact (signer: {signer_label}), but the signing certificate "
                "is not in the local trust list."
            ),
            **common_kwargs,
        )

    return ProvenanceResult(
        status="TAMPERED",
        is_valid=False,
        validation_errors=validation_errors,
        summary="C2PA manifest present, but cryptographic hash or signature validation failed.",
        **common_kwargs,
    )


def verify_provenance(file_path: str | Path) -> ProvenanceResult:
    path = Path(file_path)
    if not path.is_file():
        return ProvenanceResult(
            status="ERROR",
            has_manifest=False,
            is_valid=False,
            summary=f"File not found: {path}",
        )

    context = _build_c2pa_context()
    try:
        reader_kwargs: dict[str, Any] = {"context": context} if context is not None else {}
        with c2pa.Reader(str(path), **reader_kwargs) as reader:
            validation_state = reader.get_validation_state()
            validation_results = reader.get_validation_results()
            try:
                active_manifest = reader.get_active_manifest()
            except KeyError:
                active_manifest = None

        if active_manifest is None:
            return ProvenanceResult(
                status="NO_MANIFEST",
                has_manifest=False,
                is_valid=False,
                validation_state=validation_state,
                summary="No active C2PA Content Credentials manifest found.",
            )

        return _classify_manifest_result(active_manifest, validation_state, validation_results)

    except c2pa.C2paError.ManifestNotFound:
        return ProvenanceResult(
            status="NO_MANIFEST",
            has_manifest=False,
            is_valid=False,
            summary="No C2PA Content Credentials manifest found in this file.",
        )
    except c2pa.C2paError.NotSupported:
        return ProvenanceResult(
            status="UNSUPPORTED",
            has_manifest=False,
            is_valid=False,
            summary=f"File format '{path.suffix}' is not supported for C2PA verification.",
        )
    except Exception as exc:
        return ProvenanceResult(
            status="ERROR",
            has_manifest=False,
            is_valid=False,
            summary=f"C2PA verification error: {exc}",
        )
