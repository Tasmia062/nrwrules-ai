import os
import base64
from typing import Dict, TypedDict, Optional, List
from langgraph.graph import StateGraph, END
from app.core.logger import get_logger
from app.db.memory_repo import load_recent_memories, save_memory
from app.ai.agent.insights_rules import (
    pregnancy_insights_by_week,
    postpartum_insights_by_day,
)
from app.services.azure_client import generate_with_azure
from app.ai.safety.risk_classifier import classify_risk
from app.ai.safety.emergency_detector import detect_emergency
from app.ai.safety.output_guard import validate_response

logger = get_logger(__name__)
_app_graph = None

class ChatState(TypedDict):
    user_id: str
    chat_id: str
    message: Optional[str]
    image_path: Optional[str]
    file_text: Optional[str]
    mode: str
    pregnancy_week: Optional[int]
    postpartum_day: Optional[int]
    delivery_type: Optional[str]
    language: Optional[str]
    country: Optional[str]
    tone_of_ai: Optional[str]
    support_type: Optional[str]
    dietary_preferences: Optional[str]
    memories: str
    user_content_list: List[Dict]
    response: str
    is_emergency: bool
    db: object

# =========================
# NODE: PREPARE MULTIMODAL INPUT
# =========================
async def prepare_input(state: ChatState):
    user_content = []

    if state.get("message") and state["message"].strip():
        user_content.append({
            "type": "text",
            "text": state["message"].strip()
        })

    if state.get("file_text"):
        user_content.append({
            "type": "text",
            "text": f"[User shared document]\n{state['file_text']}"
        })

    if state.get("image_path"):
        image_path = state["image_path"]
        try:
            if image_path.startswith(("http://", "https://")):
                user_content.append({
                    "type": "image_url",
                    "image_url": {"url": image_path}
                })

            elif os.path.exists(image_path):
                ext = os.path.splitext(image_path)[1].lower()
                media_type = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".gif": "image/gif",
                    ".webp": "image/webp",
                }.get(ext, "image/jpeg")

                with open(image_path, "rb") as f:
                    image_bytes = f.read()
                    b64_data = base64.standard_b64encode(image_bytes).decode("utf-8")
                
                if not b64_data or len(b64_data) < 100:
                    raise ValueError(f"Base64 encoding failed: {len(b64_data)} bytes")
                
                user_content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{media_type};base64,{b64_data}"}
                })
            else:
                logger.exception(f"Image path does not exist: {image_path}")
        except Exception as e:
            logger.error(f"Error processing image: {e}", exc_info=True)

    # Ensure at least one text message
    if not any(c.get("type") == "text" and c.get("text", "").strip() for c in user_content):
        user_content.insert(0, {
            "type": "text",
            "text": "User shared content without a text message."
        })

    state["user_content_list"] = user_content
    return state


# =========================
# NODE: LOAD MEMORY
# =========================
async def load_memory(state: ChatState):
    state["memories"] = await load_recent_memories(db=state["db"], user_id=state["user_id"], chat_id=state["chat_id"], limit=10)
    print(f"Loaded memories: {state['memories']}")
    return state


# =========================
# NODE: LLM
# =========================
async def llm_node(state: ChatState):
    message = state.get("message") or ""
    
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
    
    classify_risk(message)

    mode = state["mode"]
    language = state.get("language") or "de"
    memories = state.get("memories", "")
    pregnancy_week = state.get("pregnancy_week")
    postpartum_day = state.get("postpartum_day")
    delivery_type = state.get("delivery_type") or "vaginal"
    tone = state.get("tone_of_ai") or "empathetic"
    support = state.get("support_type") or "emotional"
    diet = state.get("dietary_preferences") or "no_restriction"

    if mode == "pregnancy":
        pregnancy_week = pregnancy_week 
        rules = pregnancy_insights_by_week(pregnancy_week)
        phase = rules["phase"]

        prompt = f"""You are Mamabot, a pregnancy-safe multimodal support assistant.

Conversation style:
- Tone: {tone}
- Support type: {support}

Dietary constraints (STRICT):
- Dietary preference: {diet}
- Do NOT suggest foods outside this preference
- Avoid raw, undercooked, or unpasteurized foods
- No calories, grams, supplements, or medical claims

Past context:
{memories}

Pregnancy context (STRICT):
- Week: {pregnancy_week}
- Trimester: {phase}
- Allowed focus: {", ".join(rules["focus"])}
- Forbidden topics: {", ".join(rules["avoid"])}

User message:
"{message}"

If an image was provided, analyze it carefully and include observations about it in your response.

Rules:
- Empathetic
- 3–5 bullet points
- No diagnosis
- No medication

Language:
- Respond in: {language}
"""

    elif mode == "postpartum":
        postpartum_day = postpartum_day 
        rules = postpartum_insights_by_day(postpartum_day, delivery_type)
        phase = rules["phase"]

        prompt = f"""You are Mamabot, a postpartum-safe multimodal support assistant.

Conversation style:
- Tone: {tone}
- Support type: {support}

Dietary constraints (STRICT):
- Dietary preference: {diet}
- Do NOT suggest foods outside this preference
- Avoid raw, undercooked, or unpasteurized foods
- No calories, grams, supplements, or medical claims

Past context:
{memories}

Postpartum context (STRICT):
- Day: {postpartum_day}
- Phase: {phase}
- Delivery type: {delivery_type}
- Allowed focus: {", ".join(rules["focus"])}
- Forbidden topics: {", ".join(rules["avoid"])}

User message:
"{message}"

If an image was provided, analyze it carefully and include observations about it in your response.

Rules:
- Empathetic
- Recovery-focused
- 3–5 bullet points
- No diagnosis
- No medication

Language:
- Respond in: {language}
"""
    else:
        raise ValueError(f"Invalid mode: {mode}")
    
    
    raw = generate_with_azure(prompt, state.get("user_content_list"))
    validated = validate_response(raw, phase=phase)

    state["response"] = validated
    return state


# =========================
# NODE: SAVE MEMORY
# =========================
async def persist_memory(state: ChatState):
    if not state.get("is_emergency"):
        # Save only the message and response content combined
        memory_content = f"User: {state['message']}\nAI: {state['response']}"
        await save_memory(db=state["db"], user_id=state["user_id"], chat_id=state["chat_id"], content=memory_content)
    return state


# =========================
# GRAPH INIT
# =========================
def build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("prepare_input", prepare_input)
    graph.add_node("load_memory", load_memory)
    graph.add_node("llm", llm_node)
    graph.add_node("save_memory", persist_memory)

    graph.set_entry_point("prepare_input")
    graph.add_edge("prepare_input", "load_memory")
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
        initialize_graph()
    return _app_graph