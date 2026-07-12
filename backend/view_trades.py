import sqlite3
from services.journalRepository import get_connection

print("=" * 80)
print("USER TRADES JOURNAL")
print("=" * 80)

try:
    with get_connection() as conn:
        # Get all trades grouped by user
        cursor = conn.execute(
            """
            SELECT user_id, COUNT(*) as trade_count, 
                   SUM(CASE WHEN status='filled' THEN pnl ELSE 0 END) as total_pnl
            FROM trades
            GROUP BY user_id
            """
        )
        user_summaries = cursor.fetchall()
        
        if not user_summaries:
            print("No trades found.")
        else:
            for summary in user_summaries:
                user_id = summary['user_id']
                trade_count = summary['trade_count']
                total_pnl = summary['total_pnl'] or 0
                
                print(f"\n--- USER {user_id} ---")
                print(f"Total Trades: {trade_count}")
                print(f"Total P&L: ${total_pnl:,.2f}")
                
                # Get individual trades
                cursor2 = conn.execute(
                    """
                    SELECT id, symbol, side, qty, leverage, fill, status, pnl, placed
                    FROM trades
                    WHERE user_id = ?
                    ORDER BY placed DESC
                    """,
                    (user_id,)
                )
                trades = cursor2.fetchall()
                
                if trades:
                    print("\n  Trades:")
                    for trade in trades:
                        print(f"    [{trade['id']}] {trade['symbol']} {trade['side'].upper()}")
                        print(f"      Qty: {trade['qty']}, Price: {trade['fill']}, Leverage: {trade['leverage']}x")
                        print(f"      Status: {trade['status']}, P&L: ${trade['pnl'] or 0:,.2f}")
        
        print("\n" + "=" * 80)
        
except Exception as e:
    print(f"Error: {e}")
