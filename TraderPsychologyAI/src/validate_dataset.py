from __future__ import annotations

import logging

import pandas as pd

from TraderPsychologyAI.src.config import (
    DERIVED_FEATURES,
    EXPECTED_CATEGORIES,
    EXPECTED_ROWS,
    FEATURE_NAMES,
    NUMERIC_FEATURES,
    RAW_DATASET_PATH,
    TARGET_NAMES,
    VALIDATION_REPORT_PATH,
)
from TraderPsychologyAI.src.reporting import write_simple_xlsx

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────
TARGET_SCORE_MIN  = 0.0
TARGET_SCORE_MAX  = 100.0

# 🔧 FIX #6: Sanity bounds for key numeric features
# Format: feature_name → (min_allowed, max_allowed, is_hard_fail)
NUMERIC_SANITY_BOUNDS: dict[str, tuple[float, float, bool]] = {
    "Leverage"              : (0.0,   1000.0, True ),  # Leverage can't be negative
    "Quantity"              : (0.0,   1e9,    True ),  # Quantity must be positive
    "Win_Rate_Last10"       : (0.0,   100.0,  True ),  # Stored as percentage
    "Drawdown_Percent"      : (-100.0, 100.0, True ),  # % can't exceed ±100
    "Position_Size_Percent" : (0.0,   1e9,    False),  # dataset stores large notional %
    "Holding_Time_sec"      : (0.0,   1e9,    False),  # warn if negative
    "Time_Between_Trades_sec": (0.0,  1e9,    False),  # warn if negative
    "Consecutive_Wins"      : (0.0,   1e4,    False),  # warn if negative
    "Consecutive_Losses"    : (0.0,   1e4,    False),  # warn if negative
    "Trades_Per_Day"        : (0.0,   1e4,    False),  # warn if negative
    "Risk_Reward_Ratio"     : (0.0,   1e4,    False),  # warn if negative
    "Trade_Protection_Score": (0.0,   100.0,  True ),
}

# Row count tolerance: allow ±10% of EXPECTED_ROWS before warning
ROW_COUNT_TOLERANCE = 0.10


# ─────────────────────────────────────────────────────────────────
# Dataset loader
# ─────────────────────────────────────────────────────────────────

def load_dataset(path=RAW_DATASET_PATH) -> pd.DataFrame:
    """
    Load the raw CSV dataset.

    🔧 FIX #1: Check file exists with a clear actionable error.
    🔧 FIX #8: Check the loaded CSV is not empty.
    """
    # 🔧 FIX #1: File existence check
    if not path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at: {path}\n"
            f"Expected file: {RAW_DATASET_PATH}\n"
            f"Please place the dataset CSV in the data/raw/ directory."
        )

    frame = pd.read_csv(path)

    # 🔧 FIX #8: Empty file check
    if frame.empty:
        raise ValueError(
            f"Dataset at {path} loaded with 0 rows. "
            f"The CSV file may be empty or corrupted."
        )

    LOGGER.info(
        "✅ Dataset loaded from %s — %d rows × %d cols",
        path, frame.shape[0], frame.shape[1],
    )
    return frame


# ─────────────────────────────────────────────────────────────────
# Individual validation checks
# ─────────────────────────────────────────────────────────────────

