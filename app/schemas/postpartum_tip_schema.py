from pydantic import BaseModel, Field
from typing import Literal

class DailyPostpartumTipRequest(BaseModel):
    user_id: str | None = None
    day: int = Field(..., description="Postpartum day, e.g., 1, 2, 10, 30")
    delivery_type: Literal["vaginal", "cesarean"]
    language: str = "en"

class DailyPostpartumTipResponse(BaseModel):
    tip: str
    description: str
