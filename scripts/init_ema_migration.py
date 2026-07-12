from pathlib import Path
import sys
import sqlite3
import json

ROOT = Path(__file__).resolve().parents[1]
# make backend importable
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'backend'))

from services.riskManagementService import risk_status

DB = ROOT / 'backend' / 'trading_journal.db'
conn = sqlite3.connect(str(DB))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

updated = []

for row in cur.execute('SELECT user_id, level_progress_json FROM risk_management_state'):
    user_id = row['user_id']
    progress_raw = row['level_progress_json']
    try:
        progress = json.loads(progress_raw) if progress_raw else {}
    except Exception:
        progress = {}

    ema_history = progress.get('emaHistory') or []
    score_history = progress.get('scoreHistory') or []
    ema_sample_count = int(progress.get('emaSampleCount') or 0)

    if (not isinstance(ema_history, list) or len(ema_history) == 0) and ema_sample_count == 0:
        # determine account balance for call; try to find in users table
        bal = 100000.0
        try:
            u = cur.execute('SELECT balance FROM users WHERE id = ?', (user_id,)).fetchone()
            if u and u['balance'] is not None:
                bal = float(u['balance'])
        except Exception:
            pass

        status = risk_status(user_id=user_id, account_balance=bal)
        current_ema = status.get('currentEma') if status.get('currentEma') is not None else status.get('overallScore')
        overall = status.get('overallScore')
        if current_ema is None and overall is None:
            # nothing to persist
            continue
        # Prepare new progress
        new_progress = dict(progress)
        # set scoreHistory if missing
        if not isinstance(score_history, list) or len(score_history) == 0:
            if overall is not None:
                new_progress['scoreHistory'] = [overall]
            else:
                new_progress['scoreHistory'] = []
        # set emaHistory/current/previous
        if current_ema is not None:
            new_progress['emaHistory'] = [current_ema]
            new_progress['currentEma'] = current_ema
            new_progress['previousEma'] = current_ema
            new_progress['emaSampleCount'] = 1
        # persist
        cur.execute('UPDATE risk_management_state SET level_progress_json = ? WHERE user_id = ?', (json.dumps(new_progress), user_id))
        conn.commit()
        updated.append((user_id, current_ema))

conn.close()

print('Updated users:', updated)
