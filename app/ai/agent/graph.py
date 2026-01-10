import os
import re
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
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
_memory_manager = None
_app_graph = None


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
    memories: str
    response: str
    country: str | None
    is_emergency: bool #REQUIRED 


def get_memory_manager():
    global _memory_manager

    if _memory_manager is None:
        # Set env for Azure embedding
        os.environ["AZURE_OPENAI_API_KEY"] = settings.AZURE_OPENAI_API_KEY
        os.environ["AZURE_OPENAI_ENDPOINT"] = settings.AZURE_OPENAI_ENDPOINT
        os.environ["OPENAI_API_VERSION"] = settings.AZURE_OPENAI_API_VERSION

        try:
            # ✅ Only positional for model, namespace is keyword-only
            _memory_manager = create_memory_store_manager(
                f"azure_openai:{settings.AZURE_EMBEDDING_DEPLOYMENT}",
                namespace=("mamabot_memories", "{langgraph_user_id}")
            )
        except Exception as e:
            # 🔴 Fail early and log
            print(f"[get_memory_manager] Failed to create memory manager: {e}")
            _memory_manager = None

        if _memory_manager is None:
            # This will prevent further crashing
            print("[get_memory_manager] Warning: memory manager is None. Memory will be skipped.")

    return _memory_manager


def build_config(user_id: str):
    return {
        "configurable": {
            "langgraph_user_id": user_id,
            "thread_id": user_id,
        }
    }


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    mem_manager = get_memory_manager()
    if not mem_manager or not hasattr(mem_manager, "asearch"):
        # Memory manager missing → skip memory
        state["memories"] = ""
        return state

    try:
        memories = await mem_manager.asearch(
            query=state["message"],
            config=build_config(state["user_id"]),
        )
        state["memories"] = memories or ""
    except Exception as e:
        print(f"[load_memory] Memory fetch failed: {e}")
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

    # Access pregnancy_week and postpartum_day safely
    pregnancy_week = state.get("pregnancy_week")
    postpartum_day = state.get("postpartum_day")
    delivery_type = state.get("delivery_type") or "vaginal"
    language = state.get("language") or "de"
    memories = state.get("memories") or ""
    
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
    if not mem_manager or not hasattr(mem_manager, "ainvoke"):
        print("[persist_memory] Memory manager missing → skipping save")
        return state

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
        print(f"[persist_memory] Memory save failed: {e}")
    return state


# =========================
# GRAPH INIT (WITHOUT CHECKPOINTER)
# =========================
def initialize_graph():
    """
    Initialize the graph without checkpointer.
    Call this once during app startup.
    """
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

    # Compile graph WITHOUT checkpointer
    # Note: Memory is handled by langmem, not by checkpointer
    _app_graph = graph.compile()


def get_app_graph():
    """
    Returns the compiled graph (synchronous).
    Must call initialize_graph() first during app startup.
    """
    global _app_graph
    
    if _app_graph is None:
        raise RuntimeError("Graph not initialized. Call initialize_graph() during app startup.")
    
    return _app_graph