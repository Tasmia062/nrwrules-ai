from fastapi import APIRouter, Query
from app.schemas.postpartum_tip_schema import DailyPostpartumTipResponse
from app.services.postpartum_tip_service import generate_daily_tip

router = APIRouter(tags=["Postpartum Tips"])

@router.get("/postpartum/daily-tip", response_model=DailyPostpartumTipResponse)
async def daily_postpartum_tip(
    user_id: str = Query(..., description="User ID"),
    day: int = Query(..., description="Postpartum day, e.g., 1, 2, 10, 30"),
    delivery_type: str = Query(..., pattern="^(vaginal|cesarean)$", description="Delivery type"),
    language: str = Query("en", description="Language code, e.g., 'en' or 'de'"),
):
    """
    Returns a short daily tip for postpartum recovery (2-3 lines) 
    and a detailed description based on day and delivery type.
    """
    tip, description = generate_daily_tip(user_id=user_id, day=day, delivery_type=delivery_type, language=language)
    return DailyPostpartumTipResponse(tip=tip, description=description)

