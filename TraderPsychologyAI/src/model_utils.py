from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from TraderPsychologyAI.src.config import (
    FEATURE_COLUMNS_PATH,
    FEATURE_NAMES,
    MODEL_METADATA_PATH,
    MODEL_PATH,
    MODEL_VERSION,
    TARGET_NAMES,
)

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Thresholds
# ─────────────────────────────────────────────────────────────────
MIN_MODEL_FILE_SIZE_BYTES = 1_024        # 1 KB — a valid pkl is never < 1 KB
EXPECTED_FEATURE_COUNT   = len(FEATURE_NAMES)
EXPECTED_TARGET_COUNT    = len(TARGET_NAMES)


# ─────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────

def _require_file(path: Path, hint: str) -> None:
    """
    🔧 FIX #1 #3 #4: Shared file-existence guard used by all
    load_* functions. Raises a clear, actionable error instead
    of a raw FileNotFoundError from deep inside joblib/json.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found: {path}\n"
            f"→ {hint}"
        )


def _validate_model_object(model: Any, path: Path) -> None:
    """
    🔧 FIX #9: Verify the loaded object is actually a trained
    MultiOutputRegressor with a working .predict() and fitted
    .estimators_ list.
    """
    if not hasattr(model, "predict"):
        raise TypeError(
            f"Loaded object from {path} has no .predict() method. "
            f"Got type: {type(model).__name__}. "
            f"The pkl file may be corrupted or the wrong object."
        )
    if not hasattr(model, "estimators_") or len(model.estimators_) == 0:
        raise TypeError(
            f"Loaded model from {path} has no fitted estimators. "
            f"The model was not trained before saving, or the pkl is corrupted."
        )
    if len(model.estimators_) != EXPECTED_TARGET_COUNT:
        raise ValueError(
            f"Loaded model has {len(model.estimators_)} estimators "
            f"but config expects {EXPECTED_TARGET_COUNT} targets ({TARGET_NAMES}). "
            f"Retrain the model with the current config."
        )
    LOGGER.info(
        "✅ Model integrity check passed — %d estimators, type=%s",
        len(model.estimators_), type(model).__name__,
    )


# ─────────────────────────────────────────────────────────────────
# Feature columns
# ─────────────────────────────────────────────────────────────────

def _configure_runtime_prediction(model: Any) -> None:
    """
    Keep API prediction single-process.

    The model is trained with nested n_jobs=-1 parallelism. That is useful
    during training, but on Windows it can make short-lived API predictions
    hang while joblib starts worker processes. Prediction requests are tiny
    single-row calls, so n_jobs=1 is both safer and usually faster.
    """
    if hasattr(model, "n_jobs"):
        model.n_jobs = 1

    for estimator in getattr(model, "estimators_", []):
        if hasattr(estimator, "n_jobs"):
            estimator.n_jobs = 1


def save_feature_columns(path: Path = FEATURE_COLUMNS_PATH) -> None:
    """Save the canonical feature column list from config."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(FEATURE_NAMES, indent=2), encoding="utf-8")
    LOGGER.info(
        "✅ Feature columns saved to %s (%d features)",
        path, len(FEATURE_NAMES),
    )


