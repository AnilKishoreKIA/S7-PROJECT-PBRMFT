import requests
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()
BINANCE_API_URL = "https://api.binance.com/api/v3"
SUPPORTED_INTERVALS = {"1m", "5m", "15m", "30m", "1h", "4h", "1d"}


@router.get("/btc-price")
def btc_price() -> dict:
    try:
        response = requests.get(
            f"{BINANCE_API_URL}/ticker/price?symbol=BTCUSDT",
            timeout=5,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Unable to fetch BTC price") from exc


@router.get("/candles")
def candles(
    symbol: str = Query(default="BTCUSDT", pattern=r"^[A-Z0-9]{5,20}$"),
    interval: str = Query(default="30m"),
    limit: int = Query(default=100, ge=20, le=500),
) -> list:
    if interval not in SUPPORTED_INTERVALS:
        raise HTTPException(status_code=400, detail="Unsupported candle interval.")

    try:
        response = requests.get(
            f"{BINANCE_API_URL}/klines",
            params={"symbol": symbol, "interval": interval, "limit": limit},
            timeout=8,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Unable to fetch market candles.") from exc
