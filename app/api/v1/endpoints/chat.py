from fastapi import APIRouter
from pydantic import BaseModel
from app.ai.agent.graph import app_graph

router = APIRouter()


class ChatRequest(BaseModel):
    user_id: str
    message: str
    pregnancy_week: int #| None = None


@router.post("/chat")
async def chat(req: ChatRequest):
    result = await app_graph.ainvoke({
        "user_id": req.user_id,
        "pregnancy_week": req.pregnancy_week,
        "message": req.message,
        "memories": "",
        "response": ""
    })

    return {
        "provider": "gemini",
        "response": result["response"]
    }

