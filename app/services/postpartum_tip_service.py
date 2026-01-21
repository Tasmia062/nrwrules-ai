from app.ai.agent.insights_rules import postpartum_insights_by_day
from app.services.azure_client import generate_with_azure

def generate_daily_tip(user_id: str, day: int, delivery_type: str, language: str = "en" or "de") -> tuple[str, str, str]:
    # Fetch insights rules for the day
    rules = postpartum_insights_by_day(day, delivery_type)
    phase = rules.get("phase", "early recovery")
    allowed_focus = rules.get("focus", [])
    forbidden_topics = rules.get("avoid", [])

    prompt = f"""
You are Mamabot, a postpartum recovery assistant.

Provide a short daily tip for a person {user_id} who is on postpartum day {day} after a {delivery_type} delivery.
The tip should be 2–3 lines (concise) and safe for postpartum recovery.

Phase: {phase}
Allowed focus areas: {', '.join(allowed_focus)}
Forbidden topics: {', '.join(forbidden_topics)}

Provide:
1. Tip (2–3 lines)
2. Detailed explanation supporting the tip
Respond in {language}.
"""

    raw_response = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate postpartum tip"}]
    )

    # Split raw response into tip and description
    lines = [line.strip() for line in raw_response.split("\n") if line.strip()]
    tip = lines[0] if lines else "Take care of yourself."
    description = " ".join(lines[1:]) if len(lines) > 1 else "Focus on rest, hydration, and gentle movement."

    return tip, description
