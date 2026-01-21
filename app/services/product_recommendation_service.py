import json
from pathlib import Path
from app.services.azure_client import generate_with_azure
from app.ai.agent.insights_rules import pregnancy_insights_by_week

DATA_PATH = Path("app/data/pregnancy_products.json")


def load_products() -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_product_reason(
    pregnancy_week: int,
    product_title: str,
    product_category: str,
) -> str:
    insight = pregnancy_insights_by_week(pregnancy_week)

    prompt = f"""
You are Mamabot, a pregnancy-safe AI assistant.

Context:
- Pregnancy week: {pregnancy_week}
- Phase: {insight["phase"]}
- Focus areas: {", ".join(insight["focus"])}

Product:
- Title: {product_title}
- Category: {product_category}

Task:
Write ONE short, sentence why this product can be helpful at this stage of pregnancy.

Rules:
- No medical advice
- No buying encouragement
- No brand promotion
- Calm, supportive tone
"""

    return generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate product recommendation"}]
    )