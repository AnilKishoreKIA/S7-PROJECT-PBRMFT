import sqlite3, json
from pathlib import Path
DB = Path(__file__).resolve().parents[1] / 'backend' / 'trading_journal.db'
conn = sqlite3.connect(str(DB))
conn.row_factory = sqlite3.Row
cur = conn.cursor()
for row in cur.execute('SELECT user_id, trader_level, level_progress_json FROM risk_management_state'):
    user = row['user_id']
    level = row['trader_level']
    lp = row['level_progress_json']
    try:
        lpj = json.loads(lp) if lp else {}
    except Exception:
        lpj = {'raw': lp}
    print(f'user={user} level={level} currentEma={lpj.get("currentEma")} previousEma={lpj.get("previousEma")} emaSampleCount={lpj.get("emaSampleCount")} scoreHistoryLen={len(lpj.get("scoreHistory", []))} scoreHistoryLast={lpj.get("scoreHistory",[])[-1] if lpj.get("scoreHistory") else None}')
conn.close()
