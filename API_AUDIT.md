# API Audit

## Frontend API Contracts

| Frontend caller | Backend route | Method | Request | Response | Status |
|---|---:|---:|---|---|---|
| `authService.registerUser` | `/api/auth/register` | POST | JSON `{ username/fullName, email, password }` | `{ success, message, user }` | Match |
| `authService.loginUser` | `/api/auth/login` | POST | JSON `{ email, password }` | `{ success, message, user }` | Match |
| `authService.getUserProfile` | `/api/auth/profile` | GET | Header `X-User-Id` | `{ success, user }` | Match; dev proxy fallback fixed |
| `priceService.getBTCPrice` | `/api/market/btc-price` | GET | None | Binance `{ symbol, price }` | Contract match; sandbox returned external 502 |
| `tradeService.getJournalTrades` | `/api/journal` | GET | Header `X-User-Id` | `Trade[]` | Match |
| `tradeService.getTradingState` | `/api/trading/state` | GET | Header `X-User-Id`, optional `current_price` query | `{ account, trades, openPosition, psychology, riskManagement }` | Match |
| `tradeService.openBackendTrade` | `/api/trading/buy` or `/api/trading/sell` | POST | Header `X-User-Id`, JSON `{ symbol, price, quantity, leverage, takeProfit, stopLoss, accountBalance }` | Trading state plus `trade` | Match |
| `tradeService.closeBackendTrade` | `/api/trading/exit` | POST | Header `X-User-Id`, JSON `{ tradeId, price, exitReason }` | Trading state plus `trade` | Match |
| `tradeService.updateBackendTradeProtection` | `/api/trading/protection` | POST | Header `X-User-Id`, JSON `{ tradeId, takeProfit, stopLoss, currentPrice }` | Trading state plus `trade` | Match; nullable TP/SL verified |
| `psychologyService.predictPsychology` | `/api/psychology/predict` | POST | JSON `{ trades }` | 6 psychology factors plus score, RF/RL details | Match |
| `psychologyService.getLatestPsychology` | `/api/psychology/latest` | GET | Header `X-User-Id` | 6 psychology factors plus score, RF/RL details | Match |
| `riskManagementService.getRiskManagementStatus` | `/api/risk-management/status` | GET | Header `X-User-Id`, `account_balance` query | Risk level, rules, limits, permissions, cooldown | Match |
| `riskManagementService.validateRiskOrder` | `/api/risk-management/validate-order` | POST | Header `X-User-Id`, JSON order/risk fields | Risk validation decision | Match |

## Backend Routes Without Active Frontend Caller

| Route | Method | Notes |
|---|---:|---|
| `/api/account/summary` | GET | Available account summary route; terminal currently uses `/api/trading/state`. |
| `/api/market/candles` | GET | Available market candle route; current chart uses embedded TradingView widget instead. |
| `/api/heart-rate` | GET | Available static heart-rate/emotion route; no current frontend caller found. |
| `/api/psychology/status` | GET | Available model status route; no current frontend caller found. |
| `/api/risk-management/validate-order` | POST | Service exists but current order placement relies on `/api/trading/buy` and `/api/trading/sell`, which call backend validation internally. |

## Contract Mismatches Fixed

- `apiFetch` development fallback now retries direct backend URL after Vite proxy 502/proxy errors.
- Root `npm run build` now maps to the frontend build.
- Dev runner now prints the actual reserved frontend port.

## Missing Endpoints

No missing backend routes were found for the active frontend actions listed in the request. Trade journal writes are intentionally blocked through `PUT /api/journal`; writes go through trading routes.

## Nullable TP/SL Contract

Frontend sends `null` for `takeProfit` or `stopLoss` when the corresponding toggle is off. Backend accepts this as a valid clear operation. SQLite stores the fields as nullable `take_profit` and `stop_loss`.
