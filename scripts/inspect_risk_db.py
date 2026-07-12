import sqlite3, json
from pathlib import Path
DB = Path(__file__).resolve().parents[1] / 'backend' / 'trading_journal.db'
print('DB path:', DB)
conn = sqlite3.connect(str(DB))
conn.row_factory = sqlite3.Row
cur = conn.cursor()
print('\nRisk management rows:')
for row in cur.execute('SELECT user_id, trader_level, cooldown_until, permissions_json, restrictions_json, recommendations_json, validation_state_json, level_progress_json, consecutive_clean_trades, last_completed_trade_id FROM risk_management_state'):
    print(dict(row))

print('\nPsychology profiles:')
for row in cur.execute('SELECT user_id, profile_json FROM psychology_profiles'):
    try:
        print({'user_id': row['user_id'], 'profile': json.loads(row['profile_json'])})
    except Exception as e:
        print({'user_id': row['user_id'], 'profile_raw': row['profile_json'], 'error': str(e)})

print('\nPsychology predictions sample:')
for row in cur.execute('SELECT user_id, trade_id, combined_prediction_json FROM psychology_predictions LIMIT 5'):
    print({'user_id': row['user_id'], 'trade_id': row['trade_id'], 'combined': row['combined_prediction_json']})

conn.close()
