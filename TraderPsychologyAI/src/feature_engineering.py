from __future__ import annotations

import logging

import pandas as pd

from TraderPsychologyAI.src.config import (
    DERIVED_FEATURES,
    FEATURE_NAMES,
    PROCESSED_DATASET_PATH,
    TARGET_NAMES,
)
from TraderPsychologyAI.src.common_utils import trade_protection_score_series
from TraderPsychologyAI.src.validate_dataset import load_dataset, validate_dataset

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────
EXPECTED_COLUMNS = FEATURE_NAMES + TARGET_NAMES
TARGET_SCORE_MIN = 0.0
TARGET_SCORE_MAX = 100.0


def add_derived_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if "Trade_Protection_Score" not in result.columns:
        result["Trade_Protection_Score"] = trade_protection_score_series(result)
    return result


# ─────────────────────────────────────────────────────────────────
# Validation helpers
# ─────────────────────────────────────────────────────────────────

def _validate_required_columns(frame: pd.DataFrame) -> None:
    """
    🔧 FIX #1: Verify ALL expected feature + target columns exist
    in the raw dataset BEFORE slicing, with a clear error listing
    exactly which columns are missing.
    """
    missing = [
        col for col in EXPECTED_COLUMNS
        if col not in frame.columns and col not in DERIVED_FEATURES
    ]
    if missing:
        raise ValueError(
            f"Raw dataset is missing {len(missing)} required column(s):\n"
            f"  Missing : {missing}\n"
            f"  Expected: {len(EXPECTED_COLUMNS)} columns "
            f"({len(FEATURE_NAMES)} features + {len(TARGET_NAMES)} targets)\n"
            f"  Got     : {list(frame.columns)}"
        )
    LOGGER.info(
        "✅ All %d required columns present (%d features + %d targets)",
        len(EXPECTED_COLUMNS), len(FEATURE_NAMES), len(TARGET_NAMES),
    )


def _validate_no_duplicates(frame: pd.DataFrame) -> None:
    """
    🔧 FIX #2: Detect and remove duplicate rows.

    Duplicate trades directly cause data leakage — the same row
    can appear in BOTH the train and test split after
    train_test_split(), which inflates R² artificially.
    """
    n_dupes = frame.duplicated().sum()
    if n_dupes > 0:
        LOGGER.warning(
            "⚠️  Found %d duplicate row(s) in dataset out of %d total (%.1f%%). "
            "Duplicates removed to prevent train/test leakage.",
            n_dupes, len(frame), n_dupes / len(frame) * 100,
        )
    else:
        LOGGER.info("✅ No duplicate rows found")


def _validate_no_nulls(frame: pd.DataFrame) -> None:
    """
    🔧 FIX #3: Check for NaN values in the sliced dataset and
    report exactly which columns are affected.
    """
    null_counts = frame.isnull().sum()
    null_cols   = null_counts[null_counts > 0]

    if not null_cols.empty:
        raise ValueError(
            f"Processed dataset contains NaN values in "
            f"{len(null_cols)} column(s):\n"
            f"{null_cols.to_dict()}\n"
            f"Fix the source data or add imputation in preprocess.py."
        )
    LOGGER.info("✅ No NaN values found in processed dataset")


def _validate_target_ranges(frame: pd.DataFrame) -> None:
    """
    🔧 FIX #4: Ensure every target score is within [0, 100].
    Out-of-range targets produce meaningless psychology scores
    at inference time.
    """
    violations: list[str] = []

    for col in TARGET_NAMES:
        col_min = frame[col].min()
        col_max = frame[col].max()

        if col_min < TARGET_SCORE_MIN or col_max > TARGET_SCORE_MAX:
            violations.append(
                f"  '{col}': min={col_min:.2f}, max={col_max:.2f} "
                f"(expected [{TARGET_SCORE_MIN}, {TARGET_SCORE_MAX}])"
            )
        else:
            LOGGER.info(
                "✅ Target '%-15s' range OK: min=%.2f, max=%.2f, mean=%.2f",
                col, col_min, col_max, frame[col].mean(),
            )

    if violations:
        raise ValueError(
            f"Target score(s) out of valid range [{TARGET_SCORE_MIN}, {TARGET_SCORE_MAX}]:\n"
            + "\n".join(violations)
            + "\nCheck your dataset generation / labelling logic."
        )


