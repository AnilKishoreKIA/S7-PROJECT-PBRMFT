from fastapi import APIRouter

router = APIRouter()


@router.get("/heart-rate")
def heart_rate() -> dict[str, int | str]:
    return {
        "heartRate": 74,
        "emotion": 26,
        "status": "Normal",
    }
