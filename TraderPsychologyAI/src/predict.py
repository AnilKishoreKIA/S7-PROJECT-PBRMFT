from __future__ import annotations

import logging
import threading
import time
from typing import Any

import numpy as np

from TraderPsychologyAI.src.config import FEATURE_NAMES, MODEL_VERSION, TARGET_NAMES
from TraderPsychologyAI.src.model_utils import (
    load_feature_columns,
    load_metadata,
    load_model,
)
from TraderPsychologyAI.src.preprocess import load_label_encoders, preprocess_record

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────
SCORE_MIN             = 0.0
SCORE_MAX             = 100.0
SCORE_DECIMAL_PLACES  = 2      # 🔧 FIX #6: Keep float precision for frontend
SLOW_PREDICT_MS       = 500    # 🔧 FIX #9: Warn if inference takes > 500ms
EXPECTED_OUTPUT_COUNT = len(TARGET_NAMES)   # 6


# ─────────────────────────────────────────────────────────────────
# Score clamping
# ─────────────────────────────────────────────────────────────────

def _clamp_score(value: Any) -> float:
    """
    Clamp a raw model output to [0.0, 100.0].

    🔧 FIX #6: Returns float (2 decimal places) instead of int
    so the frontend can render smooth gauge animations.
    e.g. 73.42 instead of 73.
    """
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        LOGGER.warning(
            "⚠️  Could not convert score value '%s' to float — defaulting to 0.0",
            value,
        )
        numeric = 0.0

    clamped = round(max(SCORE_MIN, min(SCORE_MAX, numeric)), SCORE_DECIMAL_PLACES)
    return clamped


# ─────────────────────────────────────────────────────────────────
# Artifact loading helper
# ─────────────────────────────────────────────────────────────────

def _load_artifacts() -> tuple:
    """
    🔧 FIX #2: Load all four artifacts with individual error
    context so we know WHICH artifact failed, not just that
    something in __init__ broke.
    """
    artifacts = {}

    steps = [
        ("model",           load_model),
        ("feature_columns", load_feature_columns),
        ("encoders",        load_label_encoders),
        ("metadata",        load_metadata),
    ]

    for name, loader in steps:
        try:
            artifacts[name] = loader()
            LOGGER.info("✅ Loaded artifact: %s", name)
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"Artifact '{name}' not found during service init: {exc}\n"
                f"Run 'python -m TraderPsychologyAI.src.train' to regenerate all artifacts."
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load artifact '{name}': {exc}"
            ) from exc

    return (
        artifacts["model"],
        artifacts["feature_columns"],
        artifacts["encoders"],
        artifacts["metadata"],
    )


# ─────────────────────────────────────────────────────────────────
# Service class
# ─────────────────────────────────────────────────────────────────

