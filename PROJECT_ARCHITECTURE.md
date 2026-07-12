# S7 Project Architecture

## Overview

S7 Project is a full-stack crypto paper trading application that combines a React frontend, a FastAPI backend, and a Python-based trader psychology AI pipeline. The system lets users log in, place simulated trades, review trade history, and receive psychology/risk insights based on their trading behavior.

## High-Level Architecture

```mermaid
flowchart LR
    User[User] --> UI[React Frontend]
    UI --> API[FastAPI Backend]
    API --> DB[(SQLite Databases)]
    API --> ML[Trader Psychology AI]
    API --> Market[Binance Market Data]
    ML --> API
    Market --> API
```

## Tech Stack

- Frontend: React 19, Vite, React Router, lightweight charts
- Backend: FastAPI, Python, SQLite
- AI/ML: scikit-learn, RandomForest, reinforcement-learning style scoring logic
- External data: Binance API for market prices and candles

## Project Structure

```text
S7 PROJECT/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── database/
│   │   └── connection.py
│   ├── models/
│   │   └── user.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── heartRate.py
│   │   ├── journal.py
│   │   ├── market.py
│   │   ├── psychology.py
│   │   ├── riskManagement.py
│   │   └── trading.py
│   ├── services/
│   │   ├── binanceService.py
│   │   ├── capitalAllocator.py
│   │   ├── feature_extractor.py
│   │   ├── heartRateAnalyzer.py
│   │   ├── journalRepository.py
│   │   ├── mlPredictor.py
│   │   ├── psychologyEngine.py
│   │   ├── psychologyRepository.py
│   │   ├── psychology_predictor.py
│   │   ├── psychologyPredictionService.py
│   │   ├── psychology_schema.py
│   │   ├── reinforcementLearning.py
│   │   ├── riskManagementConfig.py
│   │   ├── riskManagementService.py
│   │   ├── tradeEngine.py
│   │   └── view_trades.py
│   └── tests/
│       ├── test_feature_extractor.py
│       ├── test_psychology_prediction_service.py
│       └── test_risk_management_service.py
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── OrderPanel.jsx
│   │   │   ├── ProtectedRoute.jsx
│   │   │   ├── PublicRoute.jsx
│   │   │   ├── TraderPsychology.jsx
│   │   │   ├── TradingJournal.jsx
│   │   │   └── TradingViewChart.jsx
│   │   ├── context/
│   │   │   └── AuthContext.jsx
│   │   ├── hooks/
│   │   │   └── useAuth.js
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Signup.jsx
│   │   │   └── TradingTerminal.jsx
│   │   ├── services/
│   │   │   ├── apiClient.js
│   │   │   ├── authService.js
│   │   │   ├── priceService.js
│   │   │   ├── psychologyService.js
│   │   │   ├── riskManagementService.js
│   │   │   └── tradeService.js
│   │   └── utils/
│   │       └── tradingCalculations.js
├── TraderPsychologyAI/
│   ├── data/
│   │   ├── processed/
│   │   └── raw/
│   ├── models/
│   ├── reports/
│   └── src/
│       ├── config.py
│       ├── evaluate.py
│       ├── feature_engineering.py
│       ├── model_utils.py
│       ├── predict.py
│       ├── preprocess.py
│       ├── reporting.py
│       ├── train.py
│       └── validate_dataset.py
├── scripts/
│   └── dev.js
└── PROJECT_ARCHITECTURE.md
```

## Frontend Architecture

### Main entry points

- [frontend/src/App.jsx](frontend/src/App.jsx): defines the router and wraps the app with authentication state.
- [frontend/src/pages/TradingTerminal.jsx](frontend/src/pages/TradingTerminal.jsx): main dashboard for charting, orders, journal, and psychology insights.
- [frontend/src/pages/Login.jsx](frontend/src/pages/Login.jsx) and [frontend/src/pages/Signup.jsx](frontend/src/pages/Signup.jsx): authentication screens.

### UI responsibilities

- Trading terminal renders the live trading experience.
- Order panel collects order details such as side, quantity, leverage, and protection levels.
- Trading journal shows completed and open trades.
- Trader psychology panel displays the latest model-based psychological assessment.

### Frontend data flow

1. The UI calls backend APIs through service modules.
2. Auth state is shared through the context layer.
3. Trading data is persisted and later used for psychology analysis.

## Backend Architecture

### API layer

The backend is organized around FastAPI routers:

- [backend/routes/auth.py](backend/routes/auth.py): login, registration, and profile operations.
- [backend/routes/trading.py](backend/routes/trading.py): buy/sell/exit trade operations.
- [backend/routes/journal.py](backend/routes/journal.py): trade journal read/write persistence.
- [backend/routes/psychology.py](backend/routes/psychology.py): psychology scoring and model status.
- [backend/routes/riskManagement.py](backend/routes/riskManagement.py): risk status and order validation.
- [backend/routes/market.py](backend/routes/market.py): market price and candle retrieval.

### Service layer

- [backend/services/tradeEngine.py](backend/services/tradeEngine.py): core trade execution logic.
- [backend/services/feature_extractor.py](backend/services/feature_extractor.py): converts trade history into ML feature vectors.
- [backend/services/psychology_predictor.py](backend/services/psychology_predictor.py): loads and runs the psychology model.
- [backend/services/psychologyPredictionService.py](backend/services/psychologyPredictionService.py): coordinates prediction flow.
- [backend/services/riskManagementService.py](backend/services/riskManagementService.py): evaluates current trader risk status and validates orders.
- [backend/services/riskManagementConfig.py](backend/services/riskManagementConfig.py): centralizes the active risk rules.

### Data layer

- SQLite is used for persistent application data.
- User and trading state are stored through repository modules.
- Trade history is used both for UI display and for AI inference.

## Risk Management Design

The current risk engine is driven by the Overall Psychology Score and a configuration-based risk model.

### Current risk levels

- High Risk: score 0–39
- Moderate: score 40–74
- Disciplined: score 75–100

### Current rules

- Leverage access changes by level.
- Capital allocation percentage changes by level.
- Risk per trade percentage changes by level.
- Protection requirements like stop loss and take profit are level-based.
- Cooldowns are applied after completed trades.
- Progression depends on score and consecutive clean trades.

## AI and ML Flow

1. The system collects a user’s completed trades.
2. Feature extraction converts the trade history into a structured input vector.
3. The prediction service runs ML inference for psychology scoring.
4. The results are returned to the UI and may also influence the risk engine.

## Runtime Flow

### Authentication flow

1. User submits credentials from the login or signup page.
2. The frontend calls the auth endpoints.
3. The backend validates the user and returns a session object.
4. The UI stores the user state and protects the terminal route.

### Trading flow

1. The user opens the terminal and submits an order.
2. The frontend sends the order to the backend.
3. The backend validates the request and applies risk-management checks.
4. A trade is created or rejected based on the current rules.
5. Completed trades are persisted and used for later analysis.

## Notes on the Current Implementation

- The application is currently a simulation-oriented trading platform rather than a live broker integration.
- The frontend and backend are loosely coupled through HTTP APIs.
- Risk management and psychology analysis are implemented as separate but related services.
- The project is already structured for future growth, including more advanced ML models and richer risk controls.

  - Cross-validation mean/std
  - Training time
  - Data split info
- **Called By**: 
  - `src.train`
- **Output**: Metrics JSON, feature importance CSV

#### **src/model_utils.py**
- **Purpose**: Model I/O operations
- **Responsibilities**:
  - Save/load pickled models
  - Save/load metadata
  - Save feature column order
- **Key Functions**:
  - `save_model(model, path)` - Pickle model to disk
  - `load_metadata(path)` - Load model version/info
  - `save_feature_columns()` - Save feature order
- **Called By**: 
  - `src.train` (save after training)
  - `src.predict` (load at runtime)

#### **src/config.py**
- **Purpose**: ML configuration constants
- **Exports**:
  - `MODEL_PATH` - Location of trained model
  - `FEATURE_NAMES` - 42 feature names in order
  - `TARGET_NAMES` - 6 psychology targets
  - `NUMERIC_FEATURES` - List of numeric feature columns
  - `CATEGORICAL_FEATURES` - List of categorical columns
  - `RANDOM_STATE` - Seed for reproducibility
  - `TEST_SIZE` - Test/train split ratio
  - `MODEL_VERSION` - Current model version
- **Called By**: 
  - All other ML modules
  - `backend.services.psychology_schema`

#### **data/raw/trader_psychology_dataset_10000.csv**
- **Purpose**: Raw training data
- **Content**: 10,000 real/simulated trades with:
  - 42 features (trade metrics, behavioral patterns)
  - 6 targets (psychology scores 0-100 each)
- **Schema**: CSV with headers (FEATURE_NAMES + TARGET_NAMES)
- **Used By**: Training pipeline

#### **models/model_metadata.json**
- **Purpose**: Model version and training info
- **Content**: Model version, training date, dataset stats
- **Example**:
  ```json
  {
    "version": "1.0",
    "trained_at": "2024-01-15T10:30:00Z",
    "dataset_size": 10000,
    "test_size": 0.2
  }
  ```

