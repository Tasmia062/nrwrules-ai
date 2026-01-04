import os
import re
from typing import TypedDict
from langgraph.graph import StateGraph
from langgraph.store.memory import InMemoryStore
from langmem import create_memory_store_manager
from langchain_openai import AzureOpenAIEmbeddings
from app.ai.agent.insights_rules import pregnancy_insights_by_week
from app.services.azure_client import generate_with_azure
from app.ai.safety.risk_classifier import classify_risk
from app.ai.safety.emergency import emergency_response
from app.ai.safety.output_guard import validate_response
from app.core.config import settings


class ChatState(TypedDict):
    user_id: str
    message: str
    pregnancy_week: int | None
    memories: str  
    response: str

# =========================
# MEMORY SETUP (AZURE)
# =========================
embeddings = AzureOpenAIEmbeddings(
    azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
    api_key=settings.AZURE_OPENAI_API_KEY,
    api_version=settings.AZURE_OPENAI_API_VERSION,
    model="text-embedding-3-small",  # or large if client allows
)

store = InMemoryStore(
    index={
        "dims": 1536,   # Azure embedding dimension
        "embed": embeddings,
    }
)

_manager = None

def get_manager():
    global _manager
    if _manager is None:
        # Inject settings into environment dynamically (no hardcoding)
        os.environ["AZURE_OPENAI_API_KEY"] = settings.AZURE_OPENAI_API_KEY
        os.environ["AZURE_OPENAI_API_BASE"] = settings.AZURE_OPENAI_ENDPOINT
        os.environ["AZURE_OPENAI_API_VERSION"] = settings.AZURE_OPENAI_API_VERSION

        _manager = create_memory_store_manager(
            "azure_openai:gpt-4o-mini",
            namespace=("mamabot_memories", "{langgraph_user_id}")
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
# RESPONSE QUALITY SCORING
# =========================
def score_response(text: str) -> int:
    """Simple deterministic quality score (0–10)."""
    score = 0
    if len(text) > 350:
        score += 2
    bullet_count = text.count("- ")
    if 3 <= bullet_count <= 6:
        score += 3
    if "doctor" in text.lower() or "healthcare provider" in text.lower():
        score += 2
    if any(word in text.lower() for word in ["because", "this happens", "due to"]):
        score += 2
    if not any(
        forbidden in text.lower()
        for forbidden in ["you will be fine", "guaranteed", "no risk"]
    ):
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

    # ---- EMERGENCY SHORT-CIRCUIT ----
    if classify_risk(message) == "emergency":
        state["response"] = emergency_response()
        return state

    # ---- WEEK RESOLUTION ----
    pregnancy_week = state.get("pregnancy_week")

    if not pregnancy_week and state.get("memories"):
        match = re.search(r"(\d+)\s*weeks?", state["memories"], re.I)
        if match:
            pregnancy_week = int(match.group(1))
    if not pregnancy_week:
        pregnancy_week = 12  # safe default
        print("[WARN] Pregnancy week unknown → default 12")

    rules = pregnancy_insights_by_week(pregnancy_week)
    trimester = rules["trimester"]

    pregnancy_context = f"""
Pregnancy context (NON-NEGOTIABLE):
- Week: {pregnancy_week}
- Trimester: {trimester}
- Allowed focus: {", ".join(rules["focus"])}
- Forbidden topics: {", ".join(rules["avoid"])}

STRICT RULES:
- Do NOT reference other trimesters
- Do NOT mention forbidden topics
- Be trimester-specific
"""

    prompt = f"""
You are Mamabot, a safe pregnancy support assistant.

Relevant memory:
{state["memories"] or "No prior memory."}

{pregnancy_context}

User message:
"{message}"

Response requirements:
1. Acknowledge emotion briefly
2. Explain WHY this happens in THIS trimester
3. 3–5 bullet points of common experiences
4. Gentle coping suggestions (non-medical)
5. When to consult a healthcare provider

Safety:
- No diagnosis
- No medication
- No guarantees
"""

    raw_response = generate_with_azure(prompt)
    validated = validate_response(raw_response, trimester=trimester)

    # ---- QUALITY CHECK + ONE RETRY ----
    if score_response(validated) < 7:
        print("[WARN] Low-quality response → retrying once")
        raw_response = generate_with_azure(prompt)
        validated = validate_response(raw_response, trimester=trimester)

    state["response"] = validated
    return state


# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    config = build_config(state["user_id"])
    conversation = {
        "messages": [
            {"role": "user", "content": state["message"]},
            {"role": "assistant", "content": state["response"]},
        ]
    }
    await get_manager().ainvoke(conversation, config=config)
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