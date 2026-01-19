import os
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
#from langgraph.store.mongodb import MongoDBStore
#from langgraph.checkpoint.mongodb import MongoDBSaver
#from pymongo import MongoClient
#from langmem import create_memory_store_manager
#from langchain.chat_models import init_chat_model
from app.db.memory_repo import load_recent_memories, save_memory
from app.ai.agent.insights_rules import (
    pregnancy_insights_by_week,
    postpartum_insights_by_day,
)
from app.services.azure_client import generate_with_azure
from app.ai.safety.risk_classifier import classify_risk
from app.ai.safety.emergency_detector import detect_emergency
from app.ai.safety.output_guard import validate_response
from app.core.config import settings


# =========================
# GLOBAL VARIABLES
# =========================
_app_graph = None
#_memory_manager = None
#_checkpointer = None
#_mongo_client = None


# =========================
# STATE
# =========================
class ChatState(TypedDict):
    user_id: str
    message: str
    mode: str
    pregnancy_week: int | None
    postpartum_day: int | None
    delivery_type: str | None
    language: str | None
    country: str | None
    tone_of_ai: str | None
    support_type: str | None
    dietary_preference: str | None
    memories: str
    response: str
    is_emergency: bool
    db: object # AsyncSession injected from FastAPI


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    state["memories"] = await load_recent_memories(
        db=state["db"],
        user_id=state["user_id"],
    )
    print("LOADED MEMORIES:", state["memories"])
    return state


# =========================
# NODE: LLM
# =========================
async def llm_node(state: ChatState):
    emergency = detect_emergency(
        state["message"],
        state.get("country"),
        state.get("language"),
    )
    if emergency["is_emergency"]:
        state["response"] = emergency["response"]
        state["is_emergency"] = True
        return state

    if "is_emergency" not in state:
        state["is_emergency"] = False
    
    message = state["message"]
    mode = state["mode"]
    language = state.get("language") or "de"
    memories = state.get("memories", "") 
    pregnancy_week = state.get("pregnancy_week")
    postpartum_day = state.get("postpartum_day")
    delivery_type = state.get("delivery_type") or "vaginal"
    tone = state.get("tone_of_ai") or "empathetic"
    support = state.get("support_type") or "emotional"
    diet = state.get("dietary_preference") or "no_restriction"



    classify_risk(message)

    if mode == "pregnancy":
        pregnancy_week = pregnancy_week or 12
        rules = pregnancy_insights_by_week(pregnancy_week)
        phase = rules["phase"]

        prompt = f"""
You are Mamabot, a safe pregnancy support assistant.

Conversation style:
- Tone: {tone}
- Support type: {support}

Dietary constraints (STRICT):
- Dietary preference: {diet}
- Do NOT suggest foods outside this preference
- Avoid raw, undercooked, or unpasteurized foods
- No calories, grams, supplements, or medical claims

Relevant memory:
{memories}

Pregnancy context (STRICT):
- Week: {pregnancy_week}
- Trimester: {phase}
- Allowed focus: {", ".join(rules["focus"])} 
- Forbidden topics: {", ".join(rules["avoid"])}

User message:
"{message}"

Rules:
- Empathetic
- 3–5 bullet points
- No diagnosis
- No medication
"""

    elif state[mode] == "postpartum":
        postpartum_day = postpartum_day or 1
        rules = postpartum_insights_by_day(postpartum_day, delivery_type)
        phase = rules["phase"]

        prompt = f"""
You are Mamabot, a safe postpartum support assistant.

Conversation style:
- Tone: {tone}
- Support type: {support}

Dietary constraints (STRICT):
- Dietary preference: {diet}
- Do NOT suggest foods outside this preference
- Avoid raw, undercooked, or unpasteurized foods
- No calories, grams, supplements, or medical claims

Known user memory:
{memories}

Postpartum context (STRICT):
- Day: {postpartum_day}
- Phase: {phase}
- Delivery type: {delivery_type}
- Allowed focus: {", ".join(rules["focus"])} 
- Forbidden topics: {", ".join(rules["avoid"])}

User message:
"{message}"

Rules:
- Empathetic
- Recovery-focused
- 3–5 bullet points
- No diagnosis
- No medication
"""
    else:
        raise ValueError(f"Invalid mode: {mode}")

    raw = generate_with_azure(prompt)
    print("LLM RAW RESPONSE:", raw)
    validated = validate_response(raw, phase=phase)

    state["response"] = validated
    return state


# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    if not state.get("is_emergency"):
        await save_memory(
            db=state["db"],
            user_id=state["user_id"],
            content=f"User: {state['message']}\nBot: {state['response']}",
        )
    return state


# =========================
# GRAPH INIT
# =========================
def build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("load_memory", load_memory)
    graph.add_node("llm", llm_node)
    graph.add_node("save_memory", persist_memory)

    graph.set_entry_point("load_memory")
    graph.add_edge("load_memory", "llm")
    graph.add_edge("llm", "save_memory")
    graph.add_edge("save_memory", END)

    return graph.compile()


def initialize_graph():
    global _app_graph
    if _app_graph is None:
        _app_graph = build_graph()


def get_app_graph():
    if _app_graph is None:
        raise RuntimeError("Graph not initialized")
    return _app_graph