#### **reports/training_metrics.json**
- **Purpose**: Training performance metrics
- **Content**:
  - R² scores for each target
  - Cross-validation scores
  - Training time
  - Data split details
- **Used By**: Model evaluation and monitoring

#### **reports/feature_importance.csv**
- **Purpose**: Feature importance rankings
- **Content**: Feature name, importance score (0-1)
- **Shows**: Which features are most predictive of psychology scores

---

## 3. COMPLETE FRONTEND DATA FLOW

```
┌─────────────────────────────────────────────────────────────────────┐
│                     FRONTEND DATA FLOW                              │
└─────────────────────────────────────────────────────────────────────┘

START
  │
  ├──→ Browser loads index.html
  │      │
  │      └──→ main.jsx renders App.jsx into #root
  │             │
  │             └──→ App.jsx sets up Router + AuthProvider
  │
  ├──→ PUBLIC ROUTES (Unauthenticated)
  │    │
  │    ├──→ "/" (Login.jsx)
  │    │    │
  │    │    ├─ User enters email + password
  │    │    ├─ Form submits → useAuth().login()
  │    │    ├─ login() calls authService.loginUser()
  │    │    ├─ authService.loginUser() → POST /api/auth/login
  │    │    │  │
  │    │    │  └─ Backend: Check password hash, return user object
  │    │    │
  │    │    ├─ User persisted to localStorage via AuthContext.persistUser()
  │    │    ├─ AuthContext state updates
  │    │    └─ Redirect to /terminal
  │    │
  │    └──→ "/signup" (Signup.jsx)
  │         │
  │         ├─ User enters email + password + username
  │         ├─ Form submits → useAuth().signup()
  │         ├─ signup() calls authService.signup()
  │         ├─ authService.signup() → POST /api/auth/register
  │         │  │
  │         │  └─ Backend: Hash password, create user, return user object
  │         │
  │         ├─ User persisted to localStorage
  │         └─ Redirect to /terminal (or back to login)
  │
  └──→ PROTECTED ROUTES (Authenticated)
       │
       └──→ "/terminal" (TradingTerminal.jsx)
            │
            ├─ ProtectedRoute checks: user exists? YES → render
            │
            ├─ TradingTerminal initializes state:
            │  ├─ trades[] (local state)
            │  ├─ prices (real-time)
            │  ├─ position (current open trade)
            │  ├─ psychology (prediction)
            │
            ├─ useEffect() on mount:
            │  │
            │  ├─ subscribeBTCPrice(priceService.js)
            │  │  │
            │  │  ├─ WebSocket connection opens
            │  │  ├─ Real-time BTC price updates
            │  │  └─ Callback updates state → TradingViewChart re-renders
            │  │
            │  └─ getJournalTrades(userId)
            │     │
            │     ├─ tradeService.getJournalTrades()
            │     ├─ → GET /api/journal (header: X-User-Id)
            │     │
            │     └─ Backend returns trades from database
            │        └─ State updates → TradingJournal re-renders
            │
            ├─ USER SUBMITS BUY ORDER
            │  │
            │  ├─ OrderPanel.jsx:
            │  │  ├─ User enters: quantity, leverage, TP, SL
            │  │  ├─ buildOrderPreview() calculates margin, trade value
            │  │  ├─ User clicks "BUY"
            │  │  └─ Callback fires to parent TradingTerminal
            │  │
            │  ├─ TradingTerminal.handleBuyOrder():
            │  │  ├─ Create trade object in local state
            │  │  ├─ Add to trades[] array
            │  │  ├─ Update position state
            │  │  └─ TradingJournal re-renders (shows new trade)
            │  │
            │  └─ saveJournalTrades(trades, userId)
            │     │
            │     ├─ tradeService.saveJournalTrades()
            │     ├─ → PUT /api/journal (header: X-User-Id)
            │     │  │
            │     │  └─ Backend:
            │     │     ├─ journalRepository.upsert_trades()
            │     │     ├─ psychologyService.analyze_trade_history()
            │     │     │  │
            │     │     │  ├─ feature_extractor.extract_feature_map()
            │     │     │  │  └─ Convert trades to 42 features
            │     │     │  │
            │     │     │  ├─ psychology_predictor.predict_psychology()
            │     │     │  │  │
            │     │     │  │  ├─ Load RandomForest model
            │     │     │  │  ├─ Run inference on features
            │     │     │  │  └─ Return 6 psychology scores
            │     │     │  │
            │     │     │  └─ reinforcementLearning.update_state()
            │     │     │     └─ Update RL behavioral tracking
            │     │     │
            │     │     └─ psychologyRepository.save_profile()
            │     │        └─ Save psychology scores to DB
            │     │
            │     └─ tradeService returns updated trades from DB
            │        └─ State updates
            │
            ├─ USER CLICKS PSYCHOLOGY TAB
            │  │
            │  ├─ TraderPsychology.jsx renders
            │  ├─ Shows psychology scores from state
            │  │  (loaded from predict_without_persistence())
            │  │
            │  └─ Display:
            │     ├─ Discipline score (0-100)
            │     ├─ FOMO score (0-100)
            │     ├─ Emotional score (0-100)
            │     ├─ Revenge trading score (0-100)
            │     ├─ Overtrading score (0-100)
            │     ├─ Risk management score (0-100)
            │     └─ Overall performance score
            │
            ├─ USER CLOSES A TRADE
            │  │
            │  ├─ TradingJournal: User clicks close button on trade
            │  ├─ TradingTerminal.handleCloseTrade():
            │  │  ├─ Calculate realized PnL
            │  │  │  └─ calculateRealizedPnl() = (exit_price - entry_price) × qty × direction
            │  │  │
            │  │  ├─ Update trade status to "closed"
            │  │  ├─ Add exitReason and closed timestamp
            │  │  └─ Remove from position, update balance
            │  │
            │  └─ saveJournalTrades() again
            │     └─ Same flow as above (save → analyze → predict psychology)
            │
            └─ USER LOGOUT
               │
               ├─ useAuth().logout()
               ├─ AuthContext.persistUser(null)
               ├─ localStorage.removeItem("crypto-paper-trader-user")
               └─ Redirect to "/" (Login)
```

---

## 4. COMPLETE BACKEND API FLOW

