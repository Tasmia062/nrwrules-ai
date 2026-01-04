from app.ai.agent.insights_rules import pregnancy_insights_by_week, postpartum_insights_by_day 
from app.services.azure_client import generate_with_azure

def build_daily_insight_prompt(mode: str,rules: dict) -> str:
    return f"""
You are Mamabot.

Generate ONE short, supportive daily insight (1 sentence only).

Context:
- Mode: {mode}
- Trimester: {rules['trimester']}
- Focus areas: {", ".join(rules['focus'])}
- Tone: {rules['tone']}
- Intent: {rules['insight_intent']}

STRICT RULES:
- Exactly ONE sentence
- No medical advice
- No diagnosis
- No medication
- No future stages or other trimesters
- Avoid: {", ".join(rules['avoid'])}
- Warm, human, reassuring
"""
def generate_daily_insight_pregnancy(week: int) -> str:
    rules = pregnancy_insights_by_week(week)
    prompt = build_daily_insight_prompt("pregnancy", rules)
    raw = generate_with_azure(prompt)
    return raw.strip().split("\n")[0]

def generate_daily_insights_postpartum(day: int) -> str:
    rules = postpartum_insights_by_day(day)
    prompt = build_daily_insight_prompt("postpartum", rules)
    raw = generate_with_azure(prompt)
    return raw.strip().split("\n")[0]
     
def get_daily_insight(mode: str, pregnancy_week: int | None = None, postpartum_day: int | None = None) -> str:
    if mode == "pregnancy":
        if pregnancy_week is None:
            raise ValueError("pregnancy_week is required for pregnancy mode")
        return generate_daily_insight_pregnancy(pregnancy_week)
    elif mode == "postpartum":
        if postpartum_day is None:
            raise ValueError("postpartum_day is required for postpartum mode")
        return generate_daily_insights_postpartum(postpartum_day)
    else:
        raise ValueError(f"Unsupported mode: {mode}")