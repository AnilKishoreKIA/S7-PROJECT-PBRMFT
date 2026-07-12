from pathlib import Path
import sys
root = Path('backend').resolve()
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
from routes.trading import buy_order, TradeRequest

payload = TradeRequest(symbol='BTCUSDT', price=61000, quantity=0.001, leverage=25, takeProfit=None, stopLoss=None, accountBalance=100000)
print('payload OK')
try:
    result = buy_order(payload, x_user_id='4')
    print('result', result)
except Exception as exc:
    import traceback
    traceback.print_exc()
