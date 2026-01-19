from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from app.ai.agent.graph import get_app_graph, initialize_graph
from app.constants.dietary_preferences import DietaryPreference
from app.db.database import get_db
from app.schemas.personalized import (
    AITone,
    SupportType
)

router = APIRouter(tags=["MamaBot"])

# Global flag to ensure graph is initialized only once
_graph_initialized = False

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

    tone_of_ai: Optional[AITone] = AITone.EMPATHETIC
    support_type: Optional[SupportType] = SupportType.EMOTIONAL
    dietary_preference: Optional[DietaryPreference] = DietaryPreference.NO_RESTRICTION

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
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    global _graph_initialized
    
    try:
        # 🔹 Initialize graph on first request (lazy initialization)
        if not _graph_initialized:
            initialize_graph()
            _graph_initialized = True
        
        # 🔹 Get the compiled graph (synchronous)
        graph = get_app_graph()
        
        config = {"configurable": {"thread_id": payload.user_id}}
        
        state_input = {
            "user_id": payload.user_id,
            "message": payload.message,
            "mode": payload.mode,
            "pregnancy_week": payload.pregnancy_week,
            "postpartum_day": payload.postpartum_day,
            "delivery_type": payload.delivery_type,
            "language": payload.language,
            "country": payload.country,
            "is_emergency": False,
            "db": db,  # <-- add this
        }
        result = await graph.ainvoke(state_input, config=config)

        return {
            "provider": "azure_openai",
            "response": result["response"],
            "is_emergency": result.get("is_emergency")
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Log the full error for debugging
        import traceback
        print(f"Error in chat endpoint: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")