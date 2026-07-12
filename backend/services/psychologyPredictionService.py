from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from services.feature_extractor import completed_trades, extract_feature_map
from services.psychologyRepository import (
    get_profile,
    get_rl_state,
    get_trade_analyses,
    save_profile,
    save_rl_state,
    save_trade_analysis,
)
from services.psychology_predictor import OUTPUT_KEYS
from services.reinforcementLearning import update_state
from TraderPsychologyAI.src.config import MODEL_VERSION
from TraderPsychologyAI.src.predict import predict_record

logger = logging.getLogger(__name__)

EXPONENTIAL_WINDOW = 10
EXPONENTIAL_DECAY = 0.72


def _clamp(value: Any, low: float = 0.0, high: float = 100.0) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = 0.0
    return round(max(low, min(high, numeric)), 2)


def _parse_time(value: Any) -> datetime:
    if value in (None, "", "-"):
        return datetime.min
    text = str(value)
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%m/%d/%Y, %I:%M:%S %p",
        "%d/%m/%Y, %I:%M:%S %p",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return datetime.min


def _is_filled(trade: dict[str, Any]) -> bool:
    return str(trade.get("status", "")).lower() == "filled"


def _trade_id(trade: dict[str, Any], index: int) -> str:
    return str(trade.get("id") or trade.get("Trade_ID") or index + 1)


def _chronological_filled(trades: list[dict[str, Any]]) -> list[dict[str, Any]]:
    indexed = [(index, trade) for index, trade in enumerate(trades) if _is_filled(trade)]
    indexed.sort(
        key=lambda pair: (
            _parse_time(pair[1].get("placed")),
            _trade_id(pair[1], pair[0]),
        )
    )
    return [trade for _, trade in indexed]


def _analyzed_trade_ids(analyses: list[dict[str, Any]]) -> set[str]:
    return {
        str(analysis.get("tradeId"))
        for analysis in analyses
        if analysis.get("tradeId") is not None
    }


def _filled_trade_ids(filled: list[dict[str, Any]]) -> list[str]:
    return [_trade_id(trade, index) for index, trade in enumerate(filled)]


def _profile_covers_trades(
    profile: dict[str, Any] | None,
    filled: list[dict[str, Any]],
    analyses: list[dict[str, Any]],
) -> bool:
    if not profile:
        return False

    expected_ids = set(_filled_trade_ids(filled))
    if not expected_ids:
        return False

    return expected_ids.issubset(_analyzed_trade_ids(analyses))


def _validate_factor_keys(prediction: dict[str, Any], label: str) -> None:
    missing = [key for key in OUTPUT_KEYS if key not in prediction]
    if missing:
        raise ValueError(
            f"{label} is missing psychology keys: {missing}. "
            f"Expected all of: {OUTPUT_KEYS}. Received keys: {list(prediction.keys())}"
        )


def _factor_response(rf_prediction: dict[str, Any]) -> dict[str, float]:
    _validate_factor_keys(rf_prediction, "rf_prediction")
    return {key: _clamp(rf_prediction[key]) for key in OUTPUT_KEYS}


def _empty_profile(user_id: int, rl_state: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "userId": user_id,
        "discipline": 0.0,
        "fomo": 0.0,
        "emotional": 0.0,
        "revenge": 0.0,
        "overtrading": 0.0,
        "risk": 0.0,
        "performanceScore": 0.0,
        "psychologyPerformance": 0.0,
        "analyzedTrades": 0,
        "rfPrediction": {},
        "rlInsights": {},
        "rlState": rl_state or {},
        "tradeAnalyses": [],
    }


def _weighted_rf_factors(analyses: list[dict[str, Any]]) -> dict[str, float]:
    """Use the last 10 RF predictions with exponential recency weighting."""
    if not analyses:
        return {key: 0.0 for key in OUTPUT_KEYS}

    window = list(reversed(analyses[:EXPONENTIAL_WINDOW]))
    totals = {key: 0.0 for key in OUTPUT_KEYS}
    weight_sum = 0.0

    for index, analysis in enumerate(window):
        rf_prediction = _factor_response(analysis.get("rfPrediction", {}))
        weight = EXPONENTIAL_DECAY ** (len(window) - index - 1)
        for key in OUTPUT_KEYS:
            totals[key] += rf_prediction[key] * weight
        weight_sum += weight

    return {
        key: _clamp(totals[key] / max(weight_sum, 1e-9))
        for key in OUTPUT_KEYS
    }


