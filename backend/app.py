import sys
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import initialize_database
from routes.account import router as account_router
from routes.auth import router as auth_router
from routes.heartRate import router as heart_router
from routes.journal import router as journal_router
from routes.market import router as market_router
from routes.psychology import router as psychology_router
from routes.riskManagement import router as risk_router
from routes.trading import router as trading_router
from services.journalRepository import init_journal_db
from services.psychologyRepository import init_psychology_db
from services.riskManagementService import init_risk_management_db

app = FastAPI(title="Crypto Paper Trading API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1):\d+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    initialize_database()
    init_journal_db()
    init_psychology_db()
    init_risk_management_db()


app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(account_router, prefix="/api/account", tags=["account"])
app.include_router(market_router, prefix="/api/market", tags=["market"])
app.include_router(trading_router, prefix="/api/trading", tags=["trading"])
app.include_router(journal_router, prefix="/api", tags=["journal"])
app.include_router(psychology_router, prefix="/api/psychology", tags=["psychology"])
app.include_router(risk_router, prefix="/api/risk-management", tags=["risk-management"])
app.include_router(heart_router, prefix="/api", tags=["heart-rate"])


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Backend Running"}


@app.get("/report")
def report() -> dict[str, Any]:
    user_db = PROJECT_ROOT / "backend" / "database" / "trading_app.db"
    journal_db = PROJECT_ROOT / "backend" / "trading_journal.db"

    with sqlite3.connect(user_db) as connection:
        user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    with sqlite3.connect(journal_db) as connection:
        trade_count = connection.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        open_trade_count = connection.execute(
            "SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'open'"
        ).fetchone()[0]
        completed_trade_count = connection.execute(
            "SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'filled'"
        ).fetchone()[0]
        psychology_profile_count = connection.execute(
            "SELECT COUNT(*) FROM psychology_profiles"
        ).fetchone()[0]
        psychology_prediction_count = connection.execute(
            "SELECT COUNT(*) FROM psychology_predictions"
        ).fetchone()[0]

    return {
        "success": True,
        "users": user_count,
        "trades": {
            "total": trade_count,
            "open": open_trade_count,
            "completed": completed_trade_count,
        },
        "psychology": {
            "profiles": psychology_profile_count,
            "predictions": psychology_prediction_count,
        },
    }
