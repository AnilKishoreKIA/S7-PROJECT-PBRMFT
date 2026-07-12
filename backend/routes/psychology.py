from typing import Any

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from services.feature_extractor import completed_trades
from services.journalRepository import get_all_trades
from services.psychologyRepository import get_profile
from services.psychologyPredictionService import get_or_update_psychology_profile, predict_without_persistence
from services.psychology_predictor import model_status

router = APIRouter()


class TradeItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str | None = None
    symbol: str | None = None
    side: str | None = None
    qty: Any = None
    quantity: Any = None
    leverage: Any = None
    takeProfit: Any = None
    take_profit: Any = None
    tp: Any = None
    stopLoss: Any = None
    stop_loss: Any = None
    fill: Any = None
    price: Any = None
    pnl: Any = None
    placed: str | None = None
    closed: str | None = None
    exitReason: str | None = None
    status: str | None = None


class PsychologyRequest(BaseModel):
    trades: list[TradeItem] = Field(..., description="The full trade journal entries")


class PsychologyResponse(BaseModel):
    discipline: float
    fomo: float
    emotional: float
    revenge: float
    overtrading: float
    risk: float
    psychologyPerformance: float = 0
    performance_score: float = 0
    previousFactors: dict[str, Any] | None = None
    factorChanges: dict[str, Any] | None = None
    previousPsychologyPerformance: float = 0
    performanceChange: float = 0
    analyzed_trades: int = 0
    rf_prediction: dict[str, Any] | None = None
    rl_insights: dict[str, Any] | None = None
    rl_state: dict[str, Any] | None = None
    trade_analyses: list[dict[str, Any]] | None = None


class ModelStatusResponse(BaseModel):
    loaded: bool
    path: str
    error: str | None
    version: str | None = None


@router.get("/status", response_model=ModelStatusResponse)
def status() -> dict[str, Any]:
    return model_status()


@router.post("/predict", response_model=PsychologyResponse)
def predict(payload: PsychologyRequest) -> PsychologyResponse:
    trades = [trade.model_dump(exclude_none=True) for trade in payload.trades]
    filled_trades = completed_trades(trades)
    if not filled_trades:
        raise HTTPException(status_code=422, detail="At least one filled trade is required.")

    try:
        prediction = predict_without_persistence(trades)
        # FIX: set analyzed_trades ON the dict instead of passing it a second
        # time as a kwarg. The old code did PsychologyResponse(**prediction,
        # analyzed_trades=...) and prediction ALREADY contained analyzed_trades
        # -> duplicate keyword argument -> TypeError -> swallowed -> 500 on
        # every predict call.
        prediction["analyzed_trades"] = len(filled_trades)
        return PsychologyResponse(**prediction)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Psychology prediction failed.") from exc


@router.get("/latest", response_model=PsychologyResponse)
def latest(x_user_id: str | None = Header(default=None, alias="X-User-Id")) -> PsychologyResponse:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID is required.")

    try:
        user_id = int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID format.") from None

    try:
        trades = get_all_trades(user_id)
        filled_trades = completed_trades(trades)
        stored_profile = get_profile(user_id)

        if not filled_trades:
            if stored_profile:
                profile = stored_profile
            else:
                raise HTTPException(status_code=422, detail="At least one filled trade is required.")
        else:
            profile = get_or_update_psychology_profile(user_id, trades)

        return PsychologyResponse(
            discipline=profile.get("discipline", 0),
            fomo=profile.get("fomo", 0),
            emotional=profile.get("emotional", 0),
            revenge=profile.get("revenge", 0),
            overtrading=profile.get("overtrading", 0),
            risk=profile.get("risk", 0),
            psychologyPerformance=profile.get("psychologyPerformance", profile.get("performanceScore", 0)),
            performance_score=profile.get("psychologyPerformance", profile.get("performanceScore", 0)),
            previousFactors=profile.get("previousFactors"),
            factorChanges=profile.get("factorChanges"),
            previousPsychologyPerformance=profile.get("previousPsychologyPerformance", profile.get("previousPerformanceScore", 0)),
            performanceChange=profile.get("performanceChange", 0),
            analyzed_trades=profile.get("analyzedTrades", len(filled_trades)),
            rf_prediction=profile.get("rfPrediction"),
            rl_insights=profile.get("rlInsights"),
            rl_state=profile.get("rlState"),
            trade_analyses=profile.get("tradeAnalyses"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Psychology prediction failed.") from exc
