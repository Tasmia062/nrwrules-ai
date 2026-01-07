from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator
from typing import Literal, Optional
from app.ai.agent.graph import app_graph

router = APIRouter()

class ChatRequest(BaseModel):
    user_id: str
    message: str
    mode: Literal["pregnancy", "postpartum"]

    # Pregnancy
    pregnancy_week: Optional[int] = Field(None, ge=1, le=42)

    # Postpartum
    postpartum_day: Optional[int] = Field(None, ge=1, le=365)
    delivery_type: Optional[Literal["vaginal", "cesarean"]] = None

    language: Optional[str] = "de"
    country: Optional[str] = None

    @model_validator(mode="after")
    def validate_mode_fields(self):
        if self.mode == "pregnancy":
            if self.pregnancy_week is None:
                raise ValueError("pregnancy_week is required for pregnancy mode")
            if self.postpartum_day is not None or self.delivery_type is not None:
                raise ValueError("postpartum fields are not allowed in pregnancy mode")

        if self.mode == "postpartum":
            if self.postpartum_day is None:
                raise ValueError("postpartum_day is required for postpartum mode")
            if self.pregnancy_week is not None:
                raise ValueError("pregnancy_week is not allowed in postpartum mode")
            if self.delivery_type is None:
                raise ValueError("delivery_type is required for postpartum mode")

        return self


@router.post("/chat")
async def chat(payload: ChatRequest):
    try:
        result = await app_graph.ainvoke({
            "user_id": payload.user_id,
            "message": payload.message,
            "mode": payload.mode,
            "pregnancy_week": payload.pregnancy_week,
            "postpartum_day": payload.postpartum_day,
            "delivery_type": payload.delivery_type,
            "language": payload.language,
            "country": payload.country,
        })

        return {
            "provider": "azure_openai",
            "response": result["response"]
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))