```
┌─────────────────────────────────────────────────────────────────────┐
│                    BACKEND API FLOW                                 │
└─────────────────────────────────────────────────────────────────────┘

app.py (FastAPI Entry Point)
  │
  ├─ startup event:
  │  ├─ initialize_database() [database/connection.py]
  │  │  └─ Create users table in trading_app.db
  │  │
  │  ├─ init_journal_db() [journalRepository.py]
  │  │  └─ Create trades table in trading_journal.db
  │  │
  │  └─ init_psychology_db() [psychologyRepository.py]
  │     └─ Create psychology_profile, rl_state tables
  │
  ├─ CORSMiddleware configured for localhost:*
  │
  ├─ Routes registered:
  │  ├─ /api/auth → routes.auth
  │  ├─ /api/trading → routes.trading
  │  ├─ /api/journal → routes.journal
  │  ├─ /api/psychology → routes.psychology
  │  ├─ /api/market → routes.market
  │  └─ /api/heartRate → routes.heartRate
  │

AUTHENTICATION FLOW
──────────────────

POST /api/auth/register
  │
  ├─ Request: { email, password, username, fullName }
  ├─ routes.auth → register()
  │  │
  │  ├─ Validate email format
  │  ├─ Validate password length ≥ 8
  │  ├─ Hash password: _hash_password()
  │  │  └─ PBKDF2-SHA256 with salt, 260,000 iterations
  │  │
  │  ├─ Call models.user.create_user()
  │  │  │
  │  │  └─ Database: INSERT into users table
  │  │     └─ Initial balance = 100,000 USDT
  │  │
  │  └─ Return user object: { id, email, username, balance, equity, ... }
  │
  └─ Response: User object (200) or error (409 if email exists, 422 if invalid)


POST /api/auth/login
  │
  ├─ Request: { email, password }
  ├─ routes.auth → login()
  │  │
  │  ├─ Find user by email: models.user.find_user_by_email()
  │  │  │
  │  │  └─ Database: SELECT * FROM users WHERE LOWER(email) = ?
  │  │
  │  ├─ Verify password hash:
  │  │  ├─ IF PBKDF2 format: _check_pbkdf2()
  │  │  └─ IF Werkzeug format: _check_werkzeug_scrypt()
  │  │
  │  ├─ If valid, return user object
  │  └─ If invalid, raise 401 Unauthorized
  │
  └─ Response: User object (200) or error (401/404)


GET /api/auth/profile?userId=X
  │
  ├─ routes.auth → profile()
  ├─ Call models.user.find_user_by_id()
  │  │
  │  └─ Database: SELECT * FROM users WHERE id = ?
  │
  └─ Response: User object with current balance/PnL (200)


TRADING FLOW
────────────

POST /api/trading/buy
  │
  ├─ Request: { symbol, price, quantity, leverage, takeProfit, stopLoss }
  ├─ routes.trading → buy_order()
  │  │
  │  ├─ Validate input:
  │  │  ├─ Price > 0
  │  │  ├─ Quantity > 0
  │  │  ├─ Leverage ∈ {1, 10, 25, 50, 100, 200}
  │  │
  │  └─ Call services.tradeEngine.buy()
  │     │
  │     ├─ _create_trade(side="buy", ...)
  │     │  │
  │     │  ├─ Calculate:
  │     │  │  ├─ Trade Value = price × quantity
  │     │  │  ├─ Margin Used = Trade Value / leverage
  │     │  │  ├─ Tick Size = 0.1 (for BTCUSDT)
  │     │  │  └─ Tick Value = quantity × Tick Size
  │     │  │
  │     │  ├─ Generate trade ID (sequential)
  │     │  ├─ Set status = "open"
  │     │  └─ Add to trade_history[] (in-memory)
  │     │
  │     └─ Return trade object
  │
  └─ Response: Trade object (200)
              Example: { id: "1", symbol: "BTCUSDT", side: "buy", qty: 1,
                        leverage: 10, fill: 62000, marginUsed: 6200,
                        status: "open", placed: "2024-01-15 10:30:00" }


POST /api/trading/exit
  │
  ├─ Request: { tradeId, price, exitReason }
  ├─ routes.trading → exit_trade()
  │  │
  │  └─ Call services.tradeEngine.close_trade()
  │     │
  │     ├─ Lookup trade in trade_history by ID
  │     ├─ Calculate Realized PnL:
  │     │  │
  │     │  └─ IF side == "buy":
  │     │       pnl = (exit_price - entry_price) × qty
  │     │     ELSE (side == "sell"):
  │     │       pnl = (entry_price - exit_price) × qty
  │     │
  │     ├─ Update trade:
  │     │  ├─ status = "closed"
  │     │  ├─ pnl = calculated value
  │     │  ├─ closed = current timestamp
  │     │  └─ exitReason = "Manual Exit" | "Take Profit" | "Stop Loss"
  │     │
  │     └─ Return updated trade
  │
  └─ Response: Trade object (200) or 404 if not found


JOURNAL & PERSISTENCE FLOW
──────────────────────────

GET /api/journal (header: X-User-Id)
  │
  ├─ routes.journal → journal()
  ├─ Extract user_id from header
  ├─ Call services.journalRepository.get_all_trades(user_id)
  │  │
  │  └─ Database (trading_journal.db):
  │     └─ SELECT * FROM trades WHERE user_id = ? ORDER BY placed DESC
  │
  └─ Response: Array of trades (200)


PUT /api/journal (header: X-User-Id)
  │
  ├─ Request: { trades: [...] }
  ├─ routes.journal → save_journal()
  ├─ Extract user_id from header
  ├─ Validate trades is a list
  │
  ├─ Call services.journalRepository.upsert_trades(user_id, trades)
  │  │
  │  └─ Database:
  │     ├─ FOR each trade in trades:
  │     │  ├─ Try UPDATE trade WHERE user_id = ? AND id = ?
  │     │  └─ IF 0 rows affected: INSERT new trade
  │     │
  │     └─ Return updated trades
  │
  ├─ Trigger psychology analysis:
  │  │
  │  ├─ Call services.hybridPsychologyService.analyze_trade_history(user_id, trades)
  │  │  │
  │  │  ├─ Load existing RL state from database
  │  │  ├─ Get filled trades only
  │  │  ├─ Extract features: feature_extractor.extract_feature_map(trades)
  │  │  │  └─ Return dict of 42 features
  │  │  │
  │  │  ├─ Run psychology prediction: psychology_predictor.predict_psychology(trades)
  │  │  │  │
  │  │  │  ├─ Load RandomForest model from disk
  │  │  │  ├─ Convert features to DataFrame with 42 columns
  │  │  │  ├─ Run model.predict(X)
  │  │  │  │  └─ → Returns array of 6 predictions (discipline, FOMO, emotional, revenge, overtrading, risk)
  │  │  │  │
  │  │  │  └─ Clamp scores to [0, 100]
  │  │  │
  │  │  ├─ Update RL state: reinforcementLearning.update_state(state, trades)
  │  │  │  │
  │  │  │  ├─ Calculate trade metrics
  │  │  │  ├─ Use TD learning to update 8 behavior values
  │  │  │  ├─ Decay learning rate
  │  │  │  └─ Clamp Q-values to [-1, 1]
  │  │  │
  │  │  ├─ Save psychology profile: psychologyRepository.save_profile(user_id, profile)
  │  │  │  └─ Database: INSERT into psychology_profile table
  │  │  │
  │  │  ├─ Save RL state: psychologyRepository.save_rl_state(user_id, state)
  │  │  │  └─ Database: INSERT into rl_state table
  │  │  │
  │  │  └─ Return blended prediction
  │  │
  │  └─ If psychology analysis fails: log but don't fail journal save
  │
  └─ Response: Updated trades (200)


PSYCHOLOGY PREDICTION FLOW
──────────────────────────

GET /api/psychology/status
  │
  ├─ routes.psychology → status()
  ├─ Call services.psychology_predictor.model_status()
  │  │
  │  ├─ Try load_model()
  │  │  └─ Load pickled RandomForest from TraderPsychologyAI/models/
  │  │
  │  ├─ Return {
  │  │    loaded: bool,
  │  │    path: str (model path),
  │  │    error: str or null,
  │  │    version: str
  │  │  }
  │
  └─ Response: Model status (200)


POST /api/psychology/predict
  │
  ├─ Request: { trades: [...] }
  ├─ routes.psychology → predict()
  │
  ├─ Filter completed trades only
  │  └─ Keep trades with status == "filled" or "closed"
  │
  ├─ Call services.hybridPsychologyService.predict_without_persistence(trades)
  │  │
  │  ├─ Extract features: feature_extractor.extract_feature_map(trades)
  │  │
  │  ├─ Call psychology_predictor.predict_psychology(trades)
  │  │  │
  │  │  ├─ Load RandomForest model
  │  │  ├─ Verify feature count = 42
  │  │  ├─ Run model.predict(features)
  │  │  │  └─ → 6 psychology scores [0, 100]
  │  │  │
  │  │  └─ Return dict: { discipline, fomo, emotional, revenge, overtrading, risk }
  │  │
  │  ├─ Get RL state from database (or default state)
  │  ├─ Update RL state based on trades
  │  │
  │  └─ Blend RF predictions + RL insights
  │
  └─ Response: PsychologyResponse {
               discipline, fomo, emotional, revenge, overtrading, risk,
               performance_score,
               analyzed_trades: count,
               rf_prediction: dict,
               rl_insights: dict,
               rl_state: dict,
               trade_analyses: array
             } (200) or (422 if no filled trades)


MARKET DATA FLOW
────────────────

GET /api/market/btc-price
  │
  ├─ routes.market → btc_price()
  ├─ Call requests.get("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT")
  │  │
  │  └─ Binance API returns: { symbol, price }
  │
  └─ Response: { symbol: "BTCUSDT", price: "62350.50" } (200) or (502 if unavailable)


GET /api/market/candles?symbol=BTCUSDT&interval=30m&limit=100
  │
  ├─ routes.market → candles()
  ├─ Validate parameters:
  │  ├─ symbol matches pattern ^[A-Z0-9]{5,20}$
  │  ├─ interval ∈ {1m, 5m, 15m, 30m, 1h, 4h, 1d}
  │  └─ limit ∈ [20, 500]
  │
  ├─ Call requests.get("https://api.binance.com/api/v3/klines", params={...})
  │  │
  │  └─ Binance API returns array of candles: [[timestamp, open, high, low, close, volume, ...], ...]
  │
  └─ Response: Array of candles (200) or (400/502 on error)


WEBSOCKET PRICE STREAM (Frontend)
──────────────────────────────────

priceService.js: subscribeBTCPrice(callback)
  │
  ├─ Open WebSocket: ws://binance-stream:9000/ws/btcusdt@ticker
  │  (or alternate endpoint)
  │
  ├─ On message received:
  │  ├─ Parse JSON price data
  │  └─ Call callback(price)
  │
  └─ Callback updates React state → TradingViewChart re-renders
```

---

## 5. ML ARCHITECTURE & PSYCHOLOGY PREDICTION

