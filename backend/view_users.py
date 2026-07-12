import sqlite3
from database.connection import get_db_connection

print("=" * 60)
print("REGISTERED USERS")
print("=" * 60)

try:
    with get_db_connection() as conn:
        cursor = conn.execute(
            "SELECT id, username, email, balance, equity, created_at FROM users"
        )
        rows = cursor.fetchall()
        
        if not rows:
            print("No users found.")
        else:
            for row in rows:
                print(f"\nUser ID: {row['id']}")
                print(f"  Name: {row['username']}")
                print(f"  Email: {row['email']}")
                print(f"  Balance: ${row['balance']:,.2f}")
                print(f"  Equity: ${row['equity']:,.2f}")
                print(f"  Created: {row['created_at']}")
        
        print("\n" + "=" * 60)
        print(f"Total Users: {len(rows)}")
        print("=" * 60)
        
except Exception as e:
    print(f"Error: {e}")