def _profile_from_analyses(
    user_id: int,
    analyses: list[dict[str, Any]],
    rl_state: dict[str, Any],
) -> dict[str, Any]:
    """Return exponentially weighted RF factors and independent RL performance."""
    if not analyses:
        logger.error("No psychology analyses available for user_id=%s", user_id)
        return _empty_profile(user_id, rl_state)

    factors = _weighted_rf_factors(analyses)
    previous_factors = _weighted_rf_factors(analyses[1:])
    factor_changes = {
        key: _clamp(factors[key] - previous_factors[key], -100.0, 100.0)
        for key in OUTPUT_KEYS
    }

    latest = analyses[0]
    rl_insights = latest.get("rlInsights", {}) or {}
    performance = _clamp(
        rl_insights.get(
            "psychologyPerformance",
            rl_insights.get("performanceScore", 0.0),
        )
    )
    previous_insights = (analyses[1].get("rlInsights", {}) if len(analyses) > 1 else {}) or {}
    previous_performance = _clamp(
        previous_insights.get(
            "psychologyPerformance",
            previous_insights.get("performanceScore", 0.0),
        )
    )

    return {
        **factors,
        "userId": user_id,
        "analyzedTrades": len(analyses),
        "performanceScore": performance,
        "psychologyPerformance": performance,
        "previousPerformanceScore": previous_performance,
        "previousPsychologyPerformance": previous_performance,
        "performanceChange": _clamp(performance - previous_performance, -100.0, 100.0),
        "previousFactors": previous_factors,
        "factorChanges": factor_changes,
        "rfPrediction": _factor_response(latest.get("rfPrediction", {})),
        "rlInsights": rl_insights,
        "rlState": rl_state,
        "tradeAnalyses": analyses,
        "weighting": {
            "method": "exponential",
            "window": EXPONENTIAL_WINDOW,
            "decay": EXPONENTIAL_DECAY,
        },
    }


def _analysis_record(
    *,
    trade_id: str,
    feature_record: dict[str, Any],
    rf_prediction: dict[str, float],
    rl_insights: dict[str, Any],
) -> dict[str, Any]:
    performance = _clamp(
        rl_insights.get(
            "psychologyPerformance",
            rl_insights.get("performanceScore", 0.0),
        )
    )
    return {
        "tradeId": trade_id,
        "modelVersion": MODEL_VERSION,
        "features": feature_record,
        "rfPrediction": rf_prediction,
        "rlInsights": rl_insights,
        "combinedPrediction": rf_prediction,
        "psychologyPerformance": performance,
        "performanceScore": performance,
    }