class PsychologyModelService:

    def __init__(self) -> None:
        LOGGER.info("🚀 Initialising PsychologyModelService...")

        # 🔧 FIX #2: Individual artifact loading with context
        self.model, self.feature_columns, self.encoders, self.metadata = (
            _load_artifacts()
        )

        # Run artifact cross-validation checks
        self._validate_artifacts()
        LOGGER.info("✅ PsychologyModelService ready")

    # ─────────────────────────────────────────────────────────────
    # Artifact validation
    # ─────────────────────────────────────────────────────────────

    def _validate_artifacts(self) -> None:
        """
        Cross-validate all loaded artifacts against current config.

        🔧 FIX #4: Version mismatch is now a WARNING not a crash —
        the service can still serve predictions with a stale model,
        but the operator is clearly informed to retrain.
        """
        issues:   list[str] = []
        warnings: list[str] = []

        # ── Version check ─────────────────────────────────────────
        saved_version = self.metadata.get("version", "unknown")
        if saved_version != MODEL_VERSION:
            # 🔧 FIX #4: Warn, don't crash
            warnings.append(
                f"Model version mismatch: saved='{saved_version}', "
                f"current='{MODEL_VERSION}'. Consider retraining."
            )

        # ── Feature columns check ─────────────────────────────────
        if self.feature_columns != FEATURE_NAMES:
            issues.append(
                f"Feature column mismatch: "
                f"saved={self.feature_columns}, config={FEATURE_NAMES}"
            )

        # ── Target names check ────────────────────────────────────
        saved_targets = self.metadata.get("targets", [])
        if saved_targets != TARGET_NAMES:
            issues.append(
                f"Target mismatch: saved={saved_targets}, config={TARGET_NAMES}"
            )

        # ── Feature count check ───────────────────────────────────
        saved_feature_count = self.metadata.get("feature_count", -1)
        if saved_feature_count != len(FEATURE_NAMES):
            issues.append(
                f"Feature count mismatch: "
                f"saved={saved_feature_count}, config={len(FEATURE_NAMES)}"
            )

        # ── Emit all warnings ─────────────────────────────────────
        for w in warnings:
            LOGGER.warning("⚠️  %s", w)

        # ── Hard fail on structural issues ────────────────────────
        if issues:
            raise RuntimeError(
                f"PsychologyModelService artifact validation failed:\n"
                + "\n".join(f"  • {i}" for i in issues)
            )

        LOGGER.info("✅ Artifact validation passed — version='%s'", saved_version)

    # ─────────────────────────────────────────────────────────────
    # Single record prediction
    # ─────────────────────────────────────────────────────────────

    def predict(self, feature_record: dict[str, Any]) -> dict[str, float]:
        """
        Score a single trade record.

        Returns dict with lowercase target names → float scores [0.0, 100.0].
        e.g. {'discipline': 73.42, 'fomo': 45.10, ...}
        """
        # 🔧 FIX #3: Validate feature keys BEFORE preprocessing
        missing_keys = [f for f in FEATURE_NAMES if f not in feature_record]
        if missing_keys:
            raise ValueError(
                f"predict() received a record missing "
                f"{len(missing_keys)} required feature(s): {missing_keys}. "
                f"Ensure feature_extractor.py produces all {len(FEATURE_NAMES)} features."
            )

        # ── Preprocess ────────────────────────────────────────────
        frame = preprocess_record(feature_record, self.encoders)

        # ── Inference with timing ─────────────────────────────────
        # 🔧 FIX #9: Track inference latency
        t_start      = time.perf_counter()
        raw_prediction = self.model.predict(frame)
        elapsed_ms   = (time.perf_counter() - t_start) * 1000

        # 🔧 FIX #7: LOGGER instead of print()
        LOGGER.info(
            "🤖 RF inference complete in %.1f ms — %d features → %d targets",
            elapsed_ms, len(feature_record), EXPECTED_OUTPUT_COUNT,
        )

        if elapsed_ms > SLOW_PREDICT_MS:
            LOGGER.warning(
                "⚠️  Slow inference: %.1f ms (threshold %d ms). "
                "Consider reducing n_estimators if this persists.",
                elapsed_ms, SLOW_PREDICT_MS,
            )

        # 🔧 FIX #5: Validate output shape before indexing
        raw_array = np.asarray(raw_prediction)
        if raw_array.shape != (1, EXPECTED_OUTPUT_COUNT):
            raise ValueError(
                f"Model returned unexpected output shape: {raw_array.shape}. "
                f"Expected (1, {EXPECTED_OUTPUT_COUNT}) for {EXPECTED_OUTPUT_COUNT} targets. "
                f"The model may have been trained with a different target count."
            )

        row = raw_array[0].tolist()

        # ── Build clamped prediction dict ─────────────────────────
        prediction = {
            target.lower(): _clamp_score(row[index])
            for index, target in enumerate(TARGET_NAMES)
        }

        # 🔧 FIX #7: LOGGER instead of print()
        LOGGER.info("📊 Predictions: %s", prediction)

        return prediction

    # ─────────────────────────────────────────────────────────────
    # Batch prediction
    # ─────────────────────────────────────────────────────────────

    def predict_batch(
        self,
        feature_records: list[dict[str, Any]],
    ) -> list[dict[str, float]]:
        """
        🔧 FIX #10: Score a batch of trade records in ONE model call.

        Much faster than looping predict_record() — RandomForest
        parallelises across rows automatically with n_jobs=-1.

        Returns list of prediction dicts in the same order as input.
        """
        if not feature_records:
            return []

        LOGGER.info("🤖 Batch predict: %d records", len(feature_records))

        # ── Validate all records first ────────────────────────────
        for i, record in enumerate(feature_records):
            missing_keys = [f for f in FEATURE_NAMES if f not in record]
            if missing_keys:
                raise ValueError(
                    f"Record at index {i} is missing features: {missing_keys}"
                )

        # ── Preprocess all records into one DataFrame ─────────────
        import pandas as pd
        frames = [preprocess_record(r, self.encoders) for r in feature_records]
        batch_frame = pd.concat(frames, ignore_index=True)

        # ── Single model call for whole batch ─────────────────────
        t_start    = time.perf_counter()
        raw_preds  = self.model.predict(batch_frame)
        elapsed_ms = (time.perf_counter() - t_start) * 1000

        LOGGER.info(
            "🤖 Batch inference complete: %d records in %.1f ms (%.2f ms/record)",
            len(feature_records), elapsed_ms,
            elapsed_ms / len(feature_records),
        )

        # ── Build output list ─────────────────────────────────────
        results = []
        for row in raw_preds:
            results.append({
                target.lower(): _clamp_score(row[i])
                for i, target in enumerate(TARGET_NAMES)
            })

        return results

    # ─────────────────────────────────────────────────────────────
    # Service info
    # ─────────────────────────────────────────────────────────────

    def get_info(self) -> dict[str, Any]:
        """Return service metadata for health check endpoints."""
        return {
            "version"       : self.metadata.get("version", "unknown"),
            "model_type"    : self.metadata.get("model_type", "unknown"),
            "feature_count" : len(self.feature_columns),
            "target_count"  : len(TARGET_NAMES),
            "targets"       : TARGET_NAMES,
            "trained_at"    : self.metadata.get("trained_at_local", "unknown"),
            "metrics"       : self.metadata.get("metrics", {}),
        }