def _check_columns(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """Check for missing and unexpected columns."""
    expected = set(FEATURE_NAMES + TARGET_NAMES)

    missing = [
        c for c in FEATURE_NAMES + TARGET_NAMES
        if c not in frame.columns and c not in DERIVED_FEATURES
    ]
    unexpected = [c for c in frame.columns if c not in expected]

    if missing:
        issues.append({
            "check"   : "missing_columns",
            "status"  : "fail",           # Hard fail — can't train without these
            "details" : f"{len(missing)} missing: {', '.join(missing)}",
        })
        LOGGER.error("🚨 Missing columns: %s", missing)
    else:
        issues.append({
            "check"  : "missing_columns",
            "status" : "pass",
            "details": f"All {len(FEATURE_NAMES + TARGET_NAMES)} required columns present",
        })
        LOGGER.info("✅ All required columns present")

    # 🔧 FIX #7: Extra columns are a WARNING, not a hard fail
    if unexpected:
        issues.append({
            "check"   : "unexpected_columns",
            "status"  : "warn",           # Warn only — extra cols are harmless
            "details" : f"{len(unexpected)} extra: {', '.join(unexpected)}",
        })
        LOGGER.warning(
            "⚠️  Unexpected columns (will be ignored during training): %s",
            unexpected,
        )


def _check_row_count(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """
    🔧 FIX #3: Warn on row count mismatch instead of hard crash.
    Tolerance of ±10% allows for minor dataset updates.
    """
    actual      = len(frame)
    lower_bound = int(EXPECTED_ROWS * (1 - ROW_COUNT_TOLERANCE))
    upper_bound = int(EXPECTED_ROWS * (1 + ROW_COUNT_TOLERANCE))

    if actual == EXPECTED_ROWS:
        issues.append({
            "check"  : "row_count",
            "status" : "pass",
            "details": f"{actual:,} rows (exact match)",
        })
        LOGGER.info("✅ Row count: %d (exact match)", actual)

    elif lower_bound <= actual <= upper_bound:
        issues.append({
            "check"   : "row_count",
            "status"  : "warn",           # Warn only — within tolerance
            "details" : (
                f"Expected {EXPECTED_ROWS:,}, found {actual:,} "
                f"(within ±{ROW_COUNT_TOLERANCE:.0%} tolerance)"
            ),
        })
        LOGGER.warning(
            "⚠️  Row count %d differs from expected %d "
            "(within ±%.0f%% tolerance — continuing).",
            actual, EXPECTED_ROWS, ROW_COUNT_TOLERANCE * 100,
        )
    else:
        issues.append({
            "check"   : "row_count",
            "status"  : "fail",           # Hard fail — too far off
            "details" : (
                f"Expected {EXPECTED_ROWS:,} ± {ROW_COUNT_TOLERANCE:.0%}, "
                f"found {actual:,}"
            ),
        })
        LOGGER.error(
            "🚨 Row count %d is outside acceptable range [%d, %d].",
            actual, lower_bound, upper_bound,
        )


def _check_null_values(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """Check for NaN values across all required columns."""
    required    = [c for c in FEATURE_NAMES + TARGET_NAMES if c in frame.columns]
    null_counts = frame[required].isnull().sum()
    null_cols   = null_counts[null_counts > 0]

    if not null_cols.empty:
        details = {col: int(cnt) for col, cnt in null_cols.items()}
        issues.append({
            "check"  : "null_values",
            "status" : "fail",
            "details": str(details),
        })
        LOGGER.error("🚨 NaN values found: %s", details)
    else:
        issues.append({
            "check"  : "null_values",
            "status" : "pass",
            "details": "No NaN values in any required column",
        })
        LOGGER.info("✅ No NaN values found")


def _check_numeric_types(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """
    🔧 FIX #2: Validate numeric columns one-by-one with a proper
    try/except so we know WHICH column failed, not just that
    something somewhere threw an error.
    """
    bad_cols: list[str] = []

    for column in NUMERIC_FEATURES + TARGET_NAMES:
        if column not in frame.columns:
            continue
        try:
            pd.to_numeric(frame[column], errors="raise")
        except (ValueError, TypeError) as exc:
            bad_cols.append(column)
            LOGGER.error(
                "🚨 Column '%s' contains non-numeric values: %s. "
                "Sample values: %s",
                column, exc, frame[column].unique()[:5].tolist(),
            )

    if bad_cols:
        issues.append({
            "check"  : "numeric_types",
            "status" : "fail",
            "details": f"Non-numeric values in: {', '.join(bad_cols)}",
        })
    else:
        issues.append({
            "check"  : "numeric_types",
            "status" : "pass",
            "details": f"All {len(NUMERIC_FEATURES + TARGET_NAMES)} numeric columns valid",
        })
        LOGGER.info("✅ All numeric columns pass type check")


def _check_target_ranges(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """
    🔧 FIX #5: Validate all 6 target scores are within [0, 100].
    """
    violations: list[str] = []

    for col in TARGET_NAMES:
        if col not in frame.columns:
            continue

        numeric_col = pd.to_numeric(frame[col], errors="coerce")
        col_min     = numeric_col.min()
        col_max     = numeric_col.max()

        if col_min < TARGET_SCORE_MIN or col_max > TARGET_SCORE_MAX:
            violations.append(
                f"{col}: min={col_min:.2f}, max={col_max:.2f}"
            )
            LOGGER.error(
                "🚨 Target '%s' out of range [%.0f, %.0f]: "
                "min=%.2f, max=%.2f",
                col, TARGET_SCORE_MIN, TARGET_SCORE_MAX,
                col_min, col_max,
            )
        else:
            LOGGER.info(
                "✅ Target '%-15s' in range — "
                "min=%.2f, max=%.2f, mean=%.2f, std=%.2f",
                col, col_min, col_max,
                numeric_col.mean(), numeric_col.std(),
            )

    if violations:
        issues.append({
            "check"  : "target_ranges",
            "status" : "fail",
            "details": "; ".join(violations),
        })
    else:
        issues.append({
            "check"  : "target_ranges",
            "status" : "pass",
            "details": f"All {len(TARGET_NAMES)} targets within [0, 100]",
        })


def _check_numeric_sanity(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """
    🔧 FIX #6: Check key numeric features for impossible values
    (negative leverage, win rate > 1, etc.).
    """
    violations: list[str] = []

    for col, (low, high, is_hard) in NUMERIC_SANITY_BOUNDS.items():
        if col not in frame.columns:
            continue

        numeric_col   = pd.to_numeric(frame[col], errors="coerce")
        out_of_bounds = ((numeric_col < low) | (numeric_col > high)).sum()

        if out_of_bounds > 0:
            pct = out_of_bounds / len(frame) * 100
            msg = (
                f"{col}: {out_of_bounds} row(s) ({pct:.1f}%) "
                f"outside [{low}, {high}]"
            )
            violations.append(msg)

            if is_hard:
                LOGGER.error("🚨 Sanity check FAIL — %s", msg)
            else:
                LOGGER.warning("⚠️  Sanity check WARN — %s", msg)

    hard_violations = [
        v for v in violations
        if any(
            v.startswith(col)
            for col, (_, _, hard) in NUMERIC_SANITY_BOUNDS.items()
            if hard
        )
    ]

    if hard_violations:
        issues.append({
            "check"  : "numeric_sanity",
            "status" : "fail",
            "details": "; ".join(hard_violations),
        })
    elif violations:
        issues.append({
            "check"  : "numeric_sanity",
            "status" : "warn",
            "details": "; ".join(violations),
        })
    else:
        issues.append({
            "check"  : "numeric_sanity",
            "status" : "pass",
            "details": f"All {len(NUMERIC_SANITY_BOUNDS)} sanity checks passed",
        })
        LOGGER.info("✅ All numeric sanity checks passed")


def _check_categories(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """Check categorical columns only contain expected values."""
    for column, allowed in EXPECTED_CATEGORIES.items():
        if column not in frame.columns:
            continue

        observed_unexpected = sorted(
            set(frame[column].astype(str)) - set(allowed)
        )

        if observed_unexpected:
            issues.append({
                "check"  : f"{column}_categories",
                "status" : "fail",
                "details": (
                    f"Unexpected values: {', '.join(observed_unexpected)}. "
                    f"Allowed: {', '.join(sorted(allowed))}"
                ),
            })
            LOGGER.error(
                "🚨 Column '%s' has unexpected categories: %s",
                column, observed_unexpected,
            )
        else:
            issues.append({
                "check"  : f"{column}_categories",
                "status" : "pass",
                "details": f"All values in allowed set ({len(allowed)} categories)",
            })
            LOGGER.info(
                "✅ Column '%-25s' categories OK (%d allowed values)",
                column, len(allowed),
            )


def _check_duplicates(
    frame: pd.DataFrame,
    issues: list[dict],
) -> None:
    """
    🔧 FIX #4: Detect duplicate rows early — duplicates in the
    raw dataset cause train/test leakage.
    """
    n_dupes = frame.duplicated().sum()

    if n_dupes > 0:
        pct = n_dupes / len(frame) * 100
        issues.append({
            "check"  : "duplicate_rows",
            "status" : "warn",            # Warn — feature_engineering will drop them
            "details": (
                f"{n_dupes:,} duplicate rows found ({pct:.1f}% of dataset). "
                f"They will be removed in feature_engineering.py."
            ),
        })
        LOGGER.warning(
            "⚠️  %d duplicate rows (%.1f%%) — will be removed before training.",
            n_dupes, pct,
        )
    else:
        issues.append({
            "check"  : "duplicate_rows",
            "status" : "pass",
            "details": "No duplicate rows found",
        })
        LOGGER.info("✅ No duplicate rows")


def _log_dataset_statistics(frame: pd.DataFrame) -> None:
    """
    🔧 FIX #10: Log key dataset statistics to help spot
    data quality issues immediately without opening Excel.
    """
    LOGGER.info("─" * 55)
    LOGGER.info("📊 DATASET STATISTICS")
    LOGGER.info("   Shape     : %d rows × %d cols", *frame.shape)
    LOGGER.info("   Memory    : %.2f MB", frame.memory_usage(deep=True).sum() / 1_048_576)

    LOGGER.info("   Targets:")
    for col in TARGET_NAMES:
        if col in frame.columns:
            s = pd.to_numeric(frame[col], errors="coerce")
            LOGGER.info(
                "     %-15s mean=%6.2f  std=%5.2f  "
                "min=%5.2f  max=%5.2f",
                col, s.mean(), s.std(), s.min(), s.max(),
            )

    LOGGER.info("   Key features:")
    key_features = ["PnL", "Win_Rate_Last10", "Leverage",
                    "Drawdown_Percent", "Risk_Reward_Ratio"]
    for col in key_features:
        if col in frame.columns:
            s = pd.to_numeric(frame[col], errors="coerce")
            LOGGER.info(
                "     %-25s mean=%8.2f  std=%8.2f",
                col, s.mean(), s.std(),
            )
    LOGGER.info("─" * 55)


# ─────────────────────────────────────────────────────────────────
# Main validation entry point
# ─────────────────────────────────────────────────────────────────

def validate_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    """
    Run all validation checks on the raw dataset.

    Returns a report DataFrame.
    Raises ValueError if any hard-fail check fails.
    """
    LOGGER.info("🔍 Starting dataset validation — %d rows × %d cols",
                frame.shape[0], frame.shape[1])

    issues: list[dict] = []

    # ── Run all checks ────────────────────────────────────────────
    _check_columns(frame, issues)
    _check_row_count(frame, issues)           # 🔧 FIX #3: warn not crash
    _check_null_values(frame, issues)
    _check_numeric_types(frame, issues)       # 🔧 FIX #2: per-column try/except
    _check_target_ranges(frame, issues)       # 🔧 FIX #5: [0,100] validation
    _check_numeric_sanity(frame, issues)      # 🔧 FIX #6: impossible values
    _check_categories(frame, issues)
    _check_duplicates(frame, issues)          # 🔧 FIX #4: leakage prevention

    # ── Build report ──────────────────────────────────────────────
    report = pd.DataFrame(issues)

    # ── Save to xlsx ──────────────────────────────────────────────
    write_simple_xlsx(VALIDATION_REPORT_PATH, report, "Validation")
    LOGGER.info("✅ Validation report saved to %s", VALIDATION_REPORT_PATH)

    # ── Summary counts ────────────────────────────────────────────
    passed   = (report["status"] == "pass").sum()
    warnings = (report["status"] == "warn").sum()
    failed   = (report["status"] == "fail").sum()

    LOGGER.info(
        "📋 Validation summary — ✅ Pass: %d | ⚠️ Warn: %d | 🚨 Fail: %d",
        passed, warnings, failed,
    )

    # 🔧 FIX #10: Log dataset statistics
    _log_dataset_statistics(frame)

    # ── Hard fail on any "fail" status ────────────────────────────
    failed_checks = report[report["status"] == "fail"]
    if not failed_checks.empty:
        raise ValueError(
            f"Dataset validation failed with {len(failed_checks)} error(s):\n"
            + "\n".join(
                f"  🚨 [{r['check']}] {r['details']}"
                for _, r in failed_checks.iterrows()
            )
        )

    return report


# ─────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # 🔧 FIX #9: Full summary printout
    raw    = load_dataset()
    report = validate_dataset(raw)

    passed   = (report["status"] == "pass").sum()
    warnings = (report["status"] == "warn").sum()

    print("\n" + "=" * 50)
    print(f"  ✅ Dataset validation complete!")
    print(f"  📁 Report  : {VALIDATION_REPORT_PATH}")
    print(f"  📊 Rows    : {len(raw):,}")
    print(f"  ✅ Passed  : {passed}")
    print(f"  ⚠️  Warnings: {warnings}")
    print("=" * 50)
