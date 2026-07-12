from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
# Ensure backend and AI package are importable
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'backend'))

from services.riskManagementService import risk_status


if __name__ == '__main__':
    # choose user_id that had empty EMA history (from inspection)
    user_id = 4
    result = risk_status(user_id=user_id, account_balance=100000.0)
    # print a compact view
    print('user_id:', user_id)
    print('currentEma:', result.get('currentEma'))
    print('emaHistory (len):', len(result.get('emaHistory', [])))
    print('overallScore:', result.get('overallScore'))
    print('levelKey:', result.get('levelKey'))
    print('tradingAvailability:', result.get('tradingAvailability'))
    print('presentation.activeLevel:', result.get('presentation', {}).get('activeLevel'))
