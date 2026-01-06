import os
import re
from openai import AzureOpenAI
from typing import TypedDict
from langgraph.graph import StateGraph
from langgraph.store.memory import InMemoryStore
from langmem import create_memory_store_manager
from app.ai.agent.insights_rules import pregnancy_insights_by_week
from app.ai.agent.insights_rules import postpartum_insights_by_day
from app.services.azure_client import generate_with_azure, embed_text
from app.ai.safety.risk_classifier import classify_risk
from app.ai.safety.emergency_detector import detect_emergency
from app.ai.safety.output_guard import validate_response
from app.core.config import settings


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


# =========================
# MEMORY STORE (AZURE EMBEDDINGS)
# =========================
def embedding_fn(texts: list[str]) -> list[list[float]]:
    return [embed_text(text) for text in texts]


store = InMemoryStore(
    index={
        "dims": 1536,  # text-embedding-3-small
        "embed": embedding_fn,
    }
)

_manager = None


def get_manager():
    global _manager
    if _manager is None:
        os.environ["AZURE_OPENAI_API_KEY"] = settings.AZURE_OPENAI_API_KEY
        os.environ["AZURE_OPENAI_ENDPOINT"] = settings.AZURE_OPENAI_ENDPOINT
        os.environ["OPENAI_API_VERSION"] = settings.AZURE_OPENAI_API_VERSION

        _manager = create_memory_store_manager(
            "azure_openai:" + settings.AZURE_CHAT_DEPLOYMENT,
            namespace=("mamabot_memories", "{langgraph_user_id}"),
        )
    return _manager


def build_config(user_id: str):
    return {
        "configurable": {
            "langgraph_user_id": user_id,
            "thread_id": user_id,
        },
        "store": store,
    }


# =========================
# QUALITY SCORING
# =========================
def score_response(text: str) -> int:
    """Simple deterministic quality score (0–10)."""
    score = 0
    if len(text) > 350:
        score += 2
    if 3 <= text.count("- ") <= 6:
        score += 3
    if any(k in text.lower() for k in ["doctor", "healthcare provider"]):
        score += 2
    if any(k in text.lower() for k in ["because", "this happens", "due to"]):
        score += 2
    if not any(k in text.lower() for k in ["guaranteed", "no risk"]):
        score += 1
    return score


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    config = build_config(state["user_id"])

    memories = await get_manager().asearch(
        query=state["message"],
        config=config,
    )
    state["memories"] = memories or ""
    return state


# =========================
# NODE: LLM
# =========================
async def llm_node(state: ChatState):
    message = state["message"]
    country = state.get("country")
    mode = state["mode"]

    # Access pregnancy_week and postpartum_day safely
    pregnancy_week = state.get("pregnancy_week")
    postpartum_day = state.get("postpartum_day")
    delivery_type = state.get("delivery_type") or "vaginal"
    language = state.get("language") or "de"
    memories = state.get("memories") or ""

    # ---- EMERGENCY ----
    emergency = detect_emergency(message, country)
    if emergency["is_emergency"]:
        state["response"] = emergency["response"]
        return state
    # ---- RISK CLASSIFICATION ----
    risk_level = classify_risk(message)
    
    # ---- MODE SPECIFIC ----
    if mode == "pregnancy":
        # Extract week from memories if not provided
        if not pregnancy_week and memories:
            match = re.search(r"(\d+)\s*weeks?", memories, re.I)
            if match:
                pregnancy_week = int(match.group(1))
        if not pregnancy_week:
            pregnancy_week = 12  # safety default

        rules = pregnancy_insights_by_week(pregnancy_week)
        phase = rules["phase"]

        pregnancy_context = f"""
Pregnancy context (STRICT):
- Week: {pregnancy_week}
- Trimester: {phase}
- Allowed focus: {", ".join(rules["focus"])}
- Forbidden topics: {", ".join(rules["avoid"])}
"""
        risk_note = "\nIMPORTANT: Encourage contacting a healthcare provider.\n" if risk_level == "high" else ""

        prompt = f"""
You are Mamabot, a safe pregnancy support assistant.

Relevant memory:
{memories}
{pregnancy_context}

User message:
"{message}"

Response rules:
- Empathetic
- Trimester-specific
- 3–5 bullet points
- No diagnosis
- No medication
{risk_note}
"""

    elif mode == "postpartum":
        if not postpartum_day:
            postpartum_day = 1  # safety default

        rules = postpartum_insights_by_day(postpartum_day, delivery_type)
        phase = rules["phase"]

        postpartum_context = f"""
Postpartum context (STRICT):
- Day: {postpartum_day}
- Phase: {phase}
- Delivery type: {delivery_type}
- Allowed focus: {", ".join(rules["focus"])}
- Forbidden topics: {", ".join(rules["avoid"])}
"""

        prompt = f"""
You are Mamabot, a safe postpartum support assistant.

Relevant memory:
{memories}
{postpartum_context}

User message:
"{message}"

Response rules:
- Empathetic
- Recovery-focused
- Phase-specific
- 3–5 bullet points
- No diagnosis
- No medication
"""
    else:
        raise ValueError(f"Invalid mode: {mode}")

    # ---- GENERATE AND VALIDATE RESPONSE ----
    raw = generate_with_azure(prompt)
    validated = validate_response(raw, phase=phase)

    if score_response(validated) < 7:
        raw = generate_with_azure(prompt)
        validated = validate_response(raw, phase=phase)

    state["response"] = validated
    return state

# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    config = build_config(state["user_id"])
    await get_manager().ainvoke(
        {
            "messages": [
                {"role": "user", "content": state["message"]},
                {"role": "assistant", "content": state["response"]},
            ]
        },
        config=config,
    )
    return state


# =========================
# GRAPH
# =========================
graph = StateGraph(ChatState)
graph.add_node("load_memory", load_memory)
graph.add_node("llm", llm_node)
graph.add_node("save_memory", persist_memory)
graph.set_entry_point("load_memory")
graph.add_edge("load_memory", "llm")
graph.add_edge("llm", "save_memory")

app_graph = graph.compile(store=store)
