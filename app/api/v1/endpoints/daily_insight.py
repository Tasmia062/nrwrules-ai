from fastapi import APIRouter, HTTPException
from app.services.daily_insight_service import get_daily_insight

router = APIRouter()

@router.get("/daily-insight")
def daily_insight(
    mode: str,
    pregnancy_week: int | None = None,
    postpartum_day: int | None = None
):
    try:
        insight = get_daily_insight(
            mode=mode,
            pregnancy_week=pregnancy_week,
            postpartum_day=postpartum_day
        )
        return {
            "mode": mode,
            "insight": insight
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))