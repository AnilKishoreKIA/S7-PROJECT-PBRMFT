from database.connection import get_db_connection


INITIAL_ACCOUNT_VALUE = 100000.0


def serialize_user(row):
    if row is None:
        return None

    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "balance": row["balance"],
        "initial_balance": row["initial_balance"],
        "equity": row["equity"],
        "available_balance": row["available_balance"],
        "available_margin": row["available_margin"],
        "used_margin": row["used_margin"],
        "realized_pnl": row["realized_pnl"],
        "unrealized_pnl": row["unrealized_pnl"],
        "total_profit": row["total_profit"],
        "total_loss": row["total_loss"],
        "win_rate": row["win_rate"],
        "number_of_trades": row["number_of_trades"],
        "created_at": row["created_at"],
    }


def find_user_by_email(email):
    with get_db_connection() as connection:
        return connection.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
            (email,),
        ).fetchone()


def find_user_by_id(user_id):
    with get_db_connection() as connection:
        return connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def update_account_state(
    user_id,
    *,
    balance,
    equity,
    available_balance,
    available_margin,
    used_margin,
    realized_pnl,
    unrealized_pnl,
    total_profit,
    total_loss,
    win_rate,
    number_of_trades,
):
    with get_db_connection() as connection:
        connection.execute(
            """
            UPDATE users
            SET
                balance = ?,
                equity = ?,
                available_balance = ?,
                available_margin = ?,
                used_margin = ?,
                realized_pnl = ?,
                unrealized_pnl = ?,
                total_profit = ?,
                total_loss = ?,
                win_rate = ?,
                number_of_trades = ?
            WHERE id = ?
            """,
            (
                float(balance),
                float(equity),
                float(available_balance),
                float(available_margin),
                float(used_margin),
                float(realized_pnl),
                float(unrealized_pnl),
                float(total_profit),
                float(total_loss),
                float(win_rate),
                int(number_of_trades),
                user_id,
            ),
        )
        connection.commit()
        return find_user_by_id(user_id)


def create_user(username, email, password_hash):
    with get_db_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO users (
                username,
                email,
                password_hash,
                balance,
                initial_balance,
                equity,
                available_balance,
                available_margin,
                used_margin,
                realized_pnl,
                unrealized_pnl,
                total_profit,
                total_loss,
                win_rate,
                number_of_trades
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0)
            """,
            (
                username,
                email,
                password_hash,
                INITIAL_ACCOUNT_VALUE,
                INITIAL_ACCOUNT_VALUE,
                INITIAL_ACCOUNT_VALUE,
                INITIAL_ACCOUNT_VALUE,
                INITIAL_ACCOUNT_VALUE,
            ),
        )
        connection.commit()
        return find_user_by_id(cursor.lastrowid)
