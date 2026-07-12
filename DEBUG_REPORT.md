# Debug Report

## Executive Summary

Runtime audit focused on the confirmed integration failures around `/api/trading/protection`, `/api/auth/profile`, frontend API coverage, SQLite persistence, and the ML psychology flow. The current backend route for the reported protection payload no longer reproduces a 500: direct route execution and live HTTP POST both returned 200 for trade `92` with `takeProfit: null` and `stopLoss: null`. The confirmed auth/profile 502 risk was in the frontend development transport layer: `apiFetch` returned the first Vite proxy 5xx response instead of falling back to the configured direct backend URL. The dev runner also printed a stale frontend URL when Vite auto-selected another port.

## Architecture Overview

React runs under Vite and calls service modules in `frontend/src/services`. Those call `apiFetch`, which targets the Vite `/api` proxy in development and can also use `VITE_API_PROXY_TARGET`. FastAPI in `backend/app.py` mounts routers for auth, account, market, trading, journal, psychology, risk management, and heart rate. SQLite persistence is split between `backend/database/trading_app.db` for users/account state and `backend/trading_journal.db` for trades, psychology predictions, profiles, and RL state.

## Runtime Flow

Frontend action flow audited:

`React component -> event handler -> service module -> apiFetch -> HTTP request -> FastAPI route -> service/repository -> SQLite -> response -> React state update`

The main trading terminal follows this path for login/profile refresh, trading state load, buy/sell, manual exit, TP/SL save, risk status, trade journal rendering, and psychology dashboard updates.

## APIs Audited

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/profile`
- `GET /api/market/btc-price`
- `GET /api/journal`
- `GET /api/trading/state`
- `POST /api/trading/buy`
- `POST /api/trading/sell`
- `POST /api/trading/exit`
- `POST /api/trading/protection`
- `GET /api/psychology/latest`
- `POST /api/psychology/predict`
- `GET /api/risk-management/status`
- `POST /api/risk-management/validate-order`

## Files Audited

- `frontend/src/services/apiClient.js`
- `frontend/src/services/authService.js`
- `frontend/src/services/tradeService.js`
- `frontend/src/services/priceService.js`
- `frontend/src/services/psychologyService.js`
- `frontend/src/services/riskManagementService.js`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/pages/TradingTerminal.jsx`
- `frontend/src/components/OrderPanel.jsx`
- `frontend/src/components/TradingJournal.jsx`
- `frontend/src/components/TraderPsychology.jsx`
- `backend/app.py`
- `backend/routes/auth.py`
- `backend/routes/trading.py`
- `backend/routes/journal.py`
- `backend/routes/psychology.py`
- `backend/routes/riskManagement.py`
- `backend/routes/market.py`
- `backend/services/journalRepository.py`
- `backend/services/accountService.py`
- `backend/services/psychologyPredictionService.py`
- `backend/services/riskManagementService.py`
- `backend/services/feature_extractor.py`

## Files Modified

- `frontend/src/services/apiClient.js`
- `scripts/dev.js`
- `package.json`
- `DEBUG_REPORT.md`
- `API_AUDIT.md`
- `FINAL_VERIFICATION.md`

## Issues

### API-001

Severity: High

Root Cause: In development, `apiFetch` returned the first HTTP 5xx response from the Vite proxy. When the proxy produced a 502 for `/api/auth/profile`, the configured direct backend fallback was never attempted.

Affected Files:

- `frontend/src/services/apiClient.js`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/services/authService.js`

Fix Applied: Updated `apiFetch` to detect development proxy failures and continue to the configured backend URL when available.

Verification Performed:

- `GET /api/auth/profile` with `X-User-Id: 4` returned HTTP 200 against live FastAPI.
- Direct `profile(x_user_id="4")` returned serialized user data.
- Root `npm.cmd run build` completed successfully.

### API-002

Severity: Medium

Root Cause: `scripts/dev.js` passed a preferred frontend port to Vite, but if ports `5173` through `5175` were occupied, Vite auto-selected `5176` while the script still printed `Frontend: http://127.0.0.1:5173`.

Affected Files:

- `scripts/dev.js`

Fix Applied: The dev runner now reserves an available frontend port before launching Vite and prints that same port.

Verification Performed:

- Restarted `npm.cmd run dev`.
- Vite printed `http://127.0.0.1:5176/`.
- Script printed `Frontend: http://127.0.0.1:5176`.
- Browser entry URL returned HTTP 200.

### API-003

Severity: Low

Root Cause: The workspace root had no `build` script, so root-level `npm run build` failed even though the frontend package builds correctly.

Affected Files:

- `package.json`

Fix Applied: Added root `build` script that delegates to `frontend`.

Verification Performed:

- `npm.cmd run build` completed successfully from the workspace root.

### TRADE-001

Severity: Previously Reported High, Not Reproduced In Current Runtime

Root Cause: The reported payload for `POST /api/trading/protection` sends `takeProfit: null` and `stopLoss: null`. Current frontend behavior sends null intentionally when TP/SL toggles are off, meaning "clear protection." Current backend Pydantic validation accepts null values and repository persistence stores them as nullable SQLite fields. No current throwing line was found because the direct route and HTTP request returned 200.

Affected Files Audited:

- `frontend/src/components/OrderPanel.jsx`
- `frontend/src/pages/TradingTerminal.jsx`
- `frontend/src/services/tradeService.js`
- `backend/routes/trading.py`
- `backend/services/journalRepository.py`
- `backend/services/accountService.py`

Fix Applied: No backend business logic change was made because the current code path is valid and no crash reproduced. Existing exception handling in `backend/routes/trading.py` continues to convert unexpected errors to a controlled 500 response. The validated contract is: nullable TP/SL is accepted to clear existing protection.

Verification Performed:

- Direct call to `update_protection(ProtectionUpdateRequest(tradeId="92", takeProfit=None, stopLoss=None, currentPrice=64180.02), x_user_id="4")` returned account, trades, open position, psychology, risk management, and updated trade.
- Live HTTP POST to `/api/trading/protection` with the reported payload returned HTTP 200.
- SQLite trade `92` persisted nullable `take_profit` and `stop_loss` values during verification, then original TP/SL values were restored through the same API.

## Remaining Issues

- `pytest` is not installed in either global Python or `backend/venv`, so the backend test suite could not be run.
- `/api/market/btc-price` returned HTTP 502 in this sandbox because the backend could not reach Binance. The user brief says this endpoint is already verified in-browser and not to reinvestigate connectivity, so no market behavior was changed.

## Recommendations

- Install test dependencies in `backend/venv` and run `python -m pytest backend/tests`.
- Add a backend integration test for `/api/trading/protection` with nullable TP/SL.
- Consider adding a non-Binance fallback or cached last price only if market 502 also reproduces in the user's normal runtime.
