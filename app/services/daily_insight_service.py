from app.ai.agent.insights_rules import pregnancy_insights_by_week, postpartum_insights_by_day 
from app.services.azure_client import generate_with_azure

def build_daily_insight_prompt(mode: str,rules: dict, language: str="de"or"en") -> str:
    if language == "de":
        system_language = "Antworte auf Deutsch."
    else:
        system_language = "Respond in English."
    return f"""
You are Mamabot.

Generate ONE short, supportive daily insight (1-3 sentences).
{system_language}
Context:
- Mode: {mode}
- Phase: {rules['phase']}
- Focus areas: {", ".join(rules['focus'])}
- Tone: {rules['tone']}
- Intent: {rules['insight_intent']}

STRICT RULES:
- Maximum TWO-THREE sentence
- No medical advice
- No diagnosis
- No questions
- No medication
- No future stages or other trimesters
- Avoid: {", ".join(rules['avoid'])}
- Warm, human, reassuring, supportive

Respond in {language}.
"""
def generate_daily_insight_pregnancy(week: int,language: str = "de",) -> str:
    rules = pregnancy_insights_by_week(week)
    prompt = build_daily_insight_prompt(
        mode="pregnancy",
        rules=rules,
        language=language,
    )
    raw = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate daily insight"}]
        )
    return raw.strip().split("\n")[0]


def generate_daily_insight_postpartum(day: int,delivery_type: str,  # "vaginal" | "cesarean"language: str = "de",       
language: str = "de",
) -> str:
    rules = postpartum_insights_by_day(day, delivery_type,)

    prompt = build_daily_insight_prompt(
        mode="postpartum",
        rules=rules,
        language=language,
    )
    raw = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate daily insight"}]
        )
    return raw.strip().split("\n")[0]

     
def get_daily_insight(
    mode: str,
    language: str = "de",
    pregnancy_week: int | None = None,
    postpartum_day: int | None = None,
    delivery_type: str | None = None,
) -> str:

    mode = mode.strip().lower()
    language = language.lower()

    if language not in {"de", "en"}:
        language = "de"

    if mode == "pregnancy":
        if pregnancy_week is None:
            raise ValueError("pregnancy_week is required for pregnancy mode")

        return generate_daily_insight_pregnancy(
            week=pregnancy_week,
            language=language,
        )

    elif mode == "postpartum":
        if postpartum_day is None:
            raise ValueError("postpartum_day is required for postpartum mode")

        if delivery_type not in {"vaginal", "cesarean"}:
            raise ValueError(
                "delivery_type must be 'vaginal' or 'cesarean'"
            )

        return generate_daily_insight_postpartum(
            day=postpartum_day,
            delivery_type=delivery_type,
            language=language,
        )

    else:
        raise ValueError(
            "Unsupported mode. Allowed values: pregnancy, postpartum"
        )