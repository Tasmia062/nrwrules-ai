from fastapi import APIRouter, HTTPException, Query
from app.services.daily_insight_service import get_daily_insight

router = APIRouter(tags=["Daily Insight (pregnancy & postpartum)"])

@router.get("/daily-insight")
def daily_insight(
    mode: str = Query(..., description="pregnancy | postpartum"),
    language: str = Query(
        "de",
        description="Response language: 'de' (German) or 'en' (English)",
    ),
    pregnancy_week: int | None = Query(
        None,
        description="Required if mode=pregnancy",
    ),
    postpartum_day: int | None = Query(
        None,
        description="Required if mode=postpartum",
    ),
    delivery_type: str | None = Query(
        None,
        description="Required if mode=postpartum: vaginal | cesarean",
    ),
):
    try:
        insight = get_daily_insight(
            mode=mode,
            language=language,
            pregnancy_week=pregnancy_week,
            postpartum_day=postpartum_day,
            delivery_type=delivery_type,
        )

        return {
            "mode": mode,
            "language": language,
            "insight": insight,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