```
┌─────────────────────────────────────────────────────────────────────┐
│              ML ARCHITECTURE - PSYCHOLOGY PREDICTION                │
└─────────────────────────────────────────────────────────────────────┘

TRAINING PIPELINE
──────────────────

1. DATA COLLECTION
   │
   ├─ Source: TraderPsychologyAI/data/raw/trader_psychology_dataset_10000.csv
   ├─ Content: 10,000 real/simulated trades
   ├─ Schema: 42 features + 6 psychology targets
   └─ Target Range: [0, 100] for each psychology score

2. DATA VALIDATION (validate_dataset.py)
   │
   ├─ Load CSV
   ├─ Verify all 48 columns exist (42 features + 6 targets)
   ├─ Check for duplicate rows (remove if found)
   ├─ Validate target ranges: [0, 100]
   └─ Result: Validated dataset (drop duplicates if any)

3. FEATURE ENGINEERING (feature_engineering.py)
   │
   ├─ Load validated dataset
   ├─ Add DERIVED FEATURES:
   │  │
   │  └─ Trade_Protection_Score = (TP_used×25%) + (SL_used×35%)
   │                             + (TP_Executed×20%) + (SL_Executed×10%)
   │                             - (ManualExit×15%)
   │                    Range: [0, 100]
   │
   ├─ Normalize numerical ranges
   └─ Output: Processed dataset with derived features

4. PREPROCESSING (preprocess.py)
   │
   ├─ Split data: 80% train, 20% test
   ├─ Fit label encoders for categorical features
   ├─ Scale numerical features (StandardScaler):
   │  └─ (x - mean) / std
   │
   ├─ Separate X (features) and y (targets):
   │  ├─ X: DataFrame with 42 feature columns
   │  └─ y: DataFrame with 6 target columns (psychology scores)
   │
   └─ Output: X_train, X_test, y_train, y_test

5. MODEL TRAINING (train.py)
   │
   ├─ Build RandomForest MultiOutput model:
   │  │
   │  └─ RandomForestRegressor(
   │       n_estimators=350,
   │       max_depth=15,
   │       min_samples_split=5,
   │       min_samples_leaf=2,
   │       max_features="sqrt",
   │       n_jobs=-1  # Use all CPU cores
   │     )
   │
   │  Then wrap with:
   │     MultiOutputRegressor(base_model)  # One regressor per target
   │
   ├─ Train on X_train, y_train (80% of data)
   │  │
   │  ├─ Decision trees learn feature splits to predict each target
   │  ├─ Cross-validation with 5 folds
   │  │  └─ Calculate R² scores for each fold
   │  │
   │  └─ Time: ~5-10 seconds depending on data
   │
   ├─ Evaluate on X_test, y_test (20% of data)
   │  │
   │  ├─ Calculate R² score per target
   │  ├─ Generate predictions on test set
   │  └─ Typical R²: 0.75-0.85 (good fit)
   │
   ├─ Feature Importance calculation:
   │  │
   │  ├─ For each tree: calculate gini/mse decrease per feature
   │  ├─ Average importance across all trees
   │  └─ Result: Importance score [0, 1] for each feature
   │
   └─ Save outputs:
      ├─ models/trained_model.pkl (pickled RandomForest)
      ├─ models/feature_columns.json (feature order)
      ├─ models/model_metadata.json (version, training date)
      ├─ reports/training_metrics.json (R² scores, CV stats)
      ├─ reports/feature_importance.csv (feature rankings)
      └─ data/processed/trader_psychology_dataset_10000_processed.csv


INFERENCE PIPELINE (RUNTIME)
──────────────────────────────

Frontend: User completes a trade and saves journal
  │
  ├─ TradingTerminal.jsx
  │  └─ saveJournalTrades(trades, userId)
  │
  └─ PUT /api/journal with trades array

Backend receives trades
  │
  ├─ journalRepository.upsert_trades()
  │  └─ Save to trading_journal.db
  │
  ├─ hybridPsychologyService.analyze_trade_history(user_id, trades)
  │  │
  │  ├─ STEP 1: Feature Extraction
  │  │  │
  │  │  └─ feature_extractor.extract_feature_map(trades)
  │  │     │
  │  │     ├─ INPUT: Raw trades list
  │  │     │  ```python
  │  │     │  [
  │  │     │    { id: "1", side: "buy", qty: 1, fill: 62000,
  │  │     │      placed: "2024-01-15 10:30:00", closed: "2024-01-15 11:00:00",
  │  │     │      pnl: 500, ... },
  │  │     │    { ... more trades ... }
  │  │     │  ]
  │  │     │  ```
  │  │     │
  │  │     ├─ Extract 42 features:
  │  │     │  ├─ Trade Count Metrics:
  │  │     │  │  ├─ total_trades
  │  │     │  │  ├─ filled_trades
  │  │     │  │  ├─ win_rate_last_10
  │  │     │  │  └─ win_trades_total
  │  │     │  │
  │  │     │  ├─ Risk Metrics:
  │  │     │  │  ├─ avg_risk_per_trade = average loss on losing trades
  │  │     │  │  ├─ avg_reward_per_trade = average gain on winning trades
  │  │     │  │  ├─ max_drawdown = lowest point from peak
  │  │     │  │  └─ consecutive_losses = longest loss streak
  │  │     │  │
  │  │     │  ├─ Behavioral Patterns:
  │  │     │  │  ├─ revenge_trades_count = trades after losses
  │  │     │  │  ├─ fomo_trades_count = consecutive rapid trades
  │  │     │  │  ├─ recovery_time = time to recover from drawdown
  │  │     │  │  └─ trades_per_day = trading frequency
  │  │     │  │
  │  │     │  ├─ Protection Usage:
  │  │     │  │  ├─ TP_used = % of trades with take profit
  │  │     │  │  ├─ SL_used = % of trades with stop loss
  │  │     │  │  ├─ TP_Executed = % TP was hit (not manual)
  │  │     │  │  └─ SL_Executed = % SL was hit (not manual)
  │  │     │  │
  │  │     │  ├─ Emotional Indicators:
  │  │     │  │  ├─ avg_trade_duration = time in trade
  │  │     │  │  ├─ manual_exits = exits that overrode TP/SL
  │  │     │  │  └─ TP_ManualExit = manually closed TP target
  │  │     │  │
  │  │     │  └─ ... (27 more features)
  │  │     │
  │  │     ├─ OUTPUT: OrderedDict with 42 key-value pairs
  │  │     │  ```python
  │  │     │  {
  │  │     │    "total_trades": 42,
  │  │     │    "filled_trades": 38,
  │  │     │    "win_rate_last_10": 0.6,
  │  │     │    "avg_risk_per_trade": 150.0,
  │  │     │    ... (39 more features) ...
  │  │     │  }
  │  │     │  ```
  │  │     │
  │  │     └─ Each value normalized to match training dataset ranges
  │  │
  │  ├─ STEP 2: RandomForest Prediction
  │  │  │
  │  │  └─ psychology_predictor.predict_psychology(trades)
  │  │     │
  │  │     ├─ Load trained model from disk:
  │  │     │  └─ sklearn.externals.joblib.load("TraderPsychologyAI/models/trained_model.pkl")
  │  │     │
  │  │     ├─ Convert feature dict to DataFrame:
  │  │     │  ```python
  │  │     │  X = pd.DataFrame([features])  # Shape: (1, 42)
  │  │     │  ```
  │  │     │
  │  │     ├─ Run model inference:
  │  │     │  ```python
  │  │     │  y_pred = model.predict(X)  # Shape: (1, 6)
  │  │     │  ```
  │  │     │
  │  │     │  Each prediction is the output of 350 decision trees averaged:
  │  │     │  ├─ Tree 1 predicts: discipline=65, fomo=45, ...
  │  │     │  ├─ Tree 2 predicts: discipline=68, fomo=42, ...
  │  │     │  ├─ ...
  │  │     │  ├─ Tree 350 predicts: discipline=64, fomo=48, ...
  │  │     │  │
  │  │     │  └─ Average = (65+68+...+64)/350 = 66.5 (example)
  │  │     │
  │  │     ├─ OUTPUT: Predictions for 6 psychology dimensions
  │  │     │  ```python
  │  │     │  {
  │  │     │    "discipline": 66.5,     # 0-100 scale
  │  │     │    "fomo": 45.2,
  │  │     │    "emotional": 52.8,
  │  │     │    "revenge": 38.1,
  │  │     │    "overtrading": 41.3,
  │  │     │    "risk": 68.7
  │  │     │  }
  │  │     │  ```
  │  │     │
  │  │     └─ Clamp all scores to [0, 100]
  │  │
  │  ├─ STEP 3: Reinforcement Learning Update
  │  │  │
  │  │  └─ reinforcementLearning.update_state(rl_state, new_trade, rf_predictions)
  │  │     │
  │  │     ├─ Fetch or create RL state (tracks 8 behavioral dimensions):
  │  │     │  ```python
  │  │     │  {
  │  │     │    "decision_quality": 0.0,      # [-1, 1] Q-value
  │  │     │    "risk_control": 0.0,
  │  │     │    "discipline": 0.0,
  │  │     │    "overtrading_control": 0.0,
  │  │     │    "revenge_control": 0.0,
  │  │     │    "fomo_control": 0.0,
  │  │     │    "execution_quality": 0.0,
  │  │     │    "sizing_consistency": 0.0,
  │  │     │    "trade_count": 0,            # How many trades processed
  │  │     │    "learning_rate": 0.18        # TD learning rate (decays over time)
  │  │     │  }
  │  │     │  ```
  │  │     │
  │  │     ├─ For each new trade:
  │  │     │  │
  │  │     │  ├─ Calculate Reward signal:
  │  │     │  │  ├─ IF trade is profitable: reward = +profit_ratio
  │  │     │  │  ├─ IF trade is loss: reward = -loss_ratio
  │  │     │  │  └─ Normalize to [-1, 1] scale
  │  │     │  │
  │  │     │  ├─ Update each Q-value using Temporal Difference (TD) learning:
  │  │     │  │  ```python
  │  │     │  │  for behavior_key in BEHAVIOR_KEYS:
  │  │     │  │    
  │  │     │  │    # Calculate behavior-specific reward
  │  │     │  │    if behavior_key == "decision_quality":
  │  │     │  │      behavior_reward = reward  # Trade profit/loss
  │  │     │  │    elif behavior_key == "risk_control":
  │  │     │  │      behavior_reward = reward × (1 - risk_taken)
  │  │     │  │    elif behavior_key == "discipline":
  │  │     │  │      behavior_reward = reward × discipline_adherence_score
  │  │     │  │    ... (for other behaviors)
  │  │     │  │
  │  │     │  │    # TD Update: Q(s,a) ← Q(s,a) + α × (R + γ×Q(s',a') - Q(s,a))
  │  │     │  │    # Simplified: Q ← Q + learning_rate × (reward - Q)
  │  │     │  │
  │  │     │  │    delta = reward - state["values"][behavior_key]
  │  │     │  │    state["values"][behavior_key] += learning_rate × delta
  │  │     │  │    state["values"][behavior_key] = clip(value, -1, 1)
  │  │     │  │  ```
  │  │     │  │
  │  │     │  ├─ Decay learning rate:
  │  │     │  │  ```python
  │  │     │  │  learning_rate *= 0.995  # Slight decay each trade
  │  │     │  │  learning_rate = clip(learning_rate, 0.01, 0.50)
  │  │     │  │  ```
  │  │     │  │
  │  │     │  └─ Update trade count
  │  │     │
  │  │     └─ OUTPUT: Updated RL state with new Q-values
  │  │
  │  ├─ STEP 4: Save Psychology Profile
  │  │  │
  │  │  └─ psychologyRepository.save_profile(user_id, {
  │  │       "discipline": 66.5,
  │  │       "fomo": 45.2,
  │  │       "emotional": 52.8,
  │  │       "revenge": 38.1,
  │  │       "overtrading": 41.3,
  │  │       "risk": 68.7,
  │  │       "performance_score": 56.2,  # Average of above
  │  │       "timestamp": "2024-01-15T11:30:00Z"
  │  │     })
  │  │     └─ Database: INSERT into psychology_profile table
  │  │
  │  └─ STEP 5: Save RL State
  │     │
  │     └─ psychologyRepository.save_rl_state(user_id, updated_rl_state)
  │        └─ Database: INSERT into rl_state table

Backend returns prediction to frontend
  │
  └─ Response to PUT /api/journal or GET /api/psychology/predict:
     ```json
     {
       "discipline": 66.5,
       "fomo": 45.2,
       "emotional": 52.8,
       "revenge": 38.1,
       "overtrading": 41.3,
       "risk": 68.7,
       "performance_score": 56.2,
       "analyzed_trades": 42,
       "rf_prediction": {
         "discipline": 66.5,
         "fomo": 45.2,
         ...
       },
       "rl_insights": {
         "decision_quality": 0.45,
         "risk_control": 0.32,
         ...
       },
       "rl_state": { ... },
       "trade_analyses": [
         { "trade_id": "1", "quality_score": 0.8, ... },
         ...
       ]
     }
     ```

Frontend displays psychology scores
  │
  └─ TraderPsychology.jsx renders:
     ├─ Discipline: 66.5/100 (Good)
     ├─ FOMO: 45.2/100 (Moderate)
     ├─ Emotional: 52.8/100 (Moderate)
     ├─ Revenge: 38.1/100 (Low - Good)
     ├─ Overtrading: 41.3/100 (Low - Good)
     ├─ Risk: 68.7/100 (Good)
     └─ Overall Performance: 56.2/100 (Average)


PSYCHOLOGY METRICS EXPLAINED
─────────────────────────────

1. DISCIPLINE (0-100)
   - Measures adherence to trading rules and plan
   - High (75+): Follows trading plan, consistent entry/exit rules
   - Low (<40): Impulsive trades, ignores plan
   - Influenced by: Rule adherence, consistency, TP/SL usage

2. FOMO (0-100)
   - Fear Of Missing Out - tendency to chase trades
   - High (75+): Trades rapidly after big moves, chases winners
   - Low (<40): Patient, waits for setups - Good indicator
   - Influenced by: Trades per minute, entering after big candles

3. EMOTIONAL (0-100)
   - Emotional decision-making vs. logical trading
   - High (75+): Makes emotional decisions, reacts to fear/greed
   - Low (<40): Calm, systematic approach - Good indicator
   - Influenced by: Trade after losses, quick exits, manual overrides

4. REVENGE TRADING (0-100)
   - Tendency to trade aggressively after losses to recover quickly
   - High (75+): Multiple trades after losses, increasing size
   - Low (<40): Patient recovery, follows risk management - Good indicator
   - Influenced by: Trade frequency after losses, sizing after losses

5. OVERTRADING (0-100)
   - Takes too many trades (reduces profitability via commissions/slippage)
   - High (75+): More than 3 trades/day on average
   - Low (<40): Selective entries, high quality - Good indicator
   - Influenced by: Trade frequency, trades in consolidation

6. RISK MANAGEMENT (0-100)
   - Quality of risk control and position sizing
   - High (75+): Uses TP/SL, consistent sizing, follows rules
   - Low (<40): No stops, erratic sizing, exposed to ruin - Bad indicator
   - Influenced by: TP/SL usage, position sizing, max drawdown

7. PERFORMANCE SCORE (0-100)
   - Overall trading quality (average of above 6 scores)
   - 75+: Excellent trader psychology
   - 50-75: Average trader
   - <50: Needs improvement in psychology


FEATURE IMPORTANCE
──────────────────

Most important features for predicting psychology:
  1. win_rate_last_10 - Strongly influences discipline & emotional scores
  2. trades_per_day - Indicates overtrading tendency
  3. avg_risk_per_trade - Risk management quality
  4. consecutive_losses - Revenge trading indicator
  5. TP_used - Discipline indicator
  6. SL_used - Risk management indicator
  7. max_drawdown - Emotional resilience indicator
  8. recovery_time - Recovery from losses
  ... (34 more features with lower importance)

Least important features:
  - Leverage used (might be normalized across all trades)
  - Trade duration (minimal psychological signal)
  - Symbol diversity (minor behavioral signal)
```

