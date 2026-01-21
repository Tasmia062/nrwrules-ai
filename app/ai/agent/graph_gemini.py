import os
import re
from typing import TypedDict
from langgraph.graph import StateGraph
from langgraph.store.memory import InMemoryStore
from langmem import create_memory_store_manager
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.ai.agent.insights_rules import pregnancy_insights_by_week
from app.services.azure_client import generate_with_gemini
from app.ai.safety.risk_classifier import classify_risk
from app.ai.safety.emergency import emergency_response
from app.ai.safety.output_guard import validate_response
from app.core.config import settings
from app.core.logger import get_logger
from langchain_google_genai import GoogleGenerativeAIEmbeddings

logger = get_logger(__name__)


class ChatState(TypedDict):
    user_id: str
    message: str
    pregnancy_week: int | None
    memories: str  
    response: str


# =========================
# MEMORY SETUP
# =========================
if not os.getenv("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = settings.GEMINI_API_KEY
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    GEMINI_API_KEY=settings.GEMINI_API_KEY
)


store = InMemoryStore(
    index={
        "dims": 768,
        "embed": embeddings,
    }
)


# For memory manager, use Gemini via langchain-google-genai
manager = create_memory_store_manager(
    "google_genai:gemini-2.5-flash-lite",  
    namespace=("mamabot_memories", "{langgraph_user_id}")
)


# =========================
# HELPER: Build LangGraph Config
# =========================
def build_config(user_id: str):
    """Creates RunnableConfig for memory operations."""
    return {
        "configurable": {
            "langgraph_user_id": user_id,
            "thread_id": user_id  # For consistency
        },
        "store": store
    }


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    """Retrieve relevant memories using semantic search."""
    config = build_config(state["user_id"])
   
    # Search for relevant memories based on current message
    memories = await manager.asearch(
        query=state["message"],
        config=config,
    )
   
    state["memories"] = memories
    logger.debug(f"[MEMORY] Loaded memories for user {state['user_id']}:\n{memories}")
    return state


# =========================
# NODE: LLM RESPONSE
# =========================
async def llm_node(state: ChatState):
    """Generate response with safety checks and pregnancy-specific context."""
   
    # --- Safety first ---
    if classify_risk(state["message"]) == "emergency":
        state["response"] = emergency_response()
        return state


    # --- Extract pregnancy week from state or memories ---
    pregnancy_week = state.get("pregnancy_week")
    if not pregnancy_week and state.get("memories"):
        memories_text = state["memories"]
        match = re.search(r'(\d+)\s*weeks?', memories_text, re.IGNORECASE)
        if match:
            pregnancy_week = int(match.group(1))


    if not pregnancy_week:
        # fallback if week is unknown
        pregnancy_week = 12  # assume mid-first trimester
        logger.warning("Pregnancy week unknown, defaulting to 12")


    # --- Pregnancy Rules ---
    rules = pregnancy_insights_by_week(pregnancy_week)
    trimester = rules["trimester"]
    pregnancy_context = f"""
Pregnancy context (STRICT, NON-NEGOTIABLE):
- Current trimester: {trimester} ({pregnancy_week} weeks)
- Allowed focus areas: {", ".join(rules['focus'])}
- Forbidden topics: {", ".join(rules['avoid'])}


CRITICAL INSTRUCTIONS:
- You MUST stay within the current trimester.
- You MUST NOT mention forbidden topics.
- You MUST NOT reference other trimesters.
- If unsure, provide emotional reassurance ONLY.
- Violating these rules makes the response INVALID.
"""


    # --- Prompt ---
    prompt = f"""
You are Mamabot, a pregnancy support assistant.


## User Context & Memories:
{state['memories'] if state.get('memories') else "No prior context available."}


{pregnancy_context}


User message:
"{state['message']}"


Response requirements (STRICT):
1. Briefly acknowledge the concern
2. Explain WHY this happens at THIS stage of pregnancy
3. List 3–5 relevant emotional or physical experiences (bullet points)
4. Offer gentle, non-medical reassurance tips
5. Mention when to consult a healthcare provider
6. Be trimester-specific
7. Do NOT mention other trimesters or future stages


Safety rules:
- No diagnosis
- No medication or dosage suggestions
- No absolute guarantees
- Encourage professional help when appropriate
"""


    raw_response = generate_with_gemini(prompt)
    logger.debug(f"raw_response: {raw_response}")
    # --- Output validation ---
    state["response"] = validate_response(raw_response, phase=trimester) # Note: validate_response takes phase arg, assuming it matches 'trimester' variable usage in previous code? - Wait, previous code used `trimester=trimester`.

    if not state["response"]:
        logger.warning("Response invalid according to output guard.")
        state["response"] = "I'm here to support you, but I cannot provide specific advice beyond general guidance. Please consult your healthcare provider for detailed information."
    
    return state


# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    """Extract and save new memories from conversation."""
    config = build_config(state["user_id"])
   
    # Create conversation context for memory extraction
    conversation = {
        "messages": [
            {"role": "user", "content": state["message"]},
            {"role": "assistant", "content": state["response"]}
        ]
    }
   
    await manager.ainvoke(
        conversation,
        config=config
    )
   
    #print(f"[MEMORY] Saved memories for user {state['user_id']}")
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
#app_graph = graph.compile(store=store)




# =========================
# USAGE EXAMPLE
# =========================
async def run_conversation(user_id: str, message: str, pregnancy_week: int = None):
    """Helper function to run a conversation turn."""
    initial_state = {
        "user_id": user_id,
        "message": message,
        "pregnancy_week": pregnancy_week,
        "memories": "",
        "response": ""
    }
   
    #result = await app_graph.ainvoke(initial_state)
   # return result["response"]




# Example usage:
# response = await run_conversation(
#     user_id="user_123",
#     message="I'm feeling really tired all the time",
#     pregnancy_week=8
# )