def analyze_trade_history(user_id: int, trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Persist exactly one RF/RL update for each new completed trade."""
    filled = _chronological_filled(trades)

    if not filled:
        previous = get_profile(user_id)
        if previous:
            return previous
        raise ValueError("At least one filled trade is required.")

    existing_analyses = get_trade_analyses(user_id)
    existing_profile = get_profile(user_id)
    if _profile_covers_trades(existing_profile, filled, existing_analyses):
        return existing_profile or _profile_from_analyses(
            user_id,
            existing_analyses,
            get_rl_state(user_id) or {},
        )

    rl_state: dict[str, Any] | None = get_rl_state(user_id)
    analyzed_ids = _analyzed_trade_ids(existing_analyses)
    processed = 0
    errors = 0

    for index, trade in enumerate(filled):
        trade_id = _trade_id(trade, index)
        if trade_id in analyzed_ids:
            continue

        try:
            history = filled[: index + 1]
            feature_record = extract_feature_map(history)
            rf_prediction = _factor_response(predict_record(feature_record))
            rl_state, rl_insights = update_state(
                rl_state,
                trade_id,
                feature_record,
                rf_prediction,
            )
            analysis = _analysis_record(
                trade_id=trade_id,
                feature_record=feature_record,
                rf_prediction=rf_prediction,
                rl_insights=rl_insights,
            )

            save_trade_analysis(
                user_id=user_id,
                trade_id=trade_id,
                model_version=MODEL_VERSION,
                features=feature_record,
                rf_prediction=rf_prediction,
                rl_insights=rl_insights,
                combined_prediction=rf_prediction,
            )
            save_rl_state(user_id, rl_state)
            analyzed_ids.add(trade_id)
            processed += 1
            logger.info(
                "[ML_RUNTIME] RF factors + RL performance saved: user_id=%s trade_id=%s factors=%s performance=%.2f",
                user_id,
                trade_id,
                rf_prediction,
                analysis["psychologyPerformance"],
            )
        except Exception as exc:  # noqa: BLE001
            errors += 1
            logger.exception(
                "Psychology analysis failed for user_id=%s trade_id=%s: %s",
                user_id,
                trade_id,
                exc,
            )

    analyses = get_trade_analyses(user_id)
    if not analyses:
        raise RuntimeError(f"Psychology analysis failed for all trades; errors={errors}")

    if processed == 0 and errors > 0 and not get_profile(user_id):
        raise RuntimeError(f"Psychology analysis failed for new trades; errors={errors}")

    profile = _profile_from_analyses(user_id, analyses, rl_state or get_rl_state(user_id) or {})
    save_profile(user_id, profile)
    return profile


def get_or_update_psychology_profile(user_id: int, trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the stored profile unless new completed trades need analysis."""
    filled = _chronological_filled(trades)

    if not filled:
        previous = get_profile(user_id)
        if previous:
            return previous
        raise ValueError("At least one filled trade is required.")

    profile = get_profile(user_id)
    analyses = get_trade_analyses(user_id)
    if _profile_covers_trades(profile, filled, analyses):
        return profile

    return analyze_trade_history(user_id, trades)


def predict_without_persistence(
    trades: list[dict[str, Any]],
    user_id: int | None = None,
) -> dict[str, Any]:
    """Sequential one-shot prediction without database writes."""
    filled = completed_trades(trades)
    if not filled:
        raise ValueError("At least one completed trade is required for psychology prediction.")

    rl_state: dict[str, Any] | None = None
    rf_prediction: dict[str, float] = {}
    rl_insights: dict[str, Any] = {}
    trade_analyses: list[dict[str, Any]] = []

    for index, trade in enumerate(filled):
        trade_id = _trade_id(trade, index)
        history = filled[: index + 1]
        feature_record = extract_feature_map(history)
        rf_prediction = _factor_response(predict_record(feature_record))
        rl_state, rl_insights = update_state(
            rl_state,
            trade_id,
            feature_record,
            rf_prediction,
        )
        trade_analyses.append(
            _analysis_record(
                trade_id=trade_id,
                feature_record=feature_record,
                rf_prediction=rf_prediction,
                rl_insights=rl_insights,
            )
        )

    performance = _clamp(
        rl_insights.get(
            "psychologyPerformance",
            rl_insights.get("performanceScore", 0.0),
        )
    )
    analyses_for_profile = list(reversed(trade_analyses))
    factors = _weighted_rf_factors(analyses_for_profile)
    previous_factors = _weighted_rf_factors(analyses_for_profile[1:])
    previous_insights = (
        analyses_for_profile[1].get("rlInsights", {})
        if len(analyses_for_profile) > 1
        else {}
    ) or {}
    previous_performance = _clamp(
        previous_insights.get(
            "psychologyPerformance",
            previous_insights.get("performanceScore", 0.0),
        )
    )

    return {
        **factors,
        "psychologyPerformance": performance,
        "performance_score": performance,
        "performanceScore": performance,
        "previousPerformanceScore": previous_performance,
        "previousPsychologyPerformance": previous_performance,
        "performanceChange": _clamp(performance - previous_performance, -100.0, 100.0),
        "previousFactors": previous_factors,
        "factorChanges": {
            key: _clamp(factors[key] - previous_factors[key], -100.0, 100.0)
            for key in OUTPUT_KEYS
        },
        "analyzed_trades": len(filled),
        "rf_prediction": rf_prediction,
        "rl_insights": rl_insights,
        "combined_prediction": factors,
        "rl_state": rl_state,
        "trade_analyses": analyses_for_profile,
        "weighting": {
            "method": "exponential",
            "window": EXPONENTIAL_WINDOW,
            "decay": EXPONENTIAL_DECAY,
        },
    }
