from __future__ import annotations

import logging
from typing import Any

import joblib
import pandas as pd

from TraderPsychologyAI.src.config import (
    CATEGORICAL_FEATURES,
    FEATURE_NAMES,
    LABEL_ENCODERS_PATH,
    NUMERIC_FEATURES,
    TARGET_NAMES,
)

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Sentinel value for unknown categories
# Using -1 is kept BUT it is now logged as a warning, not silent
# ─────────────────────────────────────────────────────────────────
UNKNOWN_CATEGORY_SENTINEL = -1


# ─────────────────────────────────────────────────────────────────
# Encoder: fit / save / load
# ─────────────────────────────────────────────────────────────────

def fit_label_encoders(frame: pd.DataFrame) -> dict[str, dict[str, int]]:
    """
    Fit a label-encoding mapping for every categorical feature.

    🔧 FIX #1: Store the known categories explicitly so we can
    detect unseen values at inference time instead of silently
    mapping them to -1.
    """
    encoders: dict[str, dict[str, int]] = {}

    for column in CATEGORICAL_FEATURES:
        if column not in frame.columns:
            raise ValueError(
                f"Categorical feature '{column}' not found in DataFrame. "
                f"Available columns: {list(frame.columns)}"
            )

        # Sort for deterministic, reproducible mapping
        unique_values = sorted(frame[column].astype(str).unique())
        mapping = {value: index for index, value in enumerate(unique_values)}
        encoders[column] = mapping

        LOGGER.info(
            "✅ Encoder fitted for '%s': %d categories → %s",
            column, len(mapping), mapping,
        )

    return encoders


def save_label_encoders(encoders: dict[str, dict[str, int]]) -> None:
    """Persist encoders to disk."""
    LABEL_ENCODERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(encoders, LABEL_ENCODERS_PATH)
    LOGGER.info("✅ Label encoders saved to %s", LABEL_ENCODERS_PATH)


def load_label_encoders() -> dict[str, dict[str, int]]:
    """
    Load encoders from disk.

    🔧 FIX #6: Check file exists before loading and raise a
    clear, actionable error message instead of a raw joblib crash.
    """
    if not LABEL_ENCODERS_PATH.exists():
        raise FileNotFoundError(
            f"Label encoders file not found at: {LABEL_ENCODERS_PATH}\n"
            f"Run 'python -m TraderPsychologyAI.src.train' first to generate it."
        )

    encoders = joblib.load(LABEL_ENCODERS_PATH)
    LOGGER.info(
        "✅ Label encoders loaded from %s — columns: %s",
        LABEL_ENCODERS_PATH, list(encoders.keys()),
    )
    return encoders


# ─────────────────────────────────────────────────────────────────
# Feature coercion
# ─────────────────────────────────────────────────────────────────

def coerce_feature_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """
    Validate presence of all expected features, coerce dtypes,
    and handle missing values safely.

    🔧 FIX #3: Instead of blindly filling ALL NaN numerics with 0,
    we log a warning per column so the caller knows which features
    had missing data. 0.0 fill is kept as a safe default but is
    now transparent.
    """
    # ── Validate all expected columns are present ─────────────────
    missing = [col for col in FEATURE_NAMES if col not in frame.columns]
    if missing:
        raise ValueError(
            f"Missing {len(missing)} feature column(s): {missing}\n"
            f"Expected all {len(FEATURE_NAMES)} features defined in config.FEATURE_NAMES."
        )

    features = frame[FEATURE_NAMES].copy()  # ✅ Enforce training column ORDER

    # ── Coerce numeric features ───────────────────────────────────
    for column in NUMERIC_FEATURES:
        before_nulls = features[column].isna().sum()
        features[column] = pd.to_numeric(features[column], errors="coerce").fillna(0.0)
        after_nulls = features[column].isna().sum()

        # 🔧 FIX #3: Warn if we filled NaNs — 0 may not be the right default
        if before_nulls > 0:
            LOGGER.warning(
                "⚠️  Column '%s' had %d NaN value(s) — filled with 0.0. "
                "Verify 0.0 is a valid default for this feature.",
                column, before_nulls,
            )

    # ── Coerce categorical features to string ─────────────────────
    for column in CATEGORICAL_FEATURES:
        features[column] = features[column].astype(str)

    return features