# ─────────────────────────────────────────────────────────────────
# Thread-safe singleton
# ─────────────────────────────────────────────────────────────────

# 🔧 FIX #1: Thread-safe singleton using a Lock
_service: PsychologyModelService | None = None
_service_lock = threading.Lock()


def get_service() -> PsychologyModelService:
    """
    Return the shared PsychologyModelService singleton.

    🔧 FIX #1: Double-checked locking pattern ensures only ONE
    instance is created even under concurrent Flask requests.
    """
    global _service

    if _service is None:                    # Fast path — no lock needed
        with _service_lock:                 # Slow path — acquire lock
            if _service is None:            # Double-check inside lock
                LOGGER.info("🔒 Acquiring lock to initialise service singleton...")
                _service = PsychologyModelService()

    return _service


def reset_service() -> None:
    """
    🔧 FIX #8: Force the singleton to reload on next get_service() call.

    Call this after retraining the model so the new pkl is loaded
    without restarting the Flask server.

    Usage:
        from TraderPsychologyAI.src.predict import reset_service
        reset_service()   # Called from a /admin/reload endpoint
    """
    global _service
    with _service_lock:
        LOGGER.info("🔄 Resetting PsychologyModelService singleton — will reload on next call.")
        _service = None


# ─────────────────────────────────────────────────────────────────
# Public API functions
# ─────────────────────────────────────────────────────────────────

def predict_record(feature_record: dict[str, Any]) -> dict[str, float]:
    """Score a single trade record. Thread-safe."""
    return get_service().predict(feature_record)


def predict_batch(feature_records: list[dict[str, Any]]) -> list[dict[str, float]]:
    """
    🔧 FIX #10: Score multiple trade records in one model call.
    Thread-safe.
    """
    return get_service().predict_batch(feature_records)