import json
from typing import Any

from services.journalRepository import get_connection


def _json_default(value: Any) -> Any:
    if hasattr(value, "item"):
        return value.item()
    return str(value)


def encode_json(value: Any) -> str:
    return json.dumps(value, default=_json_default, separators=(",", ":"))


def decode_json(value: str | None, fallback: Any = None) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def init_psychology_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS psychology_predictions (
                user_id INTEGER NOT NULL,
                trade_id TEXT NOT NULL,
                model_version TEXT NOT NULL,
                features_json TEXT NOT NULL,
                rf_prediction_json TEXT NOT NULL,
                rl_insights_json TEXT NOT NULL,
                combined_prediction_json TEXT NOT NULL,
                analyzed_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, trade_id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS psychology_rl_state (
                user_id INTEGER PRIMARY KEY,
                state_json TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS psychology_profiles (
                user_id INTEGER PRIMARY KEY,
                profile_json TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def get_rl_state(user_id: int) -> dict[str, Any] | None:
    init_psychology_db()
    with get_connection() as connection:
        row = connection.execute(
            "SELECT state_json FROM psychology_rl_state WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return decode_json(row["state_json"]) if row else None


def save_rl_state(user_id: int, state: dict[str, Any]) -> None:
    init_psychology_db()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO psychology_rl_state (user_id, state_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, encode_json(state)),
        )
        connection.commit()


def save_trade_analysis(
    *,
    user_id: int,
    trade_id: str,
    model_version: str,
    features: dict[str, Any],
    rf_prediction: dict[str, int],
    rl_insights: dict[str, Any],
    combined_prediction: dict[str, int],
) -> None:
    init_psychology_db()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO psychology_predictions (
                user_id, trade_id, model_version, features_json, rf_prediction_json,
                rl_insights_json, combined_prediction_json, analyzed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, trade_id) DO UPDATE SET
                model_version = excluded.model_version,
                features_json = excluded.features_json,
                rf_prediction_json = excluded.rf_prediction_json,
                rl_insights_json = excluded.rl_insights_json,
                combined_prediction_json = excluded.combined_prediction_json,
                analyzed_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                str(trade_id),
                model_version,
                encode_json(features),
                encode_json(rf_prediction),
                encode_json(rl_insights),
                encode_json(combined_prediction),
            ),
        )
        connection.commit()


def save_profile(user_id: int, profile: dict[str, Any]) -> None:
    init_psychology_db()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO psychology_profiles (user_id, profile_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                profile_json = excluded.profile_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, encode_json(profile)),
        )
        connection.commit()


def get_profile(user_id: int) -> dict[str, Any] | None:
    init_psychology_db()
    with get_connection() as connection:
        row = connection.execute(
            "SELECT profile_json FROM psychology_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return decode_json(row["profile_json"]) if row else None


def get_trade_analyses(user_id: int) -> list[dict[str, Any]]:
    init_psychology_db()
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM psychology_predictions
            WHERE user_id = ?
            ORDER BY
                CASE WHEN trade_id GLOB '[0-9]*' THEN CAST(trade_id AS INTEGER) ELSE 0 END DESC,
                analyzed_at DESC
            """,
            (user_id,),
        ).fetchall()

    return [
        {
            "tradeId": row["trade_id"],
            "modelVersion": row["model_version"],
            "features": decode_json(row["features_json"], {}),
            "rfPrediction": decode_json(row["rf_prediction_json"], {}),
            "rlInsights": decode_json(row["rl_insights_json"], {}),
            "combinedPrediction": decode_json(row["combined_prediction_json"], {}),
            "analyzedAt": row["analyzed_at"],
        }
        for row in rows
    ]


def clear_user_psychology(user_id: int) -> None:
    init_psychology_db()
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM psychology_predictions WHERE user_id = ?",
            (user_id,),
        )
        connection.execute(
            "DELETE FROM psychology_rl_state WHERE user_id = ?",
            (user_id,),
        )
        connection.execute(
            "DELETE FROM psychology_profiles WHERE user_id = ?",
            (user_id,),
        )
        connection.commit()