# ─────────────────────────────────────────────────────────────────
# Feature transformation (encoding)
# ─────────────────────────────────────────────────────────────────

def transform_features(
    frame: pd.DataFrame,
    encoders: dict[str, dict[str, int]],
) -> pd.DataFrame:
    """
    Apply saved label-encoding mappings to categorical features.

    🔧 FIX #2: Unknown categories at inference time now WARN loudly
    instead of silently mapping to -1 and poisoning predictions.
    """
    features = coerce_feature_frame(frame)

    for column, mapping in encoders.items():
        raw_values   = features[column]
        known        = set(mapping.keys())
        unknown_vals = set(raw_values.unique()) - known

        # 🔧 FIX #2: Log every unseen category — do NOT silently continue
        if unknown_vals:
            LOGGER.warning(
                "⚠️  Column '%s' has %d unseen category value(s): %s. "
                "These will be encoded as %d (UNKNOWN_SENTINEL). "
                "Retraining the model with these categories is recommended.",
                column, len(unknown_vals), unknown_vals, UNKNOWN_CATEGORY_SENTINEL,
            )

        features[column] = (
            raw_values
            .map(mapping)
            .fillna(UNKNOWN_CATEGORY_SENTINEL)
            .astype(int)
        )

    return features


# ─────────────────────────────────────────────────────────────────
# Split helpers
# ─────────────────────────────────────────────────────────────────

def split_features_targets(
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split a processed DataFrame into feature matrix X and target matrix y.

    🔧 FIX #4: Catch numeric coercion failures per-column with a
    clear message instead of a raw pandas crash.
    """
    features = coerce_feature_frame(frame)

    # ── Validate target columns exist ────────────────────────────
    missing_targets = [t for t in TARGET_NAMES if t not in frame.columns]
    if missing_targets:
        raise ValueError(
            f"Target column(s) missing from dataset: {missing_targets}. "
            f"Expected: {TARGET_NAMES}"
        )

    # 🔧 FIX #4: Convert targets one column at a time for a clear error
    target_frames: list[pd.Series] = []
    for col in TARGET_NAMES:
        try:
            series = pd.to_numeric(frame[col], errors="raise")
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Target column '{col}' contains non-numeric values: {exc}\n"
                f"Sample values: {frame[col].unique()[:10]}"
            ) from exc

        # ── Range check per target ────────────────────────────────
        if series.min() < 0 or series.max() > 100:
            LOGGER.warning(
                "⚠️  Target '%s' has values outside [0, 100]: "
                "min=%.2f, max=%.2f",
                col, series.min(), series.max(),
            )

        target_frames.append(series)

    targets = pd.concat(target_frames, axis=1)
    targets.columns = TARGET_NAMES

    LOGGER.info(
        "✅ split_features_targets — X: %s, y: %s",
        features.shape, targets.shape,
    )
    return features, targets


# ─────────────────────────────────────────────────────────────────
# Single-record inference helper
# ─────────────────────────────────────────────────────────────────

def preprocess_record(
    record: dict[str, Any],
    encoders: dict[str, dict[str, int]],
) -> pd.DataFrame:
    """
    Preprocess a single trade record dict into a model-ready DataFrame.

    🔧 FIX #5: Validate that ALL 41 expected features are present
    in the record before building the DataFrame, with a clear list
    of exactly which keys are missing.
    """
    # ── Check all required keys are present ──────────────────────
    missing_keys = [f for f in FEATURE_NAMES if f not in record]
    if missing_keys:
        raise ValueError(
            f"Single record is missing {len(missing_keys)} required feature(s): "
            f"{missing_keys}\n"
            f"Received keys: {list(record.keys())}"
        )

    # ── Check for None values in the record ──────────────────────
    none_keys = [k for k in FEATURE_NAMES if record.get(k) is None]
    if none_keys:
        LOGGER.warning(
            "⚠️  Single record has None value(s) for: %s — will be filled with 0.0",
            none_keys,
        )

    df = pd.DataFrame([record])
    result = transform_features(df, encoders)

    LOGGER.info("✅ preprocess_record — output shape: %s", result.shape)
    return result