import json
import logging
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parents[1] / "trading_journal.db"

logger = logging.getLogger(__name__)


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def init_journal_db():
    with get_connection() as connection:
        _ensure_trade_table(connection)
        _ensure_psychology_tables(connection)

        cursor = connection.execute("PRAGMA table_info(trades)")
        columns = {row[1] for row in cursor.fetchall()}

        if "user_id" not in columns:
            connection.execute("ALTER TABLE trades ADD COLUMN user_id INTEGER")

        if "risk_reward_ratio" not in columns:
            connection.execute("ALTER TABLE trades ADD COLUMN risk_reward_ratio REAL")

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_trades_user_id
            ON trades(user_id)
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_trades_user_order_id
            ON trades(user_id, id)
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_psychology_predictions_user_trade
            ON psychology_predictions(user_id, trade_id)
            """
        )
        connection.commit()


def _ensure_trade_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS trades (
            journal_id INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT NOT NULL,
            user_id INTEGER,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            qty REAL NOT NULL,
            leverage REAL,
            take_profit REAL,
            stop_loss REAL,
            fill REAL,
            status TEXT NOT NULL,
            pnl REAL DEFAULT 0,
            placed TEXT,
            closed TEXT,
            exit_reason TEXT,
            risk_reward_ratio REAL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor = connection.execute("PRAGMA table_info(trades)")
    columns = {row[1]: row for row in cursor.fetchall()}
    id_is_primary_key = bool(columns.get("id") and columns["id"][5])

    if not id_is_primary_key:
        return

    if "user_id" not in columns:
        connection.execute("ALTER TABLE trades ADD COLUMN user_id INTEGER")

    connection.execute("ALTER TABLE trades RENAME TO trades_legacy")
    connection.execute(
        """
        CREATE TABLE trades (
            journal_id INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT NOT NULL,
            user_id INTEGER,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            qty REAL NOT NULL,
            leverage REAL,
            take_profit REAL,
            stop_loss REAL,
            fill REAL,
            status TEXT NOT NULL,
            pnl REAL DEFAULT 0,
            placed TEXT,
            closed TEXT,
            exit_reason TEXT,
            risk_reward_ratio REAL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        """
        INSERT OR IGNORE INTO trades (
            id, user_id, symbol, side, qty, leverage, take_profit, stop_loss, fill,
            status, pnl, placed, closed, exit_reason, risk_reward_ratio, updated_at
        )
        SELECT
            id, user_id, symbol, side, qty, leverage, take_profit, stop_loss, fill,
            status, pnl, placed, closed, exit_reason, NULL, updated_at
        FROM trades_legacy
        """
    )
    connection.execute("DROP TABLE trades_legacy")


def _ensure_psychology_tables(connection):
    """
    Critical fix:
    get_all_trades() LEFT JOINs psychology_predictions.
    On a fresh app start/refresh, psychology tables may not exist yet unless
    psychologyRepository.init_psychology_db() already ran. That made /api/journal
    fail and the frontend loaded no open trade.
    """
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


def _nullable_number(value):
    if value in (None, "", "-"):
        return None
    try:
        parsed = float(value)
        return parsed if parsed == parsed else None
    except (TypeError, ValueError):
        return None


def _display_number(value):
    return "-" if value is None else value


from services.encoding import decode_json as _decode_json_raw

def _decode_json(value):
    # wrapper keeps existing behavior for None values
    if value is None or value == "":
        return None
    return _decode_json_raw(value)


def _normalize_status(value: Any) -> str:
    status = str(value or "open").strip().lower()
    if status not in {"open", "filled", "rejected"}:
        return "open"
    return status


def _normalize_side(value: Any) -> str:
    side = str(value or "buy").strip().lower()
    return "sell" if side == "sell" else "buy"


def row_to_trade(row):
    keys = set(row.keys())
    trade = {
        "id": row["id"],
        "symbol": row["symbol"],
        "side": row["side"],
        "qty": row["qty"],
        "quantity": row["qty"],
        "leverage": row["leverage"],
        "takeProfit": _display_number(row["take_profit"]),
        "stopLoss": _display_number(row["stop_loss"]),
        "fill": row["fill"],
        "status": row["status"],
        "pnl": row["pnl"] or 0,
        "placed": row["placed"] or "-",
        "closed": row["closed"] or "-",
        "exitReason": row["exit_reason"],
    }

    if "risk_reward_ratio" in keys:
        trade["riskRewardRatio"] = _nullable_number(row["risk_reward_ratio"])

    if "features_json" in keys and row["features_json"]:
        trade["psychologyFeatures"] = _decode_json(row["features_json"]) or {}
        trade["rfPrediction"] = _decode_json(row["rf_prediction_json"]) or {}
        trade["rlInsights"] = _decode_json(row["rl_insights_json"]) or {}
        trade["psychology"] = _decode_json(row["combined_prediction_json"]) or {}
        trade["psychologyAnalyzedAt"] = row["analyzed_at"]

    return trade


