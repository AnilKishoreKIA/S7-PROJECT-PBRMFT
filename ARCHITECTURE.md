# Project Architecture

## Project Overview

This repository implements a crypto paper-trading terminal with an AI-driven Trader Psychology service. The backend (FastAPI) is authoritative for account state, trade journal, psychology predictions and risk management. The frontend (React + Vite) is a single-page application that consumes backend APIs and presents live trading and psychology information.

Key concepts:
- Backend is the single source of truth for score, EMA, trader level, cooldowns and permissions.
- Completed trades are analyzed with a Random Forest model and RL insights; the resulting performance score feeds the EMA-based risk engine.

---

## Quick Start (development)

- Install backend requirements:

```bash
pip install -r backend/requirements.txt
```

- Start backend (FastAPI + uvicorn):

```bash
python -m uvicorn app:app --app-dir backend --host 127.0.0.1 --port 8001
```

- Frontend:

```bash
cd frontend
npm install
npm run dev:vite
# open http://127.0.0.1:5173
```

- Dev helper (starts both): `node scripts/dev.js` from repo root.

---

## High-level Architecture

Frontend (React + Vite) ↔ FastAPI backend ↔ SQLite persistence ↔ ML components (`TraderPsychologyAI`).

User actions (buy/sell/exit) → backend trading routes → journal write → psychology prediction (RF + RL) → update `psychology_profiles` → append `performanceScore` to score history → recalc EMA → risk state persisted → frontend reads `/api/risk-management/status` or `/api/trading/state` to render UI.

---

## Project Layout (selected)

- backend/
  - app.py — FastAPI app entry and router registration
  - routes/ — REST endpoints (auth, account, trading, psychology, riskManagement, journal, market, heartRate)
  - services/ — business logic: `journalRepository`, `feature_extractor`, `psychologyPredictionService`, `riskManagementService`, `tradeEngine`, `accountService`, utilities
  - trading_journal.db — SQLite database created at runtime
- frontend/
  - src/ — React app: `App.jsx`, pages, components, services, context
  - package.json — scripts & dependencies (Vite, React)
- TraderPsychologyAI/
  - src/ — training and inference utilities, `common_utils.py` for parity
  - models/ — trained model artifacts and metadata
- scripts/ — developer diagnostics and migration helpers

---

## Major Components

- Trade Engine: create and complete trades, return trade objects (persisted by journal repo).
- Journal Repository: SQLite access, schema initialization, indices, `get_all_trades`, `append_trade`, `update_trade`.
- Psychology Predictor: runtime feature extraction → Random Forest inference + RL insights → persist per-trade predictions → update profile.
- Risk Management Service: maintains `risk_management_state`, computes EMA, determines trader level, builds permissions/restrictions, validates orders and suggests TP/SL where configured.

---

## APIs (major)

- `POST /api/trading/buy` — place validated buy; returns updated state.
- `POST /api/trading/sell` — place validated sell.
- `POST /api/trading/exit` — complete trade; triggers psychology update and risk evaluation.
- `GET /api/trading/state` — returns account, trades, openPosition, psychology, riskManagement.
- `GET /api/risk-management/status` — authoritative risk state (currentEma, overallScore, traderLevel, permissions).
- `POST /api/risk-management/validate-order` — pre-flight validation for UI.
- `GET /api/journal` — fetch user trades.
- `POST /api/psychology/predict` — run prediction on provided trades (no persistence).

Each endpoint is defined under `backend/routes/` and delegates to services in `backend/services/`.

---

## Database

- Type: SQLite (`backend/trading_journal.db`)
- Major tables:
  - `trades` — trade journal
  - `psychology_predictions` — per-trade features & model outputs
  - `psychology_profiles` — aggregated per-user profile
  - `psychology_rl_state` — stored RL state per user
  - `risk_management_state` — per-user risk progress and settings
- Indices: `idx_trades_user_id`, `idx_trades_user_order_id`, `idx_psychology_predictions_user_trade`.

Note: WAL mode enabled for better concurrency.

---

## Machine Learning

- Training code and feature engineering live under `TraderPsychologyAI/src/`.
- Trained RandomForest model artifacts are under `TraderPsychologyAI/models/`.
- Runtime feature extraction in `backend/services/feature_extractor.py` imports canonical functions from `TraderPsychologyAI/src/common_utils.py` to guarantee training↔inference parity.
- Reinforcement Learning logic is present in backend services and its state is persisted in the DB.

---

## Risk Management (concise)

- EMA: computed over last N samples (default 10) with alpha = 2/(N+1).
- Levels and thresholds are defined in `backend/services/riskManagementConfig.py`.
- `riskManagementService` exposes `risk_status()` and `validate_order()` and persists state in `risk_management_state`.
- Backend is authoritative; frontend only displays normalized fields from the backend.

---

## Development notes & recommendations

- Authentication is development-friendly (`X-User-Id` header); replace with secure session/JWT for production.
- Consider migrating SQLite → PostgreSQL for production and add migrations (Alembic).
- Add Dockerfile / docker-compose and CI (tests + E2E) for reliable deployment and testing.

---

## Diagram (text)

Frontend (React) → FastAPI Backend → Services (trade/journal/psychology/risk) → SQLite

---

For more details, see `backend/services/riskManagementService.py`, `backend/services/journalRepository.py`, `TraderPsychologyAI/src/feature_engineering.py` and `frontend/src/services/riskManagementService.js`.