def _validate_processed_dataset(frame: pd.DataFrame) -> None:
    """Run all post-build validation checks in one call."""
    _validate_no_nulls(frame)
    _validate_target_ranges(frame)
    LOGGER.info(
        "✅ Processed dataset fully validated — %d rows × %d cols",
        frame.shape[0], frame.shape[1],
    )


# ─────────────────────────────────────────────────────────────────
# Core pipeline functions
# ─────────────────────────────────────────────────────────────────

def build_processed_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    """
    Slice the raw dataset down to exactly the columns needed for
    training (FEATURE_NAMES + TARGET_NAMES) in the correct order.

    🔧 FIX #1: Validate columns exist BEFORE slicing.
    🔧 FIX #2: Remove duplicates to prevent train/test leakage.
    🔧 FIX #3: Check for NaN after slicing.
    🔧 FIX #4: Validate target score ranges.
    🔧 FIX #7: Enforce column order from config so the saved CSV
               always matches the order the model was trained on.
    """
    LOGGER.info(
        "🔨 Building processed dataset from raw frame: %d rows × %d cols",
        frame.shape[0], frame.shape[1],
    )

    # ── Step 1: Validate all required columns exist ───────────────
    frame = add_derived_features(frame)
    _validate_required_columns(frame)

    # ── Step 2: Remove duplicates BEFORE slicing ──────────────────
    _validate_no_duplicates(frame)
    frame = frame.drop_duplicates().reset_index(drop=True)

    # ── Step 3: Slice to exact columns in config-defined order ────
    # 🔧 FIX #7: FEATURE_NAMES order from config is the source of truth
    processed = frame[EXPECTED_COLUMNS].copy()

    # ── Step 4: Post-slice validation ─────────────────────────────
    _validate_processed_dataset(processed)

    LOGGER.info(
        "✅ Processed dataset ready: %d rows × %d cols "
        "(%d features + %d targets)",
        processed.shape[0], processed.shape[1],
        len(FEATURE_NAMES), len(TARGET_NAMES),
    )
    return processed


def save_processed_dataset(frame: pd.DataFrame) -> None:
    """
    Save the processed dataset to CSV.

    🔧 FIX #5: Log row/column count and verify the file was
    written by reading back the row count.
    """
    PROCESSED_DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(PROCESSED_DATASET_PATH, index=False)

    # 🔧 FIX #5: Verify the file was actually written correctly
    if not PROCESSED_DATASET_PATH.exists():
        raise RuntimeError(
            f"Failed to save processed dataset to {PROCESSED_DATASET_PATH}"
        )

    # Read back just the header + row count to confirm integrity
    saved = pd.read_csv(PROCESSED_DATASET_PATH, nrows=0)
    saved_rows = sum(1 for _ in PROCESSED_DATASET_PATH.open()) - 1  # subtract header

    LOGGER.info(
        "✅ Processed dataset saved to %s — %d rows × %d cols",
        PROCESSED_DATASET_PATH, saved_rows, len(saved.columns),
    )

    # Confirm column count matches expectation
    if len(saved.columns) != len(EXPECTED_COLUMNS):
        raise RuntimeError(
            f"Saved CSV has {len(saved.columns)} columns but expected "
            f"{len(EXPECTED_COLUMNS)}. File may be corrupted."
        )


# ─────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # ── Load & validate raw dataset ───────────────────────────────
    raw = load_dataset()
    validate_dataset(raw)

    # ── Build, validate & save processed dataset ──────────────────
    processed = build_processed_dataset(raw)
    save_processed_dataset(processed)

    # 🔧 FIX #6: Print full summary, not just the path
    print("\n" + "=" * 50)
    print(f"  ✅ Processed dataset saved!")
    print(f"  📁 Path     : {PROCESSED_DATASET_PATH}")
    print(f"  📊 Rows     : {processed.shape[0]:,}")
    print(f"  📋 Columns  : {processed.shape[1]} "
          f"({len(FEATURE_NAMES)} features + {len(TARGET_NAMES)} targets)")
    print(f"  🎯 Targets  : {TARGET_NAMES}")
    print("=" * 50)