---

## 6. DATABASE FLOW & PERSISTENCE

```
┌─────────────────────────────────────────────────────────────────────┐
│                      DATABASE ARCHITECTURE                          │
└─────────────────────────────────────────────────────────────────────┘

3 SQLite DATABASES
──────────────────

1. trading_app.db (Main App Database)
   ├─ Location: backend/database/trading_app.db
   ├─ Tables:
   │  └─ users
   │     ├─ id INTEGER PRIMARY KEY
   │     ├─ username TEXT
   │     ├─ email TEXT UNIQUE
   │     ├─ password_hash TEXT (PBKDF2 format)
   │     ├─ balance REAL (current account balance)
   │     ├─ equity REAL (balance + unrealized PnL)
   │     ├─ available_balance REAL (balance - used margin)
   │     ├─ used_margin REAL (capital tied up in open trades)
   │     ├─ realized_pnl REAL (cumulative closed trade PnL)
   │     ├─ unrealized_pnl REAL (current open trade PnL)
   │     └─ created_at TEXT (account creation timestamp)
   │
   └─ Purpose: User authentication and account information
      Accessed by: auth routes, user model

2. trading_journal.db (Trade History)
   ├─ Location: backend/database/trading_journal.db
   ├─ Tables:
   │  └─ trades
   │     ├─ journal_id INTEGER PRIMARY KEY (auto-increment)
   │     ├─ id TEXT NOT NULL (trade unique ID)
   │     ├─ user_id INTEGER (links to user)
   │     ├─ symbol TEXT (BTCUSDT)
   │     ├─ side TEXT (buy/sell)
   │     ├─ qty REAL (quantity)
   │     ├─ leverage REAL (leverage used)
   │     ├─ take_profit REAL (TP level, nullable)
   │     ├─ stop_loss REAL (SL level, nullable)
   │     ├─ fill REAL (entry price)
   │     ├─ status TEXT (open/filled/closed)
   │     ├─ pnl REAL (realized PnL when closed)
   │     ├─ placed TEXT (entry timestamp)
   │     ├─ closed TEXT (exit timestamp, nullable)
   │     ├─ exit_reason TEXT (Manual Exit / Take Profit / Stop Loss)
   │     └─ updated_at TEXT (last modified timestamp)
   │
   ├─ Indexes:
   │  ├─ idx_trades_user_id (user_id) - Fast user lookups
   │  └─ idx_trades_user_order_id (user_id, id) - Unique constraint
   │
   └─ Purpose: Trade journal persistence
      Accessed by: journal routes, journalRepository

3. psychology_profile.db (Psychology Tracking)
   ├─ Location: backend/database/psychology_profile.db (implicit)
   ├─ Tables:
   │  ├─ psychology_profile
   │  │  ├─ id INTEGER PRIMARY KEY
   │  │  ├─ user_id INTEGER
   │  │  ├─ discipline REAL (0-100)
   │  │  ├─ fomo REAL (0-100)
   │  │  ├─ emotional REAL (0-100)
   │  │  ├─ revenge REAL (0-100)
   │  │  ├─ overtrading REAL (0-100)
   │  │  ├─ risk REAL (0-100)
   │  │  ├─ performance_score REAL (0-100, average)
   │  │  ├─ rf_prediction BLOB/JSON (RandomForest predictions)
   │  │  ├─ rl_insights BLOB/JSON (RL behavioral insights)
   │  │  ├─ analyzed_trades INTEGER (count of filled trades)
   │  │  └─ timestamp TEXT (prediction timestamp)
   │  │
   │  └─ rl_state
   │     ├─ id INTEGER PRIMARY KEY
   │     ├─ user_id INTEGER UNIQUE
   │     ├─ decision_quality REAL ([-1, 1] Q-value)
   │     ├─ risk_control REAL ([-1, 1])
   │     ├─ discipline REAL ([-1, 1])
   │     ├─ overtrading_control REAL ([-1, 1])
   │     ├─ revenge_control REAL ([-1, 1])
   │     ├─ fomo_control REAL ([-1, 1])
   │     ├─ execution_quality REAL ([-1, 1])
   │     ├─ sizing_consistency REAL ([-1, 1])
   │     ├─ trade_count INTEGER (trades processed)
   │     ├─ learning_rate REAL (TD learning rate)
   │     ├─ reward_avg REAL (average reward)
   │     ├─ last_trade_id TEXT
   │     └─ updated_at TEXT
   │
   └─ Purpose: Psychology predictions and RL state tracking
      Accessed by: psychologyRepository, hybridPsychologyService


DATA FLOW: TRADE → DATABASE → ML → PREDICTION
──────────────────────────────────────────────

1. User submits BUY order
   ├─ Input: { symbol, price, qty, leverage, TP, SL }
   ├─ TradeEngine.buy() → creates trade object
   ├─ Trade stored in memory (trade_history list)
   └─ Output: Trade ID "1", status="open"

2. User closes trade
   ├─ TradeEngine.close_trade(trade_id, exit_price)
   ├─ Calculate PnL = (exit_price - entry) × qty × direction
   ├─ Update trade: status="closed", pnl=calculated_value
   └─ Output: Trade ID "1", status="closed", pnl=+500

3. User saves journal (PUT /api/journal)
   ├─ All trades sent to backend
   ├─ journalRepository.upsert_trades(user_id, trades)
   │  └─ Database:
   │     ├─ UPDATE trades WHERE user_id=? AND id=?
   │     └─ INSERT (if no rows updated)
   │
   ├─ Trades now persisted in trading_journal.db
   └─ Query: SELECT * FROM trades WHERE user_id=? ORDER BY placed DESC

4. Psychology Analysis Triggered
   ├─ hybridPsychologyService.analyze_trade_history()
   ├─ Get filled trades only (status="filled" OR "closed")
   ├─ feature_extractor.extract_feature_map(trades)
   │  └─ Convert raw trades → 42 features
   │
   ├─ psychology_predictor.predict_psychology(features)
   │  ├─ Load RandomForest model
   │  ├─ Run inference
   │  └─ Output: 6 psychology scores
   │
   ├─ reinforcementLearning.update_state(rl_state, trade, predictions)
   │  └─ Update 8 behavioral Q-values
   │
   ├─ Save to database:
   │  ├─ INSERT into psychology_profile (6 scores + metadata)
   │  └─ INSERT into rl_state (8 Q-values + metadata)
   │
   └─ Output: PsychologyResponse returned to frontend

5. Frontend displays psychology
   ├─ TraderPsychology.jsx renders scores
   ├─ Show: Discipline, FOMO, Emotional, Revenge, Overtrading, Risk
   └─ Output: Visual feedback to trader


DATABASE INDICES & PERFORMANCE
───────────────────────────────

trading_journal.db Indices:
├─ idx_trades_user_id ON (user_id)
│  └─ Speeds up: SELECT * FROM trades WHERE user_id=?
│     Without: Full table scan O(n)
│     With: B-tree lookup O(log n) - Fast!
│
└─ idx_trades_user_order_id ON (user_id, id)
   └─ Compound index for:
      ├─ Unique constraint: Only 1 trade per (user_id, id) pair
      └─ Speeds up: SELECT * FROM trades WHERE user_id=? AND id=?

WAL Mode: Write-Ahead Logging
├─ Allows concurrent reads during writes
├─ Improves multi-user performance
└─ Trades: Better for single backend, multiple users


QUERY PATTERNS
──────────────

Get all user trades:
  SELECT * FROM trades WHERE user_id = ? ORDER BY placed DESC
  → Returns last 100 trades for user journal

Get user profile:
  SELECT * FROM users WHERE id = ?
  → Returns user balance, PnL, equity

Update trade on close:
  UPDATE trades SET status='closed', pnl=?, closed=?, exit_reason=? 
  WHERE user_id=? AND id=?
  → Updates single trade record

Save psychology:
  INSERT INTO psychology_profile (user_id, discipline, fomo, ...) 
  VALUES (?, ?, ?, ...)
  → Creates new psychology record (one per analysis)

Get latest psychology:
  SELECT * FROM psychology_profile WHERE user_id=? 
  ORDER BY timestamp DESC LIMIT 1
  → Get most recent psychology prediction
```