def load_feature_columns(path: Path = FEATURE_COLUMNS_PATH) -> list[str]:
    """
    Load and validate the saved feature column list.

    🔧 FIX #3: Check file exists with actionable error.
    🔧 FIX #6: Validate loaded list matches current config.
    """
    _require_file(
        path,
        hint="Run 'python -m TraderPsychologyAI.src.train' to generate it.",
    )

    loaded: list[str] = json.loads(path.read_text(encoding="utf-8"))

    # 🔧 FIX #6: Check count matches current config
    if len(loaded) != EXPECTED_FEATURE_COUNT:
        raise ValueError(
            f"feature_columns.json has {len(loaded)} features but "
            f"config.FEATURE_NAMES has {EXPECTED_FEATURE_COUNT}. "
            f"The saved file is stale — retrain the model."
        )

    # 🔧 FIX #6: Check for any column name mismatches
    saved_set   = set(loaded)
    config_set  = set(FEATURE_NAMES)
    extra        = saved_set  - config_set
    missing      = config_set - saved_set

    if extra or missing:
        raise ValueError(
            f"Feature column mismatch between saved file and config:\n"
            f"  In file but NOT in config : {sorted(extra)}\n"
            f"  In config but NOT in file : {sorted(missing)}\n"
            f"Retrain the model to regenerate feature_columns.json."
        )

    # 🔧 FIX #6: Check column ORDER matches (order matters for RF!)
    if loaded != FEATURE_NAMES:
        LOGGER.warning(
            "⚠️  Feature column ORDER in %s differs from config.FEATURE_NAMES. "
            "Using config order as the source of truth.",
            path,
        )
        return FEATURE_NAMES   # Always return config order as source of truth

    LOGGER.info(
        "✅ Feature columns loaded and validated from %s (%d features)",
        path, len(loaded),
    )
    return loaded


# ─────────────────────────────────────────────────────────────────
# Model save / load
# ─────────────────────────────────────────────────────────────────

