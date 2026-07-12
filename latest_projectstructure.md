# Latest Project Structure

> Generated from the workspace root of `S7 PROJECT`.

## Top-level

- API_AUDIT.md
- API_RUNTIME_AUDIT.md
- ARCHITECTURE.md
- AUTHENTICATION_MODULE_REPORT.md
- DEBUG_REPORT.md
- FINAL_VERIFICATION.md
- FOLDER_STRUCTURE_FOR_AI_TRAINING.txt
- package-lock.json
- package.json
- PROJECT_ARCHITECTURE.md
- RUNTIME_DEBUG_REPORT.md
- scripts/
- tmp_ml_pipeline_verify.py
- TraderPsychologyAI/
- backend/
- frontend/

## backend/

- app.py
- config.py
- debug_trade.py
- package.json
- requirements.txt
- trading_app.db
- trading_journal.db
- trading_journal.db-shm
- trading_journal.db-wal
- venv/
- view_trades.py
- view_users.py
- models/
  - user.py
- routes/
  - account.py
  - auth.py
  - heartRate.py
  - journal.py
  - market.py
  - psychology.py
  - riskManagement.py
  - trading.py
- services/
  - accountService.py
  - binanceService.py
  - capitalAllocator.py
  - database/
    - connection.py
  - encoding.py
  - feature_extractor.py
  - heartRateAnalyzer.py
  - journalRepository.py
  - mlPredictor.py
  - position_utils.py
  - psychologyEngine.py
  - psychologyPredictionService.py
  - psychologyRepository.py
  - psychology_predictor.py
  - psychology_schema.py
  - reinforcementLearning.py
  - riskManagementConfig.py
  - riskManagementService.py
  - tradeEngine.py
  - utils.py
- tests/
  - database/
    - connection.py
  - test_account_service.py
  - test_feature_extractor.py
  - test_psychology_prediction_service.py
  - test_risk_management_service.py

## frontend/

- .github/
- .gitignore
- dist/
- eslint.config.js
- index.html
- package-lock.json
- package.json
- README.md
- public/
- src/
  - App.css
  - App.jsx
  - index.css
  - main.jsx
  - assets/
  - components/
    - OrderPanel.jsx
    - ProtectedRoute.jsx
    - PublicRoute.jsx
    - Reports.jsx
    - Reports.module.css
    - TraderPsychology.jsx
    - TradingJournal.jsx
    - TradingViewChart.jsx
  - context/
    - AuthContext.jsx
  - hooks/
    - useAuth.js
  - pages/
  - services/
  - utils/
- vite.config.js

## TraderPsychologyAI/

- __init__.py
- data/
  - processed/
    - trader_psychology_dataset_10000_processed.csv
  - raw/
    - trader_psychology_dataset_10000.csv
- models/
  - feature_columns.json
  - label_encoders.pkl
  - model_metadata.json
  - psychology_model.pkl
- reports/
  - evaluation_report.xlsx
  - feature_importance.csv
  - training_metrics.json
  - validation_report.xlsx
- src/
  - __init__.py
  - common_utils.py
  - config.py
  - evaluate.py
  - feature_engineering.py
  - model_utils.py
  - predict.py
  - preprocess.py
  - reporting.py
  - train.py
  - validate_dataset.py

## scripts/

- call_risk_status.py
- dev.js
- init_ema_migration.py
- inspect_risk_db.py
- inspect_risk_progress.py

---

Notes:
- Generated structure excludes generated environments and dependency directories such as `node_modules/`, `.git/`, and `__pycache__/` for brevity.
- If you want an expanded tree including hidden/generated directories, let me know.
