from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.feature_extractor import extract_feature_map
from services.psychology_schema import FEATURE_NAMES
from TraderPsychologyAI.src.config import MODEL_PATH
from TraderPsychologyAI.src.model_utils import load_metadata
from TraderPsychologyAI.src.predict import get_service, predict_record

OUTPUT_KEYS = ["discipline", "fomo", "emotional", "revenge", "overtrading", "risk"]

_model_error: str | None = None


def _clamp_score(value: Any) -> int:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = 0
    return round(max(0, min(100, numeric)))


def load_model() -> Any | None:
    global _model_error

    if _model_error is not None:
        return None

    try:
        return get_service()
    except Exception as exc:
        _model_error = f"Unable to load psychology model: {exc}"
        return None


def model_status() -> dict[str, Any]:
    service = load_model()
    metadata = {}
    if service is not None:
        metadata = load_metadata()
    return {
        "loaded": service is not None,
        "path": str(MODEL_PATH),
        "error": _model_error,
        "version": metadata.get("version"),
        "feature_count": len(FEATURE_NAMES),   # ✅ surfaces the real expected count
    }


def predict_psychology(trades: list[dict[str, Any]]) -> dict[str, int]:
    service = load_model()
    if service is None:
        raise RuntimeError(_model_error or "Psychology model is not loaded.")

    feature_record = extract_feature_map(trades)

    # ✅ FIX: self-describing guard. Previously this hardcoded the string
    # "41-feature order", which was both misleading (the real count lives in
    # FEATURE_NAMES) and useless for debugging. Now it reports the actual
    # counts and the exact symmetric difference so a mismatch is obvious.
    if list(feature_record) != FEATURE_NAMES:
        diff = set(feature_record) ^ set(FEATURE_NAMES)
        raise RuntimeError(
            f"Runtime feature order/count mismatch. "
            f"Got {len(feature_record)} features, expected {len(FEATURE_NAMES)}. "
            f"Differing keys: {sorted(diff)}. "
            f"Check FEATURE_NAMES in config.py against the keys built in "
            f"feature_extractor.extract_feature_map()."
        )

    prediction = predict_record(feature_record)
    return {key: _clamp_score(prediction[key]) for key in OUTPUT_KEYS}