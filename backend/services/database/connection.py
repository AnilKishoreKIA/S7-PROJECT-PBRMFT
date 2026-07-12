import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parent / "trading_app.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10.0, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    # Set WAL mode for better concurrency
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def initialize_database():
    with get_db_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                balance REAL NOT NULL DEFAULT 100000,
                initial_balance REAL NOT NULL DEFAULT 100000,
                equity REAL NOT NULL DEFAULT 100000,
                available_balance REAL NOT NULL DEFAULT 100000,
                available_margin REAL NOT NULL DEFAULT 100000,
                used_margin REAL NOT NULL DEFAULT 0,
                realized_pnl REAL NOT NULL DEFAULT 0,
                unrealized_pnl REAL NOT NULL DEFAULT 0,
                total_profit REAL NOT NULL DEFAULT 0,
                total_loss REAL NOT NULL DEFAULT 0,
                win_rate REAL NOT NULL DEFAULT 0,
                number_of_trades INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor = connection.execute("PRAGMA table_info(users)")
        columns = {row[1] for row in cursor.fetchall()}
        migrations = {
            "initial_balance": "ALTER TABLE users ADD COLUMN initial_balance REAL NOT NULL DEFAULT 100000",
            "available_margin": "ALTER TABLE users ADD COLUMN available_margin REAL NOT NULL DEFAULT 100000",
            "total_profit": "ALTER TABLE users ADD COLUMN total_profit REAL NOT NULL DEFAULT 0",
            "total_loss": "ALTER TABLE users ADD COLUMN total_loss REAL NOT NULL DEFAULT 0",
            "win_rate": "ALTER TABLE users ADD COLUMN win_rate REAL NOT NULL DEFAULT 0",
            "number_of_trades": "ALTER TABLE users ADD COLUMN number_of_trades INTEGER NOT NULL DEFAULT 0",
        }
        for column, statement in migrations.items():
            if column not in columns:
                connection.execute(statement)
        connection.commit()
