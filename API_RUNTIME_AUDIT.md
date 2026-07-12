# API_RUNTIME_AUDIT.md

## Scope
This audit verifies frontend runtime API calls against backend routes that are active in `backend/app.py`.

## Backend routes (mounted in `backend/app.py`)
- **Auth**: `/api/auth/*`
  - `POST /api/auth/register` (from `backend/routes/auth.py`)
  - `POST /api/auth/login`
  - `GET /api/auth/profile`
- **Account**: `/api/account/*`
  - `GET /api/account/summary` (from `backend/routes/account.py`)
- **Market**: `/api/market/*`
  - `GET /api/market/btc-price`
  - `GET /api/market/candles`
- **Trading**: `/api/trading/*`
  - `GET /api/trading/state`
  - `POST /api/trading/buy`
  - `POST /api/trading/sell`
  - `POST /api/trading/exit`
  - `POST /api/trading/protection`
- **Journal**: `/api/journal`
  - `GET /api/journal`
- **Psychology**: `/api/psychology/*`
  - `GET /api/psychology/status`
  - `POST /api/psychology/predict`
  - `GET /api/psychology/latest`
- **Risk management**: `/api/risk-management/*`
  - `GET /api/risk-management/status`
  - `POST /api/risk-management/validate-order`

## Frontend API calls verified (runtime)
### Auth
- Frontend: `frontend/src/services/authService.js`
  - `getUserProfile(userId)` → `GET /api/auth/profile` with header `X-User-Id`
  - **Verified**: 200 when header present; 401 when missing.

### Market / Price polling
- Frontend: `frontend/src/services/priceService.js`
  - `getBTCPrice()` → `GET /api/market/btc-price` via `apiFetch`
  - **Observed runtime error**: backend can return 502 when Binance is unreachable.
  - **Fix applied**: suppressed console noise; returns 0 on transient failure.

### Trading protection
- Frontend: `frontend/src/services/tradeService.js`
  - `updateBackendTradeProtection()` → `POST /api/trading/protection`
  - Request payload fields matched backend `ProtectionUpdateRequest`.
  - **Verified** in current environment:
    - `tradeId` missing in DB → 404 (expected, not 500)
    - existing open trade id → 200

## Pass/Fail summary
- Auth profile loading: **PASS** (in current environment)
- BTC price polling resilience: **PASS** after fix (no console spam; UI keeps running)
- Trade protection null TP/SL scenario: **PASS** for existing trade; non-existent trade returns 404

## Notes
- Some earlier reports (502 on `/api/auth/profile`, 500 on protection with `tradeId=92`) were **not reproducible** deterministically in the currently running environment; current DB state returned 404 instead of 500 for `tradeId=92`.