---

## 7. DEPENDENCY DIAGRAM

```
┌─────────────────────────────────────────────────────────────────────┐
│                   COMPLETE DEPENDENCY GRAPH                         │
└─────────────────────────────────────────────────────────────────────┘


FRONTEND COMPONENT TREE
───────────────────────

index.html
    └─ main.jsx
       └─ App.jsx (Router, AuthProvider)
          │
          ├─ "/" → Login.jsx
          │        └─ useAuth() → AuthContext.jsx
          │        └─ authService.loginUser()
          │           └─ apiClient.apiFetch()
          │
          ├─ "/signup" → Signup.jsx
          │              └─ useAuth() → AuthContext.jsx
          │              └─ authService.signup()
          │                 └─ apiClient.apiFetch()
          │
          ├─ "/terminal" → ProtectedRoute
          │                └─ TradingTerminal.jsx
          │                   │
          │                   ├─ (sidebar)
          │                   ├─ TradingViewChart.jsx
          │                   │  └─ priceService.subscribeBTCPrice()
          │                   │
          │                   ├─ OrderPanel.jsx
          │                   │  └─ tradingCalculations.buildOrderPreview()
          │                   │
          │                   ├─ TradingJournal.jsx
          │                   │  └─ Receives trades[], stats from parent
          │                   │
          │                   └─ TraderPsychology.jsx
          │                      └─ Receives psychology object from parent
          │
          └─ (all routes) → AuthContext.jsx
                            ├─ localStorage (browser persistence)
                            ├─ authService.getUserProfile()
                            └─ User state management


BACKEND ROUTE CALL CHAIN
────────────────────────

POST /api/auth/register
    └─ routes.auth.register()
       └─ models.user.create_user()
          └─ database.connection.get_db_connection()
             └─ SQLite: trading_app.db → INSERT users

POST /api/auth/login
    └─ routes.auth.login()
       ├─ models.user.find_user_by_email()
       │  └─ database.connection.get_db_connection()
       └─ routes.auth._check_pbkdf2() or _check_werkzeug_scrypt()

POST /api/trading/buy
    └─ routes.trading.buy_order()
       └─ services.tradeEngine.buy()
          ├─ _create_trade()
          ├─ _trade_value()
          ├─ _margin_used()
          └─ (stores in-memory, not DB)

POST /api/trading/exit
    └─ routes.trading.exit_trade()
       └─ services.tradeEngine.close_trade()
          ├─ _realized_pnl()
          └─ (returns trade object)

PUT /api/journal
    └─ routes.journal.save_journal()
       ├─ services.journalRepository.upsert_trades()
       │  └─ database.connection.get_db_connection()
       │     └─ SQLite: trading_journal.db → INSERT/UPDATE trades
       │
       └─ services.hybridPsychologyService.analyze_trade_history()
          │
          ├─ services.feature_extractor.extract_feature_map()
          │  └─ Extracts 42 features from trade list
          │
          ├─ services.psychology_predictor.predict_psychology()
          │  ├─ load_model() → Load pkl from TraderPsychologyAI/models/
          │  ├─ TraderPsychologyAI.src.predict.get_service()
          │  └─ TraderPsychologyAI.src.predict.predict_record()
          │     └─ RandomForest.predict() → 6 psychology scores
          │
          ├─ services.reinforcementLearning.update_state()
          │  ├─ default_state() or ensure_state()
          │  └─ TD learning updates on behavior values
          │
          ├─ services.psychologyRepository.save_profile()
          │  └─ database.connection.get_db_connection()
          │     └─ SQLite: psychology_profile.db → INSERT psychology
          │
          └─ services.psychologyRepository.save_rl_state()
             └─ database.connection.get_db_connection()
                └─ SQLite: rl_state.db → INSERT RL state

GET /api/journal
    └─ routes.journal.journal()
       └─ services.journalRepository.get_all_trades()
          └─ database.connection.get_db_connection()
             └─ SQLite: SELECT * FROM trades WHERE user_id=?

POST /api/psychology/predict
    └─ routes.psychology.predict()
       ├─ services.feature_extractor.completed_trades()
       │
       └─ services.hybridPsychologyService.predict_without_persistence()
          └─ (same as analyze_trade_history but without saving)

GET /api/psychology/status
    └─ routes.psychology.status()
       └─ services.psychology_predictor.model_status()
          └─ load_model() → tries to load RandomForest

GET /api/market/btc-price
    └─ routes.market.btc_price()
       └─ requests.get("https://api.binance.com/api/v3/ticker/price")
          └─ External: Binance API

GET /api/market/candles
    └─ routes.market.candles()
       └─ requests.get("https://api.binance.com/api/v3/klines")
          └─ External: Binance API


ML PIPELINE DEPENDENCIES
────────────────────────

TraderPsychologyAI/src/train.py (Main training script)
    │
    ├─ TraderPsychologyAI/src/validate_dataset.py
    │  └─ Load and validate raw CSV
    │
    ├─ TraderPsychologyAI/src/feature_engineering.py
    │  └─ Add derived features (Trade_Protection_Score)
    │
    ├─ TraderPsychologyAI/src/preprocess.py
    │  └─ Scale/encode features
    │
    ├─ TraderPsychologyAI/src/model_utils.py
    │  └─ Load/save model, metadata
    │
    ├─ TraderPsychologyAI/src/evaluate.py
    │  └─ Calculate metrics, feature importance
    │
    └─ Output files:
       ├─ models/trained_model.pkl
       ├─ models/feature_columns.json
       ├─ models/model_metadata.json
       ├─ reports/training_metrics.json
       └─ reports/feature_importance.csv

Runtime ML Inference
    └─ TraderPsychologyAI/src/predict.py
       ├─ get_service() → Load trained_model.pkl
       ├─ predict_record() → sklearn RandomForest.predict()
       └─ Returns 6 psychology scores
          └─ Consumed by:
             ├─ psychology_predictor.py (score clamping)
             └─ hybridPsychologyService.py (blending with RL)


KEY IMPORT STATEMENTS
────────────────────

Backend services:
    from TraderPsychologyAI.src.config import MODEL_PATH, FEATURE_NAMES, TARGET_NAMES
    from TraderPsychologyAI.src.model_utils import load_metadata
    from TraderPsychologyAI.src.predict import get_service, predict_record

Frontend services:
    import { apiFetch } from "./apiClient";
    import { useAuth } from "../hooks/useAuth";
    import { subscribeBTCPrice } from "../services/priceService";


CIRCULAR DEPENDENCIES
─────────────────────

✓ None detected - Clean architecture

Potential issues:
    - hybridPsychologyService imports psychology_predictor
    - psychology_predictor imports feature_extractor
    - feature_extractor imports psychology_schema
    → Linear dependency chain, no cycles


FILE SIZE ESTIMATES
───────────────────

Small (<1KB):
  - database/connection.py, config.py, __init__.py files
  - Feature importance CSV (if few features)

Medium (1-10KB):
  - Most route files
  - Service files (feature_extractor, psychology_predictor, etc.)
  - Component files (OrderPanel, TradingJournal, etc.)
  - ML utility files (preprocess, feature_engineering)

Large (10-100KB):
  - Datasets: trader_psychology_dataset_10000.csv (~1-5MB raw)
  - Trained model: trained_model.pkl (350 trees, multioutput) (~50-200MB)
  - journalRepository.py (with schema generation)

Huge (>100MB):
  - trading_journal.db (grows with user trades)
  - psychology_profile.db (grows with predictions)
  - Trained RandomForest model pkl file
```

