import os

from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from langgraph.store.mongodb import MongoDBStore
from langgraph.checkpoint.mongodb import MongoDBSaver
from pymongo import AsyncMongoClient
from langmem import create_memory_store_manager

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
_memory_manager = None
_checkpointer = None
_mongo_client = None


# =========================
# STATE
# =========================
class ChatState(TypedDict):
    user_id: str
    message: str
    mode: str                 # "pregnancy" | "postpartum"
    pregnancy_week: int | None
    postpartum_day: int | None
    delivery_type: str | None  # "vaginal" | "cesarean"
    language: str | None       # "de" | "en"
    country: str | None        # "DE" | "AT" | "CH" 
    memories: str
    response: str
    is_emergency: bool #REQUIRED 


def build_config(user_id: str):
    return {
        "configurable": {
            "thread_id": user_id,
            "checkpoint_ns": "mamabot",
        }
    }

def get_memory_manager():
    global _memory_manager

    if _memory_manager is None:
        # Set env for Azure embedding
        os.environ["AZURE_OPENAI_API_KEY"] = settings.AZURE_OPENAI_API_KEY
        os.environ["AZURE_OPENAI_ENDPOINT"] = settings.AZURE_OPENAI_ENDPOINT
        os.environ["OPENAI_API_VERSION"] = settings.AZURE_OPENAI_API_VERSION

        if _mongo_client is None:
            _mongo_client = AsyncMongoClient(settings.MONGODB_URI)

        # Create MongoDB store for LangMem
        store = MongoDBStore(
            _mongo_client,
            db_name=settings.MONGODB_DB,
            collection_name=settings.MONGODB_COLLECTION,
            #ensure_indexes=False,
        )


        _memory_manager = create_memory_store_manager(
            f"azure_openai:{settings.AZURE_EMBEDDING_DEPLOYMENT}",
            store=store,
            namespace=("mamabot_memories", "{thread_id}"),
        )
        print("[get_memory_manager] LangMem MongoDB memory initialized")

    return _memory_manager

# ======================================================
# MONGODB CHECKPOINTER
# ======================================================
def get_checkpointer():
    global _checkpointer, _mongo_client

    if _checkpointer is None:
        if _mongo_client is None:
            _mongo_client = AsyncMongoClient(settings.MONGODB_URI)

        _checkpointer = MongoDBSaver(
            _mongo_client,
            db_name=settings.MONGODB_DB,
        )

    return _checkpointer


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    mem_manager = get_memory_manager()
    try:
        memories = await mem_manager.asearch(
            query=state["message"],
            config=build_config(state["user_id"]),
        )
        state["memories"] = memories or ""
    except Exception as e:
        print(f"[load_memory] failed: {e}")
        state["memories"] = ""
    return state


# =========================
# EMERGENCY NODE (NO AI)
# =========================
async def emergency_node(state: ChatState):
    state["is_emergency"] = True
    return state

# =========================
# NODE: LLM
# =========================
async def llm_node(state: ChatState):
    # 🔴 HARD STOP — BEFORE AI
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
    country = state.get("country")
    mode = state["mode"]
    language = state.get("language") or "de"
    memories = state.get("memories") or ""

    # Access pregnancy_week and postpartum_day safely
    pregnancy_week = state.get("pregnancy_week")
    postpartum_day = state.get("postpartum_day")
    delivery_type = state.get("delivery_type") or "vaginal"
    
    risk_level = classify_risk(message)

    # -------------------------
    # PREGNANCY
    # -------------------------
    if mode == "pregnancy":
        pregnancy_week = state.get("pregnancy_week") or 12
        rules = pregnancy_insights_by_week(pregnancy_week)
        phase = rules["phase"]

        prompt = f"""
You are Mamabot, a safe pregnancy support assistant.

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

    # -------------------------
    # POSTPARTUM
    # -------------------------
    elif mode == "postpartum":
        postpartum_day = state.get("postpartum_day") or 1
        rules = postpartum_insights_by_day(postpartum_day, delivery_type)
        phase = rules["phase"]

        prompt = f"""
You are Mamabot, a safe postpartum support assistant.

Relevant memory:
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
    validated = validate_response(raw, phase=phase)

    state["response"] = validated
    return state

# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    if state.get("is_emergency"):
        return state
    mem_manager = get_memory_manager()
    try:
        await mem_manager.ainvoke(
            {
                "messages": [
                    {"role": "user", "content": state["message"]},
                    {"role": "assistant", "content": state["response"]},
                ]
            },
            config=build_config(state["user_id"]),
        )
    except Exception as e:
        print(f"[persist_memory] failed: {e}")
    return state


# =========================
# GRAPH INIT (WITH MONGODB CHECKPOINTER)
# =========================
def initialize_graph():
    global _app_graph

    if _app_graph is not None:
        return

    # Build the graph
    graph = StateGraph(ChatState)
    graph.add_node("load_memory", load_memory)
    graph.add_node("llm", llm_node)
    graph.add_node("save_memory", persist_memory)

    graph.set_entry_point("load_memory")
    graph.add_edge("load_memory", "llm")
    graph.add_edge("llm", "save_memory")
    graph.add_edge("save_memory", END)

    _app_graph = graph.compile(
        checkpointer=get_checkpointer()
    )

def get_app_graph():
    if _app_graph is None:
        raise RuntimeError("Graph not initialized")
    return _app_graph