def get_all_trades(user_id: int):
    init_journal_db()
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                trades.*,
                psychology_predictions.features_json,
                psychology_predictions.rf_prediction_json,
                psychology_predictions.rl_insights_json,
                psychology_predictions.combined_prediction_json,
                psychology_predictions.analyzed_at
            FROM trades
            LEFT JOIN psychology_predictions
                ON psychology_predictions.user_id = trades.user_id
                AND psychology_predictions.trade_id = trades.id
            WHERE trades.user_id = ?
            ORDER BY
                CASE
                    WHEN trades.id GLOB '[0-9]*'
                    THEN CAST(trades.id AS INTEGER)
                    ELSE 0
                END DESC,
                trades.placed DESC,
                trades.updated_at DESC
            """,
            (user_id,),
        ).fetchall()

    return [row_to_trade(row) for row in rows]


def _normalized_trade_tuple(user_id: int, trade: dict[str, Any]):
    trade_id = trade.get("id")
    if trade_id in (None, ""):
        raise ValueError("Trade id is required.")

    status = _normalize_status(trade.get("status", "open"))

    return (
        str(trade_id),
        user_id,
        trade.get("symbol") or "BTCUSDT",
        _normalize_side(trade.get("side")),
        _nullable_number(trade.get("qty", trade.get("quantity", 0))) or 0,
        _nullable_number(trade.get("leverage")),
        _nullable_number(trade.get("takeProfit")),
        _nullable_number(trade.get("stopLoss")),
        _nullable_number(trade.get("fill")),
        status,
        _nullable_number(trade.get("pnl")) or 0,
        trade.get("placed") or "-",
        trade.get("closed") or "-",
        trade.get("exitReason"),
        _nullable_number(trade.get("riskRewardRatio")),
    )


def upsert_trades(user_id: int, trades: list[dict[str, Any]]):
    init_journal_db()

    with get_connection() as connection:
        for trade in trades:
            incoming = _normalized_trade_tuple(user_id, trade)

            connection.execute(
                """
                INSERT INTO trades (
                    id, user_id, symbol, side, qty, leverage, take_profit, stop_loss, fill,
                    status, pnl, placed, closed, exit_reason, risk_reward_ratio, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, id) DO UPDATE SET
                    symbol = excluded.symbol,
                    side = excluded.side,
                    qty = excluded.qty,
                    leverage = excluded.leverage,
                    take_profit = excluded.take_profit,
                    stop_loss = excluded.stop_loss,
                    fill = excluded.fill,
                    status = CASE
                        WHEN trades.status = 'filled' AND excluded.status = 'open'
                        THEN trades.status
                        ELSE excluded.status
                    END,
                    pnl = CASE
                        WHEN trades.status = 'filled' AND excluded.status = 'open'
                        THEN trades.pnl
                        ELSE excluded.pnl
                    END,
                    placed = CASE
                        WHEN trades.placed IS NOT NULL AND trades.placed != '-'
                        THEN trades.placed
                        ELSE excluded.placed
                    END,
                    closed = CASE
                        WHEN trades.status = 'filled' AND excluded.status = 'open'
                        THEN trades.closed
                        ELSE excluded.closed
                    END,
                    exit_reason = CASE
                        WHEN trades.status = 'filled' AND excluded.status = 'open'
                        THEN trades.exit_reason
                        ELSE excluded.exit_reason
                    END,
                    risk_reward_ratio = excluded.risk_reward_ratio,
                    updated_at = CURRENT_TIMESTAMP
                """,
                incoming,
            )

            logger.info(
                "[ML_RUNTIME] Trade Journal updated: user_id=%s, trade_id=%s, status=%s",
                user_id,
                trade.get("id"),
                trade.get("status", "open"),
            )

        connection.commit()

    return get_all_trades(user_id)


def replace_all_trades(user_id: int, trades):
    return upsert_trades(user_id, trades)


def append_trade(user_id: int, trade: dict[str, Any]):
    return upsert_trades(user_id, [trade])


def update_trade(user_id: int, trade: dict[str, Any]):
    return upsert_trades(user_id, [trade])