---

## 8. LEARNING ORDER - Study Sequence

### **BEGINNER LEVEL** (Foundation Understanding)

#### 1. **[frontend/src/App.jsx](frontend/src/App.jsx)** - START HERE ⭐
- **Why**: Understand the entire app structure at a glance
- **What it teaches**: 
  - React Router setup (3 routes: login, signup, terminal)
  - Authentication flow concept
  - Component hierarchy
- **Prerequisites**: None
- **Time to understand**: 5 minutes

#### 2. **[frontend/src/context/AuthContext.jsx](frontend/src/context/AuthContext.jsx)**
- **Why**: Understand how user state is managed globally
- **What it teaches**:
  - React Context API
  - localStorage persistence
  - User session management
- **Prerequisites**: App.jsx
- **Time to understand**: 10 minutes

#### 3. **[frontend/src/pages/Login.jsx](frontend/src/pages/Login.jsx)** → **[Signup.jsx](frontend/src/pages/Signup.jsx)**
- **Why**: Understand basic authentication UI
- **What it teaches**:
  - Form handling in React
  - Validation patterns
  - Error display
  - API calls from frontend
- **Prerequisites**: AuthContext.jsx
- **Time to understand**: 15 minutes

#### 4. **[backend/app.py](backend/app.py)**
- **Why**: Understand backend structure
- **What it teaches**:
  - FastAPI app setup
  - Route registration
  - Middleware configuration
  - Startup events
- **Prerequisites**: None
- **Time to understand**: 10 minutes

#### 5. **[backend/routes/auth.py](backend/routes/auth.py)**
- **Why**: Understand authentication endpoints
- **What it teaches**:
  - FastAPI route definition
  - Password hashing (PBKDF2)
  - Pydantic models for validation
  - Password verification
- **Prerequisites**: app.py
- **Time to understand**: 20 minutes

#### 6. **[backend/models/user.py](backend/models/user.py)**
- **Why**: Understand user data access layer
- **What it teaches**:
  - SQLite query patterns
  - Data serialization
  - User creation logic
- **Prerequisites**: auth.py
- **Time to understand**: 10 minutes

#### 7. **[backend/database/connection.py](backend/database/connection.py)**
- **Why**: Understand database setup
- **What it teaches**:
  - SQLite connection pooling
  - WAL mode benefits
  - Database schema initialization
  - User table structure
- **Prerequisites**: user.py
- **Time to understand**: 10 minutes

#### 8. **[frontend/src/utils/tradingCalculations.js](frontend/src/utils/tradingCalculations.js)**
- **Why**: Understand trading math
- **What it teaches**:
  - Leverage calculation
  - Margin requirements
  - PnL calculation
  - Position sizing
- **Prerequisites**: None
- **Time to understand**: 15 minutes

---

### **INTERMEDIATE LEVEL** (Core Trading Features)

#### 9. **[backend/services/tradeEngine.py](backend/services/tradeEngine.py)**
- **Why**: Understand how trades are executed
- **What it teaches**:
  - Trade lifecycle (open → closed)
  - Realized vs unrealized PnL
  - Trade data structure
  - Sequential ID generation
  - Trade history tracking
- **Prerequisites**: tradingCalculations.js
- **Time to understand**: 25 minutes

#### 10. **[backend/routes/trading.py](backend/routes/trading.py)**
- **Why**: Understand trading API endpoints
- **What it teaches**:
  - Buy/sell order endpoints
  - Trade exit handling
  - Input validation with Pydantic
  - Error handling
- **Prerequisites**: tradeEngine.py
- **Time to understand**: 10 minutes

#### 11. **[frontend/src/components/OrderPanel.jsx](frontend/src/components/OrderPanel.jsx)**
- **Why**: Understand order submission UI
- **What it teaches**:
  - Form input handling
  - Order preview calculation
  - Styling patterns (CSS-in-JS)
  - Real-time calculations
- **Prerequisites**: tradingCalculations.js, OrderPanel.jsx
- **Time to understand**: 20 minutes

#### 12. **[frontend/src/pages/TradingTerminal.jsx](frontend/src/pages/TradingTerminal.jsx)**
- **Why**: Understand main trading dashboard
- **What it teaches**:
  - Complex state management
  - Multiple component coordination
  - WebSocket subscription
  - Data flow between components
- **Prerequisites**: OrderPanel.jsx, TradingJournal.jsx
- **Time to understand**: 30 minutes

#### 13. **[backend/services/journalRepository.py](backend/services/journalRepository.py)**
- **Why**: Understand trade persistence
- **What it teaches**:
  - SQLite schema for trades
  - Upsert pattern (INSERT OR UPDATE)
  - Database indexing
  - User-scoped queries
- **Prerequisites**: connection.py
- **Time to understand**: 20 minutes