def save_model(model: Any, path: Path = MODEL_PATH) -> None:
    """
    Persist the trained model to disk.

    🔧 FIX #5: Verify the file was written and is a sane size.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)

    # 🔧 FIX #5: Confirm file exists and is not suspiciously small
    if not path.exists():
        raise RuntimeError(
            f"Model file was not created at {path}. "
            f"Check disk space and write permissions."
        )

    file_size = path.stat().st_size
    if file_size < MIN_MODEL_FILE_SIZE_BYTES:
        raise RuntimeError(
            f"Saved model file at {path} is only {file_size} bytes — "
            f"likely corrupted or incomplete. "
            f"Expected at least {MIN_MODEL_FILE_SIZE_BYTES:,} bytes."
        )

    LOGGER.info(
        "✅ Model saved to %s (%.2f MB)",
        path, file_size / 1_048_576,
    )


def load_model(path: Path = MODEL_PATH) -> Any:
    """
    Load the trained model from disk with full validation.

    🔧 FIX #1: File existence check with actionable error.
    🔧 FIX #2: Version validation against current config.
    🔧 FIX #8: Uses LOGGER instead of print().
    🔧 FIX #9: Model integrity check after loading.
    """
    # 🔧 FIX #1
    _require_file(
        path,
        hint=(
            "Model file missing. "
            "Run 'python -m TraderPsychologyAI.src.train' to train and save the model."
        ),
    )

    file_size = path.stat().st_size
    LOGGER.info("📦 Loading model from %s (%.2f MB)...", path, file_size / 1_048_576)

    model = joblib.load(path)

    # 🔧 FIX #9: Structural integrity check
    _validate_model_object(model, path)
    _configure_runtime_prediction(model)

    # 🔧 FIX #2: Version check via metadata (if available)
    if MODEL_METADATA_PATH.exists():
        try:
            meta = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
            saved_version = meta.get("version", "unknown")

            if saved_version != MODEL_VERSION:
                LOGGER.warning(
                    "⚠️  Model version mismatch! "
                    "Loaded version: '%s', current config version: '%s'. "
                    "Consider retraining with the current config.",
                    saved_version, MODEL_VERSION,
                )
            else:
                LOGGER.info(
                    "✅ Model version verified: '%s'", saved_version,
                )

            # 🔧 FIX #2: Feature count check from metadata
            saved_feature_count = meta.get("feature_count", -1)
            if saved_feature_count != EXPECTED_FEATURE_COUNT:
                raise ValueError(
                    f"Model was trained on {saved_feature_count} features "
                    f"but config expects {EXPECTED_FEATURE_COUNT}. "
                    f"Retrain the model."
                )

        except (json.JSONDecodeError, KeyError) as exc:
            LOGGER.warning(
                "⚠️  Could not read model metadata for version check: %s", exc,
            )
    else:
        LOGGER.warning(
            "⚠️  model_metadata.json not found at %s — "
            "skipping version validation.",
            MODEL_METADATA_PATH,
        )

    # 🔧 FIX #8: Use LOGGER not print()
    LOGGER.info(
        "✅ Model loaded successfully — type=%s, estimators=%d",
        type(model).__name__, len(model.estimators_),
    )
    return model


# ─────────────────────────────────────────────────────────────────
# Metadata save / load
# ─────────────────────────────────────────────────────────────────

def save_metadata(
    metrics: dict[str, Any],
    path: Path = MODEL_METADATA_PATH,
) -> None:
    """
    Save model metadata alongside the pkl file.

    🔧 FIX #7: Add trained_at timestamp so we always know
    when the model was last trained.
    """
    payload = {
        "version"       : MODEL_VERSION,
        "model_type"    : "MultiOutputRegressor(RandomForestRegressor)",
        "feature_count" : EXPECTED_FEATURE_COUNT,
        "target_count"  : EXPECTED_TARGET_COUNT,
        "features"      : FEATURE_NAMES,
        "targets"       : TARGET_NAMES,
        "metrics"       : metrics,
        # 🔧 FIX #7: Timestamp so we know when this model was trained
        "trained_at"    : datetime.now(timezone.utc).isoformat(),
        "trained_at_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    LOGGER.info(
        "✅ Metadata saved to %s — version='%s', features=%d, targets=%d",
        path, MODEL_VERSION, EXPECTED_FEATURE_COUNT, EXPECTED_TARGET_COUNT,
    )
    LOGGER.info(
        "   Metrics: MAE=%.4f | R²=%.4f | Train R²=%.4f | CV R²=%.4f±%.4f",
        metrics.get("mae",        -1),
        metrics.get("test_r2",    -1),
        metrics.get("train_r2",   -1),
        metrics.get("cv_r2_mean", -1),
        metrics.get("cv_r2_std",  -1),
    )


def load_metadata(path: Path = MODEL_METADATA_PATH) -> dict[str, Any]:
    """
    Load and validate model metadata.

    🔧 FIX #4: File existence check + validate key fields match
    current config before returning.
    """
    # 🔧 FIX #4: Existence check
    _require_file(
        path,
        hint=(
            "model_metadata.json missing. "
            "Run 'python -m TraderPsychologyAI.src.train' to regenerate it."
        ),
    )

    meta: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))

    # 🔧 FIX #4: Validate critical fields against current config
    issues: list[str] = []

    saved_version = meta.get("version", "unknown")
    if saved_version != MODEL_VERSION:
        issues.append(
            f"Version mismatch: saved='{saved_version}', "
            f"current='{MODEL_VERSION}'"
        )

    saved_features = meta.get("feature_count", -1)
    if saved_features != EXPECTED_FEATURE_COUNT:
        issues.append(
            f"Feature count mismatch: saved={saved_features}, "
            f"current={EXPECTED_FEATURE_COUNT}"
        )

    saved_targets = meta.get("target_count", -1)
    if saved_targets != EXPECTED_TARGET_COUNT:
        issues.append(
            f"Target count mismatch: saved={saved_targets}, "
            f"current={EXPECTED_TARGET_COUNT}"
        )

    if issues:
        LOGGER.warning(
            "⚠️  Metadata validation warnings for %s:\n%s\n"
            "Consider retraining the model.",
            path,
            "\n".join(f"   • {i}" for i in issues),
        )
    else:
        LOGGER.info(
            "✅ Metadata validated — version='%s', features=%d, "
            "targets=%d, trained_at=%s",
            saved_version,
            saved_features,
            saved_targets,
            meta.get("trained_at_local", "unknown"),
        )

    return meta
