from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query

from services.accountService import sync_account_state

router = APIRouter()


def _user_id(x_user_id: str | None) -> int:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID is required.")
    try:
        return int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID format.") from None


@router.get("/summary")
def summary(
    current_price: float | None = Query(default=None, gt=0),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    return sync_account_state(_user_id(x_user_id), current_price=current_price)