#### 14. **[backend/routes/journal.py](backend/routes/journal.py)**
- **Why**: Understand journal endpoints
- **What it teaches**:
  - GET/PUT endpoints
  - User ID extraction from headers
  - Error handling
  - Automatic psychology triggering
- **Prerequisites**: journalRepository.py
- **Time to understand**: 15 minutes

#### 15. **[frontend/src/components/TradingJournal.jsx](frontend/src/components/TradingJournal.jsx)**
- **Why**: Understand trade history display
- **What it teaches**:
  - Table rendering
  - Statistics calculation
  - Search/filter logic
  - CSV export
  - Performance considerations (useMemo)
- **Prerequisites**: TradingTerminal.jsx
- **Time to understand**: 25 minutes

#### 16. **[backend/routes/market.py](backend/routes/market.py)** + **[frontend/src/components/TradingViewChart.jsx](frontend/src/components/TradingViewChart.jsx)**
- **Why**: Understand real-time price data
- **What it teaches**:
  - Binance API integration
  - Candlestick data
  - Real-time chart library
  - WebSocket patterns
- **Prerequisites**: None
- **Time to understand**: 20 minutes

---

### **ADVANCED LEVEL** (AI/ML Psychology Features)

#### 17. **[backend/services/feature_extractor.py](backend/services/feature_extractor.py)**
- **Why**: Understand ML feature engineering
- **What it teaches**:
  - 42 feature definitions
  - Trade metrics calculation
  - Feature normalization
  - Data validation
  - Behavioral pattern extraction
- **Prerequisites**: tradeEngine.py, journalRepository.py
- **Time to understand**: 40 minutes

#### 18. **[backend/services/psychology_schema.py](backend/services/psychology_schema.py)**
- **Why**: Understand ML configuration
- **What it teaches**:
  - Feature/target definitions
  - Schema consistency
  - ML constants
- **Prerequisites**: feature_extractor.py
- **Time to understand**: 5 minutes

#### 19. **[TraderPsychologyAI/src/config.py](TraderPsychologyAI/src/config.py)**
- **Why**: Understand ML pipeline configuration
- **What it teaches**:
  - All ML constants in one place
  - Feature names order (critical for inference)
  - Target definitions
  - Model paths
  - Hyperparameters
- **Prerequisites**: psychology_schema.py
- **Time to understand**: 10 minutes

#### 20. **[TraderPsychologyAI/src/train.py](TraderPsychologyAI/src/train.py)**
- **Why**: Understand model training
- **What it teaches**:
  - RandomForest MultiOutput model
  - Train/test split
  - Cross-validation
  - Model evaluation
  - Hyperparameter tuning
- **Prerequisites**: config.py
- **Time to understand**: 30 minutes

#### 21. **[TraderPsychologyAI/src/feature_engineering.py](TraderPsychologyAI/src/feature_engineering.py)**
- **Why**: Understand derived feature creation
- **What it teaches**:
  - Feature combinations
  - Normalized scoring
  - Trade_Protection_Score calculation
  - Feature validation
- **Prerequisites**: train.py
- **Time to understand**: 20 minutes

#### 22. **[TraderPsychologyAI/src/preprocess.py](TraderPsychologyAI/src/preprocess.py)**
- **Why**: Understand data preprocessing
- **What it teaches**:
  - Label encoding for categorical features
  - Feature scaling (StandardScaler)
  - Feature/target splitting
- **Prerequisites**: feature_engineering.py
- **Time to understand**: 15 minutes

#### 23. **[backend/services/psychology_predictor.py](backend/services/psychology_predictor.py)**
- **Why**: Understand runtime model inference
- **What it teaches**:
  - Loading pickled models
  - Inference pipeline
  - Score clamping
  - Error handling
  - Model status checking
- **Prerequisites**: preprocess.py, config.py
- **Time to understand**: 20 minutes

#### 24. **[TraderPsychologyAI/src/predict.py](TraderPsychologyAI/src/predict.py)**
- **Why**: Understand inference service
- **What it teaches**:
  - Model singleton pattern
  - Feature validation
  - Prediction execution
- **Prerequisites**: psychology_predictor.py
- **Time to understand**: 15 minutes

#### 25. **[backend/services/reinforcementLearning.py](backend/services/reinforcementLearning.py)** ⭐ HARDEST
- **Why**: Understand behavioral tracking with RL
- **What it teaches**:
  - Temporal Difference (TD) learning
  - Q-value updates
  - Learning rate decay
  - Reward calculation
  - 8 behavioral dimensions
  - Clipping/normalization for stability
- **Prerequisites**: psychology_predictor.py, feature_extractor.py
- **Time to understand**: 60 minutes (complex math)
- **Skip if**: Short on time, understand rest first

#### 26. **[backend/services/hybridPsychologyService.py](backend/services/hybridPsychologyService.py)**
- **Why**: Understand psychology prediction orchestration
- **What it teaches**:
  - Blending RandomForest + RL
  - Psychology profile creation
  - RL state management
  - Trade analysis
- **Prerequisites**: psychology_predictor.py, reinforcementLearning.py
- **Time to understand**: 30 minutes

#### 27. **[backend/services/psychologyRepository.py](backend/services/psychologyRepository.py)**
- **Why**: Understand psychology persistence
- **What it teaches**:
  - Psychology database schema
  - RL state storage
  - Profile querying
- **Prerequisites**: connection.py
- **Time to understand**: 15 minutes

#### 28. **[backend/routes/psychology.py](backend/routes/psychology.py)**
- **Why**: Understand psychology API
- **What it teaches**:
  - Psychology endpoints
  - Model status checking
  - Prediction endpoint
  - Error handling
- **Prerequisites**: hybridPsychologyService.py, psychologyRepository.py
- **Time to understand**: 15 minutes

#### 29. **[frontend/src/components/TraderPsychology.jsx](frontend/src/components/TraderPsychology.jsx)**
- **Why**: Understand psychology display
- **What it teaches**:
  - Psychology score visualization
  - Score interpretation
  - UI/UX for metrics
- **Prerequisites**: routes/psychology.py
- **Time to understand**: 15 minutes

---

### **EXPERT LEVEL** (Integration & Testing)

#### 30. **[frontend/src/services/apiClient.js](frontend/src/services/apiClient.js)**
- **Why**: Understand HTTP communication
- **What it teaches**:
  - Fetch wrapper
  - CORS handling
  - Error handling
  - Request/response patterns
- **Prerequisites**: None
- **Time to understand**: 10 minutes

#### 31. **[frontend/src/services/authService.js](frontend/src/services/authService.js)**
- **Why**: Understand auth API calls
- **What it teaches**:
  - Login/signup/profile endpoints
  - Error handling patterns
- **Prerequisites**: apiClient.js
- **Time to understand**: 10 minutes

#### 32. **[frontend/src/services/tradeService.js](frontend/src/services/tradeService.js)**
- **Why**: Understand journal API calls
- **What it teaches**:
  - User ID header passing
  - Request/response patterns
- **Prerequisites**: apiClient.js
- **Time to understand**: 10 minutes

#### 33. **[frontend/src/services/psychologyService.js](frontend/src/services/psychologyService.js)**
- **Why**: Understand psychology API calls
- **What it teaches**:
  - Psychology prediction calls
  - Status checking
- **Prerequisites**: apiClient.js
- **Time to understand**: 10 minutes

#### 34. **[backend/tests/test_feature_extractor.py](backend/tests/test_feature_extractor.py)**
- **Why**: Understand testing patterns
- **What it teaches**:
  - Unit testing
  - Feature extraction validation
  - Mock data
- **Prerequisites**: feature_extractor.py
- **Time to understand**: 20 minutes

#### 35. **[scripts/dev.js](scripts/dev.js)**
- **Why**: Understand development environment
- **What it teaches**:
  - Running frontend + backend together
  - Development workflow
- **Prerequisites**: All above
- **Time to understand**: 10 minutes

---

## 9. SUMMARY - KEY TAKEAWAYS

### **Architecture Pattern**
- **Frontend**: React SPA with Context API for state, React Router for navigation
- **Backend**: FastAPI with modular services, SQLite for persistence
- **ML**: RandomForest + RL (temporal difference learning) for psychology prediction
- **Data Flow**: Trade submission → Journal persistence → Feature extraction → ML prediction → Psychology scores

### **Critical Files** (Must Read)
1. `App.jsx` - App structure
2. `app.py` - Backend setup
3. `TradingTerminal.jsx` - Main UI
4. `tradeEngine.py` - Trade execution
5. `feature_extractor.py` - Feature engineering
6. `train.py` - Model training
7. `hybridPsychologyService.py` - Psychology prediction

### **Technology Stack**
- React 19, FastAPI, SQLite, scikit-learn, Binance API
- 42 ML features, 6 psychology targets, RandomForest + RL

### **Common Patterns**
- **Frontend**: Components → Services → API → Backend
- **Backend**: Routes → Services → Database
- **ML**: Data → Features → Model → Prediction

### **Data Flow Summary**
```
User Action → Frontend → Backend API → Database/ML → Prediction → UI Update
```

