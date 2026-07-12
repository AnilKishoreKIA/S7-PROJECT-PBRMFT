import sys
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from services.psychology_predictor import model_status
from services.psychologyPredictionService import predict_without_persistence

print('MODEL_STATUS:', model_status())

trades = [
    {
        'id': '1',
        'symbol': 'BTCUSDT',
        'side': 'buy',
        'qty': 0.1,
        'leverage': 1,
        'fill': 30000,
        'status': 'filled',
        'pnl': 100,
        'placed': '2026-07-11T00:00:00',
        'closed': '2026-07-11T01:00:00',
        'exitReason': 'Take Profit',
        'tp': 30500,
        'sl': 29500,
        'TP_Used': True,
        'SL_Used': False,
    }
]

prediction = predict_without_persistence(trades)
print('PREDICTION_KEYS:', sorted(prediction.keys()))
print('PREDICTION:', json.dumps(prediction, indent=2))
